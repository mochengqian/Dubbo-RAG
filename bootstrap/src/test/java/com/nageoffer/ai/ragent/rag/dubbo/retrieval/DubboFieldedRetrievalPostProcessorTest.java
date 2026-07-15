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
import com.nageoffer.ai.ragent.rag.core.retrieve.channel.SearchContext;
import com.nageoffer.ai.ragent.rag.dubbo.query.DubboQueryParser;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class DubboFieldedRetrievalPostProcessorTest {

    private final DubboQueryParser parser = new DubboQueryParser();
    private final DubboFieldedRetrievalPostProcessor processor = new DubboFieldedRetrievalPostProcessor();

    @Test
    void runsBeforeFusionCandidateTruncation() {
        assertEquals(4, processor.getOrder());
    }

    @Test
    void filtersConflictingRepositoryButKeepsMissingMetadata() {
        RetrievedChunk matching = chunk("a", 1f, Map.of("repository", "apache/dubbo-admin"));
        RetrievedChunk conflict = chunk("b", 2f, Map.of("repository", "apache/dubbo-go"));
        RetrievedChunk unknown = chunk("c", 0.5f, Map.of());

        List<RetrievedChunk> output = process("How does dubbo-admin work?", matching, conflict, unknown);

        assertEquals(List.of("a", "c"), output.stream().map(RetrievedChunk::getId).toList());
        assertEquals("repository_conflict", droppedReason());
    }

    @Test
    void distinguishesIssueFromPullRequestWithSameNumber() {
        RetrievedChunk issue = chunk("issue", 1f, Map.of("source_type", "issue", "number", 123));
        RetrievedChunk pullRequest = chunk("pr", 3f, Map.of("source_type", "pull_request", "number", 123));

        List<RetrievedChunk> output = process("What happened in issue #123?", issue, pullRequest);

        assertEquals(List.of("issue"), output.stream().map(RetrievedChunk::getId).toList());
        assertTrue(issue.getMetadata().toString().contains("issue_number"));
    }

    @Test
    void usesRepositoryToResolveCrossRepositoryNumberConflict() {
        RetrievedChunk admin = chunk("admin", 1f, Map.of("repository", "apache/dubbo-admin", "number", 42));
        RetrievedChunk pixiu = chunk("pixiu", 2f, Map.of("repository", "apache/dubbo-go-pixiu", "number", 42));

        List<RetrievedChunk> output = process("What happened to #42 in dubbo-admin?", admin, pixiu);

        assertEquals(List.of("admin"), output.stream().map(RetrievedChunk::getId).toList());
    }

    @Test
    void boostsExactConfigKeyAboveHigherBaseScore() {
        RetrievedChunk exact = chunk("exact", 1f, Map.of("config_keys", List.of("dubbo.application.name")));
        RetrievedChunk generic = chunk("generic", 1.2f, Map.of());

        List<RetrievedChunk> output = process("How do I set DUBBO_APPLICATION_NAME?", exact, generic);

        assertEquals(List.of("exact", "generic"), output.stream().map(RetrievedChunk::getId).toList());
        assertEquals(1.35f, output.get(0).getScore(), 0.0001f);
    }

    @Test
    void doesNotTreatVersionPrefixAsExactVersion() {
        RetrievedChunk wrong = chunk("wrong", 1f, Map.of("version", List.of("3.20.0")));
        wrong.setText("Behavior in 3.20.0");

        List<RetrievedChunk> output = process("What changed in v3.2?", wrong);

        assertEquals(1f, output.get(0).getScore(), 0.0001f);
        assertEquals(List.of(), output.get(0).getMetadata().get(DubboFieldedRetrievalPostProcessor.MATCHES_METADATA_KEY));
    }

    @Test
    void keepsBothSidesOfIssuePullRequestRelationship() {
        RetrievedChunk issue = chunk("issue-456", 1f, Map.of("source_type", "issue", "number", 456));
        RetrievedChunk pullRequest = chunk("pr-123", 1f, Map.of("source_type", "pull_request", "number", 123));
        RetrievedChunk unrelated = chunk("issue-999", 2f, Map.of("source_type", "issue", "number", 999));

        List<RetrievedChunk> output = process("Did PR 123 fix issue #456?", issue, pullRequest, unrelated);

        assertEquals(2, output.size());
        assertTrue(output.stream().map(RetrievedChunk::getId).toList().containsAll(List.of("issue-456", "pr-123")));
    }

    @Test
    void recordsMachineReadableTraceForKeptAndDroppedChunks() {
        RetrievedChunk kept = chunk("kept", 1f, Map.of("state", "closed"));
        RetrievedChunk dropped = chunk("dropped", 1f, Map.of("state", "open"));

        process("Is issue 9 closed?", kept, dropped);

        @SuppressWarnings("unchecked")
        List<Map<String, Object>> trace = (List<Map<String, Object>>) context.getMetadata()
                .get(DubboFieldedRetrievalPostProcessor.TRACE_CONTEXT_KEY);
        assertEquals(2, trace.size());
        assertEquals("state_conflict", trace.get(1).get("drop_reason"));
    }

    private SearchContext context;

    private List<RetrievedChunk> process(String query, RetrievedChunk... chunks) {
        context = SearchContext.builder()
                .originalQuestion(query)
                .rewrittenQuestion(query)
                .topK(10)
                .metadata(new HashMap<>(Map.of(
                        DubboFieldedRetrievalPostProcessor.QUERY_CONTEXT_KEY, parser.parse(query))))
                .build();
        return processor.process(List.of(chunks), List.of(), context);
    }

    private String droppedReason() {
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> trace = (List<Map<String, Object>>) context.getMetadata()
                .get(DubboFieldedRetrievalPostProcessor.TRACE_CONTEXT_KEY);
        return trace.stream()
                .filter(row -> Boolean.FALSE.equals(row.get("kept")))
                .map(row -> (String) row.get("drop_reason"))
                .findFirst()
                .orElse(null);
    }

    private static RetrievedChunk chunk(String id, float score, Map<String, Object> metadata) {
        return RetrievedChunk.builder()
                .id(id)
                .text("generic Dubbo text")
                .score(score)
                .metadata(new HashMap<>(metadata))
                .citation(ChunkCitation.from(id, metadata))
                .build();
    }
}
