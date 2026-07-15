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

package com.nageoffer.ai.ragent.rag.dubbo.retrieval;

import com.nageoffer.ai.ragent.framework.convention.ChunkCitation;
import com.nageoffer.ai.ragent.framework.convention.RetrievedChunk;
import com.nageoffer.ai.ragent.rag.core.retrieve.channel.SearchChannelResult;
import com.nageoffer.ai.ragent.rag.core.retrieve.channel.SearchContext;
import com.nageoffer.ai.ragent.rag.core.retrieve.postprocessor.SearchResultPostProcessor;
import com.nageoffer.ai.ragent.rag.dubbo.query.DubboQuery;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;

/** Applies conflict-safe Dubbo field filters and boosts before upstream fusion truncates candidates. */
@Slf4j
@Component
@ConditionalOnProperty(prefix = "rag.dubbo.fielded-retrieval", name = "enabled", havingValue = "true", matchIfMissing = true)
public class DubboFieldedRetrievalPostProcessor implements SearchResultPostProcessor {

    public static final String QUERY_CONTEXT_KEY = "dubbo_query";
    public static final String TRACE_CONTEXT_KEY = "dubbo_retrieval_trace";
    public static final String MATCHES_METADATA_KEY = "dubbo_field_matches";
    public static final String BOOST_METADATA_KEY = "dubbo_field_boost";

    @Override
    public String getName() {
        return "DubboFieldedRetrieval";
    }

    @Override
    public int getOrder() {
        return 4;
    }

    @Override
    public boolean isEnabled(SearchContext context) {
        return queryFrom(context) != null && queryFrom(context).hasExactFields();
    }

    @Override
    public List<RetrievedChunk> process(List<RetrievedChunk> chunks,
                                        List<SearchChannelResult> results,
                                        SearchContext context) {
        DubboQuery query = queryFrom(context);
        if (query == null || chunks == null || chunks.isEmpty()) {
            return chunks == null ? List.of() : chunks;
        }

        List<RetrievedChunk> kept = new ArrayList<>();
        List<Map<String, Object>> trace = new ArrayList<>();
        for (RetrievedChunk chunk : chunks) {
            Decision decision = evaluate(chunk, query);
            float before = scoreOf(chunk);
            float after = before * (1f + decision.boost());
            trace.add(traceRow(chunk, decision, before, after));
            if (!decision.keep()) {
                continue;
            }
            Map<String, Object> metadata = mutableMetadata(chunk);
            metadata.put(MATCHES_METADATA_KEY, decision.matches());
            metadata.put(BOOST_METADATA_KEY, decision.boost());
            chunk.setMetadata(metadata);
            chunk.setScore(after);
            kept.add(chunk);
        }
        kept.sort(Comparator.comparing(DubboFieldedRetrievalPostProcessor::scoreOf).reversed());
        context.getMetadata().put(TRACE_CONTEXT_KEY, trace);
        // SearchContext is request-local and otherwise disappears after the processor chain. Attach
        // the immutable trace rows to surviving chunks so the evidence gate/evaluation API can expose
        // both kept and rejected candidates without shared mutable request state.
        for (RetrievedChunk chunk : kept) {
            Map<String, Object> metadata = mutableMetadata(chunk);
            metadata.put(TRACE_CONTEXT_KEY, List.copyOf(trace));
            chunk.setMetadata(metadata);
        }
        long dropped = trace.stream().filter(row -> Boolean.FALSE.equals(row.get("kept"))).count();
        log.info("Dubbo fielded retrieval completed - input={}, kept={}, dropped={}", chunks.size(), kept.size(), dropped);
        return kept;
    }

    private Decision evaluate(RetrievedChunk chunk, DubboQuery query) {
        ChunkCitation citation = chunk.getCitation() != null
                ? chunk.getCitation()
                : ChunkCitation.from(chunk.getId(), chunk.getMetadata());
        chunk.setCitation(citation);
        Set<String> matches = new LinkedHashSet<>();

        String conflict = conflict(query.getRepositories(), citation.getRepository(), "repository");
        if (conflict != null) return Decision.drop(conflict);
        conflict = conflict(query.getSourceTypes(), citation.getSourceType(), "source_type");
        if (conflict != null) return Decision.drop(conflict);
        conflict = conflict(query.getStates(), citation.getState(), "state");
        if (conflict != null) return Decision.drop(conflict);

        String number = normalizeNumber(citation.getNumber());
        boolean asksIssue = !query.getIssueNumbers().isEmpty();
        boolean asksPullRequest = !query.getPullRequestNumbers().isEmpty();
        if (asksIssue && asksPullRequest) {
            String sourceType = citation.getSourceType();
            if ("issue".equalsIgnoreCase(sourceType)) {
                if (number != null && !numberMatches(query.getIssueNumbers(), number)) return Decision.drop("issue_number_conflict");
                if (numberMatches(query.getIssueNumbers(), number)) matches.add("issue_number");
            } else if ("pull_request".equalsIgnoreCase(sourceType)) {
                if (number != null && !numberMatches(query.getPullRequestNumbers(), number)) return Decision.drop("pull_request_number_conflict");
                if (numberMatches(query.getPullRequestNumbers(), number)) matches.add("pr_number");
            } else if (number != null) {
                boolean issueMatch = numberMatches(query.getIssueNumbers(), number);
                boolean prMatch = numberMatches(query.getPullRequestNumbers(), number);
                if (!issueMatch && !prMatch) return Decision.drop("typed_number_conflict");
                if (issueMatch) matches.add("issue_number");
                if (prMatch) matches.add("pr_number");
            }
        } else if (asksIssue) {
            conflict = typedNumberConflict(query.getIssueNumbers(), number, citation.getSourceType(), "issue");
            if (conflict != null) return Decision.drop(conflict);
            if (numberMatches(query.getIssueNumbers(), number)) matches.add("issue_number");
        } else if (asksPullRequest) {
            conflict = typedNumberConflict(query.getPullRequestNumbers(), number, citation.getSourceType(), "pull_request");
            if (conflict != null) return Decision.drop(conflict);
            if (numberMatches(query.getPullRequestNumbers(), number)) matches.add("pr_number");
        }
        if (!query.getAmbiguousNumbers().isEmpty()) {
            if (number != null && !numberMatches(query.getAmbiguousNumbers(), number)) return Decision.drop("number_conflict");
            if (numberMatches(query.getAmbiguousNumbers(), number)) matches.add("number");
        }
        if (!query.getReleaseTags().isEmpty()) {
            Set<String> candidateTags = values(chunk, "release_tag", "related_release_tags");
            if (!candidateTags.isEmpty() && disjoint(query.getReleaseTags(), candidateTags)) return Decision.drop("release_tag_conflict");
            if (overlaps(query.getReleaseTags(), candidateTags)) matches.add("release_tag");
        }

        if (matchesValue(query.getRepositories(), citation.getRepository())) matches.add("repository");
        if (matchesValue(query.getSourceTypes(), citation.getSourceType())) matches.add("source_type");
        if (matchesValue(query.getStates(), citation.getState())) matches.add("state");
        if (matchesTerms(chunk, query.getVersions(), "version", "normalized_versions")) matches.add("version");
        if (matchesTerms(chunk, query.getConfigKeys(), "config_keys")) matches.add("config_key");
        if (matchesTerms(chunk, query.getClassNames(), "class_names")) matches.add("class_name");
        if (matchesTerms(chunk, query.getExceptionNames(), "exception_names")) matches.add("exception_name");
        if (matchesText(chunk, query.getErrorSignatures())) matches.add("error_signature");

        float boost = 0f;
        if (matches.contains("repository")) boost += 0.25f;
        if (matches.contains("source_type")) boost += 0.15f;
        if (matches.contains("state")) boost += 0.15f;
        if (matches.contains("issue_number") || matches.contains("pr_number") || matches.contains("number")) boost += 0.60f;
        if (matches.contains("release_tag")) boost += 0.40f;
        if (matches.contains("version")) boost += 0.20f;
        if (matches.contains("config_key")) boost += 0.35f;
        if (matches.contains("class_name") || matches.contains("exception_name")) boost += 0.25f;
        if (matches.contains("error_signature")) boost += 0.20f;
        return Decision.keep(new ArrayList<>(matches), boost);
    }

    private static String conflict(List<String> expected, String actual, String field) {
        if (expected == null || expected.isEmpty() || actual == null || actual.isBlank()) return null;
        return matchesValue(expected, actual) ? null : field + "_conflict";
    }

    private static String typedNumberConflict(List<Integer> expected, String actualNumber, String actualType, String expectedType) {
        if (actualType != null && !actualType.isBlank() && !expectedType.equalsIgnoreCase(actualType)) {
            return "source_type_conflict";
        }
        if (actualNumber != null && !numberMatches(expected, actualNumber)) {
            return expectedType + "_number_conflict";
        }
        return null;
    }

    private static boolean numberMatches(List<Integer> expected, String actual) {
        return actual != null && expected.stream().map(String::valueOf).anyMatch(actual::equals);
    }

    private static String normalizeNumber(String value) {
        if (value == null || value.isBlank()) return null;
        return value.endsWith(".0") ? value.substring(0, value.length() - 2) : value;
    }

    private static boolean matchesTerms(RetrievedChunk chunk, List<String> expected, String... keys) {
        if (expected == null || expected.isEmpty()) return false;
        Set<String> metadataValues = values(chunk, keys);
        if (overlaps(expected, metadataValues)) return true;
        return matchesText(chunk, expected);
    }

    private static boolean matchesText(RetrievedChunk chunk, List<String> expected) {
        if (expected == null || expected.isEmpty()) return false;
        String text = ((chunk.getCitation() == null ? "" : nullToEmpty(chunk.getCitation().getTitle()))
                + "\n" + nullToEmpty(chunk.getText())).toLowerCase(Locale.ROOT);
        return expected.stream().filter(value -> value != null && !value.isBlank()).anyMatch(value -> containsTerm(text, value));
    }

    private static boolean containsTerm(String text, String value) {
        String term = value.toLowerCase(Locale.ROOT);
        return Pattern.compile("(?<![\\p{Alnum}_])" + Pattern.quote(term) + "(?![\\p{Alnum}_])")
                .matcher(text)
                .find();
    }

    private static Set<String> values(RetrievedChunk chunk, String... keys) {
        Map<String, Object> metadata = chunk.getMetadata();
        if (metadata == null || metadata.isEmpty()) return Set.of();
        Set<String> values = new LinkedHashSet<>();
        for (String key : keys) addValues(values, metadata.get(key));
        return values;
    }

    private static void addValues(Set<String> output, Object value) {
        if (value instanceof Collection<?> items) {
            items.forEach(item -> addValues(output, item));
        } else if (value != null && !String.valueOf(value).isBlank()) {
            output.add(String.valueOf(value).toLowerCase(Locale.ROOT));
        }
    }

    private static boolean overlaps(Collection<String> expected, Collection<String> actual) {
        Set<String> normalized = new LinkedHashSet<>();
        actual.forEach(value -> normalized.add(value.toLowerCase(Locale.ROOT)));
        return expected.stream().filter(value -> value != null).map(value -> value.toLowerCase(Locale.ROOT)).anyMatch(normalized::contains);
    }

    private static boolean disjoint(Collection<String> expected, Collection<String> actual) {
        return !overlaps(expected, actual);
    }

    private static boolean matchesValue(Collection<String> expected, String actual) {
        if (actual == null) return false;
        return expected.stream().anyMatch(value -> value.equalsIgnoreCase(actual));
    }

    private static Map<String, Object> mutableMetadata(RetrievedChunk chunk) {
        return chunk.getMetadata() == null ? new HashMap<>() : new HashMap<>(chunk.getMetadata());
    }

    private static float scoreOf(RetrievedChunk chunk) {
        return chunk.getScore() == null ? 0f : chunk.getScore();
    }

    private static Map<String, Object> traceRow(RetrievedChunk chunk, Decision decision, float before, float after) {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("chunk_id", chunk.getId());
        row.put("kept", decision.keep());
        row.put("drop_reason", decision.dropReason());
        row.put("matched_fields", decision.matches());
        row.put("boost", decision.boost());
        row.put("score_before", before);
        row.put("score_after", decision.keep() ? after : null);
        return row;
    }

    private static DubboQuery queryFrom(SearchContext context) {
        if (context == null || context.getMetadata() == null) return null;
        Object value = context.getMetadata().get(QUERY_CONTEXT_KEY);
        return value instanceof DubboQuery query ? query : null;
    }

    private static String nullToEmpty(String value) {
        return value == null ? "" : value;
    }

    private record Decision(boolean keep, String dropReason, List<String> matches, float boost) {
        static Decision drop(String reason) {
            return new Decision(false, reason, List.of(), 0f);
        }

        static Decision keep(List<String> matches, float boost) {
            return new Decision(true, null, matches, boost);
        }
    }
}
