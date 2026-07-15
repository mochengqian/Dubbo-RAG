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

package com.nageoffer.ai.ragent.rag.core.prompt;

import com.nageoffer.ai.ragent.framework.convention.ChunkCitation;
import com.nageoffer.ai.ragent.framework.convention.RetrievedChunk;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyMap;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class DefaultContextFormatterCitationTest {

    @Test
    void keepsStableCitationAdjacentToChunkText() {
        PromptTemplateLoader loader = mock(PromptTemplateLoader.class);
        when(loader.renderSection(eq("prompt/context-format.st"), eq("kb-section"), anyMap()))
                .thenAnswer(invocation -> ((Map<?, ?>) invocation.getArgument(2)).get("chunks_body"));
        DefaultContextFormatter formatter = new DefaultContextFormatter(loader);
        ChunkCitation citation = ChunkCitation.builder()
                .chunkId("chunk-42")
                .rawId("github:apache/dubbo-go:issue:42")
                .sourceType("issue")
                .repository("apache/dubbo-go")
                .number("42")
                .versions(List.of("3.3.0"))
                .title("A <title>")
                .url("https://github.com/apache/dubbo-go/issues/42?a=1&b=2")
                .collectedAt("2026-07-15T00:00:00Z")
                .state("closed")
                .releaseTag("v3.3.0")
                .build();
        RetrievedChunk chunk = RetrievedChunk.builder()
                .id("chunk-42")
                .text("technical evidence")
                .score(1F)
                .citation(citation)
                .build();

        String formatted = formatter.formatKbContext(List.of(), Map.of("multi", List.of(chunk)), 10);

        assertThat(formatted)
                .contains("<chunk-id>chunk-42</chunk-id>")
                .contains("<raw-id>github:apache/dubbo-go:issue:42</raw-id>")
                .contains("<title>A &lt;title&gt;</title>")
                .contains("a=1&amp;b=2")
                .contains("<state>closed</state>")
                .contains("<release-tag>v3.3.0</release-tag>")
                .contains("<text>\ntechnical evidence\n</text>");
    }
}
