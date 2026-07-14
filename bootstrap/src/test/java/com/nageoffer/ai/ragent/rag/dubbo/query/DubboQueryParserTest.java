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

package com.nageoffer.ai.ragent.rag.dubbo.query;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class DubboQueryParserTest {

    private final DubboQueryParser parser = new DubboQueryParser();

    @Test
    void parsesRepositoryVersionAndState() {
        DubboQuery result = parser.parse("Is apache/dubbo-go-pixiu issue #739 closed in v1.0.0?");
        assertEquals("apache/dubbo-go-pixiu", result.getRepositories().get(0));
        assertTrue(result.getVersions().contains("1.0.0"));
        assertTrue(result.getIssueNumbers().contains(739));
        assertTrue(result.getStates().contains("closed"));
    }

    @Test
    void normalizesPropertyAndEnvironmentConfigKeys() {
        DubboQuery result = parser.parse("Compare dubbo.application.name with DUBBO_APPLICATION_NAME");
        assertEquals(1, result.getConfigKeys().size());
        assertEquals("dubbo.application.name", result.getConfigKeys().get(0));
    }

    @Test
    void recognizesYamlConfigPath() {
        DubboQuery result = parser.parse("dubbo:\n  application:\n    name: demo");
        assertTrue(result.getConfigKeys().contains("dubbo.application.name"));
    }

    @Test
    void parsesJavaClassAndExceptionFromStackTrace() {
        DubboQuery result = parser.parse("Caused by: org.apache.dubbo.rpc.RpcException: timeout in RegistryConfig");
        assertTrue(result.getClassNames().contains("org.apache.dubbo.rpc.RpcException"));
        assertTrue(result.getExceptionNames().contains("org.apache.dubbo.rpc.RpcException"));
        assertTrue(result.getErrorSignatures().get(0).contains("RpcException"));
    }

    @Test
    void separatesExplicitPullRequestFromIssue() {
        DubboQuery result = parser.parse("Did PR 123 fix issue #456?");
        assertEquals(123, result.getPullRequestNumbers().get(0));
        assertEquals(456, result.getIssueNumbers().get(0));
        assertTrue(result.getAmbiguousNumbers().isEmpty());
    }

    @Test
    void keepsBareHashNumberAmbiguous() {
        DubboQuery result = parser.parse("What happened to #123 in dubbo-admin?");
        assertEquals("apache/dubbo-admin", result.getRepositories().get(0));
        assertEquals(123, result.getAmbiguousNumbers().get(0));
    }

    @Test
    void parsesReleaseTagAndSourceType() {
        DubboQuery result = parser.parse("Find the release tag v3.0.2 and related pull request");
        assertTrue(result.getReleaseTags().contains("v3.0.2"));
        assertTrue(result.getSourceTypes().contains("release"));
        assertTrue(result.getSourceTypes().contains("pull_request"));
    }

    @Test
    void keepsBothRepositoriesInCrossRepositoryQuestion() {
        DubboQuery result = parser.parse("Compare dubbo-go and dubbo-go-pixiu configuration behavior");
        assertTrue(result.getRepositories().contains("apache/dubbo-go"));
        assertTrue(result.getRepositories().contains("apache/dubbo-go-pixiu"));
    }
}
