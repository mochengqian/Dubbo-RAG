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

package com.nageoffer.ai.ragent.rag.service.impl;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class ConversationTitleGeneratorTest {

    @Test
    void shouldTrimAndLimitGeneratedTitleToConfiguredLength() {
        assertEquals("如何配置Dubbo应用名", ConversationTitleGenerator.normalizeTitle(
                "  如何配置Dubbo应用名以及注册中心地址  ", 12));
    }

    @Test
    void shouldCountSupplementaryUnicodeAsOneCharacter() {
        assertEquals("🚀Dubbo", ConversationTitleGenerator.normalizeTitle("🚀Dubbo配置", 6));
    }

    @Test
    void shouldUseFallbackForBlankTitle() {
        assertEquals("新对话", ConversationTitleGenerator.normalizeTitle("  ", 30));
    }

    @Test
    void shouldNeverExceedDatabaseColumnLength() {
        String generated = "x".repeat(200);
        assertEquals(128, ConversationTitleGenerator.normalizeTitle(generated, 200).length());
    }
}
