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

package com.nageoffer.ai.ragent.framework.convention;

import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

class ChunkCitationTest {

    @Test
    void projectsSnakeCaseCorpusMetadata() {
        ChunkCitation citation = ChunkCitation.from("fallback", Map.of(
                "chunk_id", "dubbo-123",
                "raw_id", "issue:apache/dubbo-admin:42",
                "source_type", "issue",
                "repository", "apache/dubbo-admin",
                "number", 42.0,
                "version", List.of("0.6.0", "0.6.1"),
                "url", "https://github.com/apache/dubbo-admin/issues/42"));

        assertEquals("dubbo-123", citation.getChunkId());
        assertEquals("issue:apache/dubbo-admin:42", citation.getRawId());
        assertEquals("42", citation.getNumber());
        assertEquals(List.of("0.6.0", "0.6.1"), citation.getVersions());
    }

    @Test
    void retainsOnlyFallbackChunkIdWhenMetadataIsMissing() {
        ChunkCitation citation = ChunkCitation.from("chunk-9", null);

        assertEquals("chunk-9", citation.getChunkId());
        assertNull(citation.getRepository());
        assertNull(citation.getUrl());
    }
}
