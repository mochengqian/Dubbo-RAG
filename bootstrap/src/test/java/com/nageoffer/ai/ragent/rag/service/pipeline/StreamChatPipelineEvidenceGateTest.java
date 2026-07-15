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

package com.nageoffer.ai.ragent.rag.service.pipeline;

import com.nageoffer.ai.ragent.framework.convention.ChatRequest;
import com.nageoffer.ai.ragent.infra.chat.LLMService;
import com.nageoffer.ai.ragent.infra.chat.ForwardingStreamCallback;
import com.nageoffer.ai.ragent.infra.chat.StreamCallback;
import com.nageoffer.ai.ragent.rag.config.SearchChannelProperties;
import com.nageoffer.ai.ragent.rag.core.guidance.GuidanceDecision;
import com.nageoffer.ai.ragent.rag.core.guidance.IntentGuidanceService;
import com.nageoffer.ai.ragent.rag.core.intent.IntentResolver;
import com.nageoffer.ai.ragent.rag.core.memory.ConversationMemoryService;
import com.nageoffer.ai.ragent.rag.core.prompt.PromptTemplateLoader;
import com.nageoffer.ai.ragent.rag.core.prompt.RAGPromptService;
import com.nageoffer.ai.ragent.rag.core.retrieve.RetrievalEngine;
import com.nageoffer.ai.ragent.rag.core.rewrite.QueryRewriteService;
import com.nageoffer.ai.ragent.rag.core.rewrite.RewriteResult;
import com.nageoffer.ai.ragent.rag.dto.RetrievalContext;
import com.nageoffer.ai.ragent.rag.dto.SubQuestionIntent;
import com.nageoffer.ai.ragent.rag.dubbo.evidence.EvidenceDecision;
import com.nageoffer.ai.ragent.rag.service.handler.StreamTaskManager;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class StreamChatPipelineEvidenceGateTest {

    @Test
    void refusalShortCircuitsBeforeLlmInvocation() {
        SearchChannelProperties search = new SearchChannelProperties();
        ConversationMemoryService memory = mock(ConversationMemoryService.class);
        QueryRewriteService rewrite = mock(QueryRewriteService.class);
        IntentResolver intents = mock(IntentResolver.class);
        IntentGuidanceService guidance = mock(IntentGuidanceService.class);
        RetrievalEngine retrieval = mock(RetrievalEngine.class);
        LLMService llm = mock(LLMService.class);
        RAGPromptService prompt = mock(RAGPromptService.class);
        PromptTemplateLoader templates = mock(PromptTemplateLoader.class);
        StreamTaskManager tasks = mock(StreamTaskManager.class);
        StreamChatPipeline pipeline = new StreamChatPipeline(
                search, memory, rewrite, intents, guidance, retrieval, llm, prompt, templates, tasks);

        String question = "unanswerable Dubbo question";
        RewriteResult rewritten = new RewriteResult(question, List.of(question));
        List<SubQuestionIntent> resolved = List.of(new SubQuestionIntent(question, List.of()));
        EvidenceDecision refusal = EvidenceDecision.builder()
                .gateEnabled(true)
                .answerAllowed(false)
                .refusalReason("NO_EVIDENCE")
                .refusalMessage("evidence refusal")
                .retrievalTrace(Map.of("outcome", "refused"))
                .build();
        when(memory.loadAndAppend(any(), any(), any())).thenReturn(List.of());
        when(rewrite.rewriteWithSplit(question, List.of())).thenReturn(rewritten);
        when(intents.resolve(rewritten)).thenReturn(resolved);
        when(intents.isSystemOnly(any())).thenReturn(false);
        when(guidance.detectAmbiguity(question, resolved)).thenReturn(GuidanceDecision.none());
        when(retrieval.retrieve(any(), anyInt())).thenReturn(RetrievalContext.builder()
                .intentChunks(Map.of())
                .evidenceDecision(refusal)
                .build());
        CapturingCallback callback = new CapturingCallback();
        StreamCallback traceWrapper = new ForwardingStreamCallback(callback) {
            @Override
            protected void onFinish(boolean success, Throwable error) {
                // no-op trace hook
            }
        };

        pipeline.execute(StreamChatContext.builder()
                .question(question)
                .conversationId("conversation")
                .taskId("task")
                .userId("user")
                .callback(traceWrapper)
                .build());

        assertThat(callback.evidence).isSameAs(refusal);
        assertThat(callback.content).isEqualTo("evidence refusal");
        assertThat(callback.completed).isTrue();
        verify(llm, never()).streamChat(any(ChatRequest.class), any(StreamCallback.class));
        verify(prompt, never()).buildStructuredMessages(any(), any(), any(), any());
    }

    private static class CapturingCallback implements StreamCallback {
        private Object evidence;
        private String content;
        private boolean completed;

        @Override
        public void onContent(String content) {
            this.content = content;
        }

        @Override
        public void onEvidence(Object evidence) {
            this.evidence = evidence;
        }

        @Override
        public void onComplete() {
            completed = true;
        }

        @Override
        public void onError(Throwable error) {
            throw new AssertionError(error);
        }
    }
}
