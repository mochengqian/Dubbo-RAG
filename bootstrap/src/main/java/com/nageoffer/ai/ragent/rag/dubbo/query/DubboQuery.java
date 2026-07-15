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

import lombok.Builder;
import lombok.Data;

import java.util.ArrayList;
import java.util.List;

/** Parsed exact fields used by the Dubbo retrieval adapter. */
@Data
@Builder
public class DubboQuery {

    private String originalQuery;
    @Builder.Default private List<String> repositories = new ArrayList<>();
    @Builder.Default private List<String> versions = new ArrayList<>();
    @Builder.Default private List<String> configKeys = new ArrayList<>();
    @Builder.Default private List<String> classNames = new ArrayList<>();
    @Builder.Default private List<String> exceptionNames = new ArrayList<>();
    @Builder.Default private List<String> errorSignatures = new ArrayList<>();
    @Builder.Default private List<Integer> issueNumbers = new ArrayList<>();
    @Builder.Default private List<Integer> pullRequestNumbers = new ArrayList<>();
    @Builder.Default private List<Integer> ambiguousNumbers = new ArrayList<>();
    @Builder.Default private List<String> releaseTags = new ArrayList<>();
    @Builder.Default private List<String> sourceTypes = new ArrayList<>();
    @Builder.Default private List<String> states = new ArrayList<>();

    public boolean hasExactFields() {
        return !(repositories.isEmpty() && versions.isEmpty() && configKeys.isEmpty() && classNames.isEmpty()
                && exceptionNames.isEmpty() && issueNumbers.isEmpty() && pullRequestNumbers.isEmpty()
                && ambiguousNumbers.isEmpty() && releaseTags.isEmpty() && sourceTypes.isEmpty() && states.isEmpty());
    }
}
