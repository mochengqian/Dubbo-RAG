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

package com.nageoffer.ai.ragent.rag.core.retrieve.postprocessor;

import com.nageoffer.ai.ragent.framework.convention.RetrievedChunk;
import com.nageoffer.ai.ragent.rag.config.SearchChannelProperties;
import com.nageoffer.ai.ragent.rag.core.retrieve.channel.SearchChannelResult;
import com.nageoffer.ai.ragent.rag.core.retrieve.channel.SearchChannelType;
import com.nageoffer.ai.ragent.rag.core.retrieve.channel.SearchContext;
import com.nageoffer.ai.ragent.rag.dubbo.retrieval.DubboFieldedRetrievalPostProcessor;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class FusionPostProcessorTest {

    @Test
    void carriesDomainBoostIntoMultiChannelRrfScore() {
        SearchChannelProperties properties = new SearchChannelProperties();
        RetrievedChunk generic = chunk("generic", Map.of());
        RetrievedChunk exact = chunk("exact", Map.of(DubboFieldedRetrievalPostProcessor.BOOST_METADATA_KEY, 1.0f));
        List<SearchChannelResult> channels = List.of(
                result(SearchChannelType.VECTOR_GLOBAL, generic, exact),
                result(SearchChannelType.KEYWORD, generic, exact));

        List<RetrievedChunk> output = new FusionPostProcessor(properties).process(
                List.of(generic, exact), channels, SearchContext.builder().topK(10).build());

        assertEquals("exact", output.get(0).getId());
        assertTrue(output.get(0).getScore() > output.get(1).getScore());
    }

    private static SearchChannelResult result(SearchChannelType type, RetrievedChunk... chunks) {
        return SearchChannelResult.builder()
                .channelType(type)
                .channelName(type.name())
                .chunks(List.of(chunks))
                .build();
    }

    private static RetrievedChunk chunk(String id, Map<String, Object> metadata) {
        return RetrievedChunk.builder()
                .id(id)
                .text(id)
                .score(1f)
                .metadata(new HashMap<>(metadata))
                .build();
    }
}
