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

/** Stable machine-readable reasons used by evaluation and the SSE evidence event. */
public enum EvidenceRefusalReason {
    NO_EVIDENCE,
    OUT_OF_SCOPE,
    MISSING_CITATION_METADATA,
    REPOSITORY_CONFLICT,
    SOURCE_TYPE_CONFLICT,
    STATE_CONFLICT,
    ISSUE_NUMBER_CONFLICT,
    PR_NUMBER_CONFLICT,
    NUMBER_CONFLICT,
    RELEASE_CONFLICT,
    VERSION_CONFLICT,
    CONFIG_KEY_UNSUPPORTED,
    CLASS_OR_EXCEPTION_UNSUPPORTED,
    ERROR_SIGNATURE_UNSUPPORTED,
    LOW_RELEVANCE
}
