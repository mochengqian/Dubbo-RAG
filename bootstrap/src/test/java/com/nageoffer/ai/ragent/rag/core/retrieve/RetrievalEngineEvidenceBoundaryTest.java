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

package com.nageoffer.ai.ragent.rag.core.retrieve;

import com.nageoffer.ai.ragent.framework.convention.ChunkCitation;
import com.nageoffer.ai.ragent.framework.convention.RetrievedChunk;
import com.nageoffer.ai.ragent.rag.config.SearchChannelProperties;
import com.nageoffer.ai.ragent.rag.core.mcp.McpParameterExtractor;
import com.nageoffer.ai.ragent.rag.core.mcp.McpToolRegistry;
import com.nageoffer.ai.ragent.rag.core.prompt.ContextFormatter;
import com.nageoffer.ai.ragent.rag.core.prompt.PromptTemplateLoader;
import com.nageoffer.ai.ragent.rag.dto.RetrievalContext;
import com.nageoffer.ai.ragent.rag.dto.SubQuestionIntent;
import com.nageoffer.ai.ragent.rag.dubbo.evidence.DubboEvidenceGate;
import com.nageoffer.ai.ragent.rag.dubbo.evidence.EvidenceGateProperties;
import com.nageoffer.ai.ragent.rag.dubbo.query.DubboQueryParser;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;
import java.util.concurrent.Executor;
import java.util.stream.Collectors;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.ArgumentMatchers.anyMap;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class RetrievalEngineEvidenceBoundaryTest {

    @Test
    void promptContainsOnlyAdmittedChunksWhileMetricsKeepAllRetrievals() {
        SearchChannelProperties search = new SearchChannelProperties();
        ContextFormatter formatter = mock(ContextFormatter.class);
        PromptTemplateLoader templates = mock(PromptTemplateLoader.class);
        McpParameterExtractor parameters = mock(McpParameterExtractor.class);
        McpToolRegistry tools = mock(McpToolRegistry.class);
        MultiChannelRetrievalEngine channels = mock(MultiChannelRetrievalEngine.class);
        EvidenceGateProperties gateProperties = new EvidenceGateProperties();
        DubboEvidenceGate gate = new DubboEvidenceGate(gateProperties, new DubboQueryParser());
        Executor direct = Runnable::run;

        Map<String, Object> metadata = Map.of(
                "chunk_id", "stable-1178",
                "raw_id", "github:apache/dubbo-admin:issue:1178",
                "source_type", "issue",
                "repository", "apache/dubbo-admin",
                "number", 1178,
                "url", "https://github.com/apache/dubbo-admin/issues/1178",
                "collected_at", "2026-07-15T00:00:00Z"
        );
        RetrievedChunk admitted = RetrievedChunk.builder()
                .id("db-1178")
                .text("Issue 1178 is closed.")
                .score(0.8F)
                .metadata(metadata)
                .citation(ChunkCitation.from("db-1178", metadata))
                .build();
        RetrievedChunk legacy = RetrievedChunk.builder()
                .id("legacy-db-id")
                .text("Unattributed legacy text")
                .score(0.7F)
                .metadata(Map.of())
                .build();
        when(channels.retrieveKnowledgeChannels(anyList(), anyInt())).thenReturn(List.of(admitted, legacy));
        when(formatter.formatKbContext(anyList(), anyMap(), anyInt())).thenAnswer(invocation -> {
            Map<?, List<RetrievedChunk>> grouped = invocation.getArgument(1);
            return grouped.values().stream()
                    .flatMap(List::stream)
                    .map(RetrievedChunk::getId)
                    .distinct()
                    .collect(Collectors.joining(","));
        });

        RetrievalEngine engine = new RetrievalEngine(
                search, formatter, templates, parameters, tools, channels, direct, direct, gate);
        RetrievalContext result = engine.retrieve(
                List.of(new SubQuestionIntent("What is the status of dubbo-admin issue #1178?", List.of())),
                10
        );

        assertThat(result.getKbContext()).isEqualTo("db-1178");
        assertThat(result.getKbContext()).doesNotContain("legacy-db-id");
        assertThat(result.getIntentChunks().values().stream().flatMap(List::stream).map(RetrievedChunk::getId))
                .containsExactly("db-1178", "legacy-db-id");
        assertThat(result.getEvidenceDecision().getUsedChunkIds()).containsExactly("stable-1178");
    }
}
