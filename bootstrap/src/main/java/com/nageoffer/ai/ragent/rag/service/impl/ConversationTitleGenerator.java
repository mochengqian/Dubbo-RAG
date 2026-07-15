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

import com.nageoffer.ai.ragent.framework.convention.ChatMessage;
import com.nageoffer.ai.ragent.framework.convention.ChatRequest;
import com.nageoffer.ai.ragent.framework.trace.RagTraceNode;
import com.nageoffer.ai.ragent.infra.chat.LLMService;
import com.nageoffer.ai.ragent.rag.config.MemoryProperties;
import com.nageoffer.ai.ragent.rag.core.prompt.PromptTemplateLoader;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;

import static com.nageoffer.ai.ragent.rag.constant.RAGConstant.CONVERSATION_TITLE_PROMPT_PATH;

/**
 * 会话标题生成器
 * <p>
 * 拆为独立 bean 是为了让 Spring AOP 的 {@link RagTraceNode} 拦截生效：
 * 同类 self-call 不会触发 proxy，所以原 ConversationServiceImpl 内部直接调
 * private 方法时，标题生成的 LLM 调用无法挂在 trace 节点下，会变成孤立的 root 节点
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class ConversationTitleGenerator {

    private static final int DEFAULT_TITLE_MAX_LENGTH = 30;
    private static final int DATABASE_TITLE_MAX_LENGTH = 128;
    private static final String DEFAULT_TITLE = "新对话";

    private final MemoryProperties memoryProperties;
    private final PromptTemplateLoader promptTemplateLoader;
    private final LLMService llmService;

    @RagTraceNode(name = "conversation-title-gen", type = "TITLE_GEN")
    public String generate(String question) {
        int maxLen = memoryProperties.getTitleMaxLength();
        if (maxLen <= 0) {
            maxLen = DEFAULT_TITLE_MAX_LENGTH;
        }
        String prompt = promptTemplateLoader.render(
                CONVERSATION_TITLE_PROMPT_PATH,
                Map.of(
                        "title_max_chars", String.valueOf(maxLen),
                        "question", question
                )
        );

        try {
            ChatRequest request = ChatRequest.builder()
                    .messages(List.of(ChatMessage.user(prompt)))
                    .temperature(0.7D)
                    .topP(0.3D)
                    .thinking(false)
                    .build();
            return normalizeTitle(llmService.chat(request), maxLen);
        } catch (Exception ex) {
            log.warn("生成会话标题失败", ex);
            return DEFAULT_TITLE;
        }
    }

    static String normalizeTitle(String generatedTitle, int configuredMaxLength) {
        if (generatedTitle == null || generatedTitle.isBlank()) {
            return DEFAULT_TITLE;
        }
        int maxLength = configuredMaxLength > 0 ? configuredMaxLength : DEFAULT_TITLE_MAX_LENGTH;
        maxLength = Math.min(maxLength, DATABASE_TITLE_MAX_LENGTH);

        String normalized = generatedTitle.strip();
        int codePointCount = normalized.codePointCount(0, normalized.length());
        if (codePointCount <= maxLength) {
            return normalized;
        }
        return normalized.substring(0, normalized.offsetByCodePoints(0, maxLength));
    }
}
