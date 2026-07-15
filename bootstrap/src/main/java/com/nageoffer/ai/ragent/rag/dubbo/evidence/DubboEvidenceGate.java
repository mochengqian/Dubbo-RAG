/*
 * Licensed to the Apache Software Foundation (ASF) under one or more
 * contributor license agreements.  See the NOTICE file distributed with
 * this work for additional information regarding copyright ownership.
 * The ASF licenses this file to You under the Apache License, Version 2.0
 * (the "License"); you may not use this file except in compliance with
 * the License.  You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package com.nageoffer.ai.ragent.rag.dubbo.evidence;

import cn.hutool.core.util.StrUtil;
import com.nageoffer.ai.ragent.framework.convention.ChunkCitation;
import com.nageoffer.ai.ragent.framework.convention.RetrievedChunk;
import com.nageoffer.ai.ragent.rag.dubbo.query.DubboQuery;
import com.nageoffer.ai.ragent.rag.dubbo.query.DubboQueryParser;
import com.nageoffer.ai.ragent.rag.dubbo.retrieval.DubboFieldedRetrievalPostProcessor;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Deterministic evidence gate for the Dubbo corpus.
 *
 * <p>This service intentionally makes the admission decision before an LLM is called. Exact fields
 * parsed from the question must be supported by at least one cited chunk; general questions require
 * lexical support from a citation-complete Dubbo source.</p>
 */
@Service
@RequiredArgsConstructor
public class DubboEvidenceGate {

    private static final Pattern ASCII_TOKEN = Pattern.compile("[a-z0-9][a-z0-9._:/#-]{2,}");
    private static final Pattern HAN_SEQUENCE = Pattern.compile("[\\p{IsHan}]{2,}");
    private static final Set<String> STOP_WORDS = Set.of(
            "what", "which", "when", "where", "who", "why", "how", "does", "with", "from",
            "this", "that", "into", "about", "status", "use", "using", "the", "and", "for", "dubbo",
            "什么", "如何", "怎么", "是否", "可以", "请问", "问题", "当前", "有关", "一下");
    private static final List<String> DUBBO_SCOPE_HINTS = List.of(
            "dubbo", "dubbo-go", "dubbo-admin", "pixiu", "rpc", "triple", "tri", "qos",
            "registry", "registrycenter", "nacos", "zookeeper", "consumer", "provider", "protocol",
            "serialization", "filter", "router", "cluster", "注册中心", "消费者", "提供者",
            "服务治理", "配置中心", "元数据中心", "超时", "序列化", "路由", "负载均衡");

    private final EvidenceGateProperties properties;
    private final DubboQueryParser queryParser;

    public EvidenceDecision evaluate(String question, Collection<RetrievedChunk> retrievedChunks) {
        DubboQuery query = queryParser.parse(StrUtil.nullToEmpty(question));
        List<RetrievedChunk> ranked = normalizeChunks(retrievedChunks);
        Map<String, Object> trace = baseTrace(question, query, ranked);

        if (!properties.isEnabled()) {
            return allow(false, ranked, trace, "gate_disabled");
        }
        if (ranked.isEmpty()) {
            return refuse(EvidenceRefusalReason.NO_EVIDENCE, trace);
        }

        List<RetrievedChunk> citationComplete = ranked.stream().filter(this::hasCoreCitation).toList();
        trace.put("citation_complete_candidates", citationComplete.size());
        if (citationComplete.isEmpty()) {
            return refuse(EvidenceRefusalReason.MISSING_CITATION_METADATA, trace);
        }

        EvidenceRefusalReason exactFailure = validateExactFields(query, citationComplete, trace);
        if (exactFailure != null) {
            return refuse(exactFailure, trace);
        }

        double lexicalCoverage = lexicalCoverage(question, citationComplete);
        trace.put("lexical_coverage", lexicalCoverage);
        trace.put("min_lexical_coverage", properties.getMinLexicalCoverage());
        boolean scopeHint = hasScopeHint(question) || query.hasExactFields();
        trace.put("scope_hint", scopeHint);
        if (!scopeHint && lexicalCoverage == 0D) {
            return refuse(EvidenceRefusalReason.OUT_OF_SCOPE, trace);
        }
        if (!query.hasExactFields() && lexicalCoverage < properties.getMinLexicalCoverage()) {
            return refuse(EvidenceRefusalReason.LOW_RELEVANCE, trace);
        }

        return allow(true, citationComplete, trace, "evidence_admitted");
    }

    private EvidenceRefusalReason validateExactFields(DubboQuery query,
                                                       List<RetrievedChunk> chunks,
                                                       Map<String, Object> trace) {
        if (!allSupported(query.getRepositories(), chunks,
                (expected, chunk) -> expected.equalsIgnoreCase(StrUtil.nullToEmpty(citation(chunk).getRepository())))) {
            return failed(trace, "repository", EvidenceRefusalReason.REPOSITORY_CONFLICT);
        }
        if (!allSupported(query.getSourceTypes(), chunks,
                (expected, chunk) -> expected.equalsIgnoreCase(StrUtil.nullToEmpty(citation(chunk).getSourceType())))) {
            return failed(trace, "source_type", EvidenceRefusalReason.SOURCE_TYPE_CONFLICT);
        }
        if (!allSupported(query.getStates(), chunks,
                (expected, chunk) -> expected.equalsIgnoreCase(StrUtil.nullToEmpty(citation(chunk).getState())))) {
            return failed(trace, "state", EvidenceRefusalReason.STATE_CONFLICT);
        }
        if (!allSupported(query.getIssueNumbers(), chunks,
                (expected, chunk) -> typedNumberMatch(chunk, List.of(expected), "issue"))) {
            return failed(trace, "issue_number", EvidenceRefusalReason.ISSUE_NUMBER_CONFLICT);
        }
        if (!allSupported(query.getPullRequestNumbers(), chunks,
                (expected, chunk) -> typedNumberMatch(chunk, List.of(expected), "pull_request"))) {
            return failed(trace, "pr_number", EvidenceRefusalReason.PR_NUMBER_CONFLICT);
        }
        if (!allSupported(query.getAmbiguousNumbers(), chunks,
                (expected, chunk) -> numberMatch(citation(chunk).getNumber(), List.of(expected)))) {
            return failed(trace, "number", EvidenceRefusalReason.NUMBER_CONFLICT);
        }
        if (!allSupported(query.getReleaseTags(), chunks,
                (expected, chunk) -> termSupported(chunk, List.of(expected), "release_tag", "related_release_tags"))) {
            return failed(trace, "release_tag", EvidenceRefusalReason.RELEASE_CONFLICT);
        }
        if (!allSupported(query.getVersions(), chunks,
                (expected, chunk) -> termSupported(chunk, List.of(expected), "version", "versions", "normalized_versions"))) {
            return failed(trace, "version", EvidenceRefusalReason.VERSION_CONFLICT);
        }
        if (!allSupported(query.getConfigKeys(), chunks,
                (expected, chunk) -> termSupported(chunk, List.of(expected), "config_keys"))) {
            return failed(trace, "config_key", EvidenceRefusalReason.CONFIG_KEY_UNSUPPORTED);
        }
        List<String> classOrException = new ArrayList<>(query.getClassNames());
        classOrException.addAll(query.getExceptionNames());
        if (!allSupported(classOrException, chunks,
                (expected, chunk) -> termSupported(chunk, List.of(expected), "class_names", "exception_names"))) {
            return failed(trace, "class_or_exception", EvidenceRefusalReason.CLASS_OR_EXCEPTION_UNSUPPORTED);
        }
        if (!allSupported(query.getErrorSignatures(), chunks,
                (expected, chunk) -> textContainsAny(chunk, List.of(expected)))) {
            return failed(trace, "error_signature", EvidenceRefusalReason.ERROR_SIGNATURE_UNSUPPORTED);
        }
        trace.put("exact_field_check", "passed");
        return null;
    }

    private EvidenceRefusalReason failed(Map<String, Object> trace, String field, EvidenceRefusalReason reason) {
        trace.put("exact_field_check", "failed");
        trace.put("unsupported_field", field);
        return reason;
    }

    private EvidenceDecision allow(boolean gateEnabled,
                                   List<RetrievedChunk> candidates,
                                   Map<String, Object> trace,
                                   String outcome) {
        int configuredLimit = properties.getMaxCitations();
        int limit = configuredLimit > 0 ? configuredLimit : candidates.size();
        List<RetrievedChunk> used = candidates.stream().limit(limit).toList();
        List<ChunkCitation> citations = used.stream().map(this::citation).toList();
        List<String> ids = citations.stream().map(ChunkCitation::getChunkId).filter(StrUtil::isNotBlank).distinct().toList();
        List<String> urls = citations.stream().map(ChunkCitation::getUrl).filter(StrUtil::isNotBlank).distinct().toList();
        trace.put("outcome", outcome);
        trace.put("admitted_chunk_count", used.size());
        return EvidenceDecision.builder()
                .gateEnabled(gateEnabled)
                .answerAllowed(true)
                .usedChunkIds(ids)
                .citationUrls(urls)
                .citations(citations)
                .retrievalTrace(trace)
                .build();
    }

    private EvidenceDecision refuse(EvidenceRefusalReason reason, Map<String, Object> trace) {
        trace.put("outcome", "refused");
        trace.put("refusal_reason", reason.name());
        return EvidenceDecision.builder()
                .gateEnabled(true)
                .answerAllowed(false)
                .refusalReason(reason.name())
                .refusalMessage("证据不足，无法基于当前 Dubbo 知识库可靠回答。原因：" + reason.name())
                .retrievalTrace(trace)
                .build();
    }

    private Map<String, Object> baseTrace(String question, DubboQuery query, List<RetrievedChunk> ranked) {
        Map<String, Object> trace = new LinkedHashMap<>();
        trace.put("question", StrUtil.nullToEmpty(question));
        trace.put("candidate_count", ranked.size());
        trace.put("parsed_fields", parsedFields(query));
        trace.put("ranked_candidates", ranked.stream().map(this::candidateTrace).toList());
        Object fieldTrace = ranked.stream()
                .map(RetrievedChunk::getMetadata)
                .filter(Objects::nonNull)
                .map(metadata -> metadata.get(DubboFieldedRetrievalPostProcessor.TRACE_CONTEXT_KEY))
                .filter(Objects::nonNull)
                .findFirst()
                .orElse(List.of());
        trace.put("fielded_retrieval", fieldTrace);
        return trace;
    }

    private Map<String, Object> parsedFields(DubboQuery query) {
        Map<String, Object> fields = new LinkedHashMap<>();
        fields.put("repositories", query.getRepositories());
        fields.put("versions", query.getVersions());
        fields.put("config_keys", query.getConfigKeys());
        fields.put("class_names", query.getClassNames());
        fields.put("exception_names", query.getExceptionNames());
        fields.put("error_signatures", query.getErrorSignatures());
        fields.put("issue_numbers", query.getIssueNumbers());
        fields.put("pr_numbers", query.getPullRequestNumbers());
        fields.put("ambiguous_numbers", query.getAmbiguousNumbers());
        fields.put("release_tags", query.getReleaseTags());
        fields.put("source_types", query.getSourceTypes());
        fields.put("states", query.getStates());
        return fields;
    }

    private Map<String, Object> candidateTrace(RetrievedChunk chunk) {
        ChunkCitation c = citation(chunk);
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("chunk_id", c.getChunkId());
        row.put("score", score(chunk));
        row.put("raw_id", c.getRawId());
        row.put("source_type", c.getSourceType());
        row.put("repository", c.getRepository());
        row.put("number", c.getNumber());
        row.put("versions", c.getVersions());
        row.put("url", c.getUrl());
        if (chunk.getMetadata() != null) {
            row.put("matched_fields", chunk.getMetadata().get(DubboFieldedRetrievalPostProcessor.MATCHES_METADATA_KEY));
        }
        return row;
    }

    private List<RetrievedChunk> normalizeChunks(Collection<RetrievedChunk> chunks) {
        if (chunks == null || chunks.isEmpty()) return List.of();
        Map<String, RetrievedChunk> unique = new LinkedHashMap<>();
        for (RetrievedChunk chunk : chunks) {
            if (chunk == null) continue;
            ChunkCitation citation = citation(chunk);
            String key = StrUtil.isNotBlank(citation.getChunkId())
                    ? citation.getChunkId()
                    : String.valueOf(chunk.getId()) + "\u0000" + String.valueOf(chunk.getText());
            unique.putIfAbsent(key, chunk);
        }
        return unique.values().stream()
                .sorted(Comparator.comparing(DubboEvidenceGate::score).reversed())
                .toList();
    }

    private ChunkCitation citation(RetrievedChunk chunk) {
        if (chunk.getCitation() == null) {
            chunk.setCitation(ChunkCitation.from(chunk.getId(), chunk.getMetadata()));
        }
        return chunk.getCitation();
    }

    private boolean hasCoreCitation(RetrievedChunk chunk) {
        ChunkCitation c = citation(chunk);
        return StrUtil.isNotBlank(c.getChunkId())
                && StrUtil.isNotBlank(c.getRawId())
                && StrUtil.isNotBlank(c.getSourceType())
                && StrUtil.isNotBlank(c.getRepository())
                && StrUtil.isNotBlank(c.getUrl())
                && StrUtil.isNotBlank(c.getCollectedAt());
    }

    private boolean typedNumberMatch(RetrievedChunk chunk, List<Integer> expected, String sourceType) {
        ChunkCitation c = citation(chunk);
        return sourceType.equalsIgnoreCase(StrUtil.nullToEmpty(c.getSourceType()))
                && numberMatch(c.getNumber(), expected);
    }

    private boolean numberMatch(String actual, List<Integer> expected) {
        if (actual == null) return false;
        String normalized = actual.endsWith(".0") ? actual.substring(0, actual.length() - 2) : actual;
        return expected.stream().map(String::valueOf).anyMatch(normalized::equals);
    }

    private boolean termSupported(RetrievedChunk chunk, List<String> expected, String... metadataKeys) {
        Set<String> values = metadataValues(chunk, metadataKeys);
        for (String item : expected) {
            String normalized = normalizeTerm(item);
            if (values.stream().map(this::normalizeTerm).anyMatch(normalized::equals)) return true;
        }
        return textContainsAny(chunk, expected);
    }

    private Set<String> metadataValues(RetrievedChunk chunk, String... keys) {
        Set<String> result = new LinkedHashSet<>();
        Map<String, Object> metadata = chunk.getMetadata();
        if (metadata == null) return result;
        for (String key : keys) addValues(result, metadata.get(key));
        return result;
    }

    private void addValues(Set<String> target, Object value) {
        if (value instanceof Collection<?> collection) {
            collection.forEach(item -> addValues(target, item));
        } else if (value != null && !String.valueOf(value).isBlank()) {
            target.add(String.valueOf(value));
        }
    }

    private boolean textContainsAny(RetrievedChunk chunk, List<String> terms) {
        String text = (StrUtil.nullToEmpty(citation(chunk).getTitle()) + "\n" + StrUtil.nullToEmpty(chunk.getText()))
                .toLowerCase(Locale.ROOT);
        return terms.stream().filter(StrUtil::isNotBlank)
                .map(this::normalizeTerm)
                .anyMatch(text::contains);
    }

    private String normalizeTerm(String value) {
        String normalized = StrUtil.nullToEmpty(value).trim().toLowerCase(Locale.ROOT);
        if (normalized.startsWith("v") && normalized.length() > 1 && Character.isDigit(normalized.charAt(1))) {
            return normalized.substring(1);
        }
        return normalized;
    }

    private <T> boolean allSupported(List<T> expected,
                                     List<RetrievedChunk> chunks,
                                     java.util.function.BiPredicate<T, RetrievedChunk> predicate) {
        return expected == null || expected.isEmpty()
                || expected.stream().allMatch(value -> chunks.stream().anyMatch(chunk -> predicate.test(value, chunk)));
    }

    private double lexicalCoverage(String question, List<RetrievedChunk> chunks) {
        Set<String> queryTokens = tokens(question);
        if (queryTokens.isEmpty()) return 0D;
        String combined = chunks.stream()
                .map(chunk -> StrUtil.nullToEmpty(citation(chunk).getTitle()) + "\n" + StrUtil.nullToEmpty(chunk.getText()))
                .reduce("", (left, right) -> left + "\n" + right);
        Set<String> evidenceTokens = tokens(combined);
        long matched = queryTokens.stream().filter(evidenceTokens::contains).count();
        return matched / (double) queryTokens.size();
    }

    private Set<String> tokens(String value) {
        String normalized = StrUtil.nullToEmpty(value).toLowerCase(Locale.ROOT);
        Set<String> tokens = new LinkedHashSet<>();
        Matcher ascii = ASCII_TOKEN.matcher(normalized);
        while (ascii.find()) {
            String token = ascii.group();
            if (!STOP_WORDS.contains(token)) tokens.add(token);
        }
        Matcher han = HAN_SEQUENCE.matcher(normalized);
        while (han.find()) {
            String sequence = han.group();
            if (sequence.length() == 2) {
                if (!STOP_WORDS.contains(sequence)) tokens.add(sequence);
            } else {
                for (int i = 0; i < sequence.length() - 1; i++) {
                    String bigram = sequence.substring(i, i + 2);
                    if (!STOP_WORDS.contains(bigram)) tokens.add(bigram);
                }
            }
        }
        return tokens;
    }

    private boolean hasScopeHint(String question) {
        String normalized = StrUtil.nullToEmpty(question).toLowerCase(Locale.ROOT);
        return DUBBO_SCOPE_HINTS.stream().anyMatch(normalized::contains);
    }

    private static float score(RetrievedChunk chunk) {
        return chunk.getScore() == null ? 0F : chunk.getScore();
    }
}
