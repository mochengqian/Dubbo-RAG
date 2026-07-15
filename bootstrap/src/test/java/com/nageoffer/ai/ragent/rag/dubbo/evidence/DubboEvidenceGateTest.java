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

import com.nageoffer.ai.ragent.framework.convention.ChunkCitation;
import com.nageoffer.ai.ragent.framework.convention.RetrievedChunk;
import com.nageoffer.ai.ragent.rag.dubbo.query.DubboQueryParser;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;

class DubboEvidenceGateTest {

    private EvidenceGateProperties properties;
    private DubboEvidenceGate gate;

    @BeforeEach
    void setUp() {
        properties = new EvidenceGateProperties();
        gate = new DubboEvidenceGate(properties, new DubboQueryParser());
    }

    @Test
    void allowsExactIssueOnlyWhenRepositoryTypeAndNumberMatch() {
        RetrievedChunk chunk = chunk("c-1178", "The issue was closed after the fix was merged.", Map.of(
                "raw_id", "github:apache/dubbo-admin:issue:1178",
                "source_type", "issue",
                "repository", "apache/dubbo-admin",
                "number", 1178,
                "state", "closed"
        ));

        EvidenceDecision decision = gate.evaluate("What is the status of dubbo-admin issue #1178?", List.of(chunk));

        assertThat(decision.isAnswerAllowed()).isTrue();
        assertThat(decision.getUsedChunkIds()).containsExactly("c-1178");
        assertThat(decision.getCitationUrls()).containsExactly("https://github.com/apache/dubbo-admin/issues/1178");
    }

    @Test
    void refusesCrossRepositoryNumberCollision() {
        RetrievedChunk collision = chunk("c-collision", "Issue 1178 discusses another component.", Map.of(
                "raw_id", "github:apache/dubbo-go:issue:1178",
                "source_type", "issue",
                "repository", "apache/dubbo-go",
                "number", 1178
        ));

        EvidenceDecision decision = gate.evaluate("dubbo-admin issue #1178", List.of(collision));

        assertThat(decision.isAnswerAllowed()).isFalse();
        assertThat(decision.getRefusalReason()).isEqualTo("REPOSITORY_CONFLICT");
    }

    @Test
    void requiresEveryRepositoryNamedByCrossRepositoryQuestion() {
        RetrievedChunk onlyAdmin = chunk("c-admin", "Dubbo Admin provides a management console.", Map.of(
                "raw_id", "docs:admin",
                "source_type", "documentation",
                "repository", "apache/dubbo-admin"
        ));

        EvidenceDecision decision = gate.evaluate(
                "How are dubbo-admin and dubbo-go-pixiu related?",
                List.of(onlyAdmin)
        );

        assertThat(decision.getRefusalReason()).isEqualTo("REPOSITORY_CONFLICT");
    }

    @Test
    void refusesExplicitStateConflict() {
        RetrievedChunk closed = chunk("c-state", "The issue is closed.", Map.of(
                "raw_id", "github:apache/dubbo-admin:issue:1178",
                "source_type", "issue",
                "repository", "apache/dubbo-admin",
                "number", 1178,
                "state", "closed"
        ));

        EvidenceDecision decision = gate.evaluate("Is dubbo-admin issue 1178 open?", List.of(closed));

        assertThat(decision.getRefusalReason()).isEqualTo("STATE_CONFLICT");
    }

    @Test
    void refusesVersionConflict() {
        RetrievedChunk chunk = chunk("c-version", "This behavior applies to version 3.2.0.", Map.of(
                "raw_id", "docs:version-behavior",
                "source_type", "documentation",
                "repository", "apache/dubbo-website",
                "normalized_versions", List.of("3.2.0")
        ));

        EvidenceDecision decision = gate.evaluate("How does Dubbo 3.3.0 behave?", List.of(chunk));

        assertThat(decision.isAnswerAllowed()).isFalse();
        assertThat(decision.getRefusalReason()).isEqualTo("VERSION_CONFLICT");
    }

    @Test
    void refusesUnsupportedExactConfigKey() {
        RetrievedChunk chunk = chunk("c-config", "Configure the application name under dubbo.application.name.", Map.of(
                "raw_id", "docs:application-name",
                "source_type", "documentation",
                "repository", "apache/dubbo-website",
                "config_keys", List.of("dubbo.application.name")
        ));

        EvidenceDecision decision = gate.evaluate("What does dubbo.consumer.timeout do?", List.of(chunk));

        assertThat(decision.isAnswerAllowed()).isFalse();
        assertThat(decision.getRefusalReason()).isEqualTo("CONFIG_KEY_UNSUPPORTED");
    }

    @Test
    void distinguishesOutOfScopeFromLowDubboRelevance() {
        RetrievedChunk chunk = chunk("c-rpc", "The registry metadata is refreshed periodically.", Map.of(
                "raw_id", "docs:registry",
                "source_type", "documentation",
                "repository", "apache/dubbo-website"
        ));

        EvidenceDecision outOfScope = gate.evaluate("How do I bake sourdough bread?", List.of(chunk));
        EvidenceDecision lowRelevance = gate.evaluate("Explain Dubbo serialization negotiation", List.of(chunk));

        assertThat(outOfScope.getRefusalReason()).isEqualTo("OUT_OF_SCOPE");
        assertThat(lowRelevance.getRefusalReason()).isEqualTo("LOW_RELEVANCE");
    }

    @Test
    void refusesCandidatesWithoutAuditableCitationMetadata() {
        RetrievedChunk incomplete = RetrievedChunk.builder()
                .id("legacy")
                .text("Dubbo timeout is configured here.")
                .score(0.9F)
                .metadata(Map.of())
                .build();

        EvidenceDecision decision = gate.evaluate("How is Dubbo timeout configured?", List.of(incomplete));

        assertThat(decision.getRefusalReason()).isEqualTo("MISSING_CITATION_METADATA");
    }

    @Test
    void disabledGateKeepsTraceButDoesNotRefuse() {
        properties.setEnabled(false);

        EvidenceDecision decision = gate.evaluate("unrelated", List.of(chunk("c1", "anything", Map.of(
                "raw_id", "docs:anything",
                "source_type", "documentation",
                "repository", "apache/dubbo-website"
        ))));

        assertThat(decision.isAnswerAllowed()).isTrue();
        assertThat(decision.isGateEnabled()).isFalse();
        assertThat(decision.getRetrievalTrace()).containsEntry("outcome", "gate_disabled");
    }

    private RetrievedChunk chunk(String id, String text, Map<String, Object> extraMetadata) {
        Map<String, Object> metadata = new HashMap<>(extraMetadata);
        metadata.putIfAbsent("title", "Dubbo evidence");
        metadata.putIfAbsent("url", "https://github.com/apache/dubbo-admin/issues/1178");
        metadata.putIfAbsent("collected_at", "2026-07-15T00:00:00Z");
        return RetrievedChunk.builder()
                .id(id)
                .text(text)
                .score(0.8F)
                .metadata(metadata)
                .citation(ChunkCitation.from(id, metadata))
                .build();
    }
}
