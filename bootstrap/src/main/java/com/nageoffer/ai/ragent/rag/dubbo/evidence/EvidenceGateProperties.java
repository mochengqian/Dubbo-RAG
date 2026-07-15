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

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;

/** Runtime controls for deterministic Dubbo evidence admission. */
@Data
@Component
@ConfigurationProperties(prefix = "rag.dubbo.evidence-gate")
public class EvidenceGateProperties {

    /** Disable for controlled A-D experiments; E keeps it enabled. */
    private boolean enabled = true;

    /** Maximum number of chunks admitted to generation and exposed as citations. */
    private int maxCitations = 20;

    /** Minimum lexical coverage for queries without an exact parsed field. */
    private double minLexicalCoverage = 0.08D;
}
