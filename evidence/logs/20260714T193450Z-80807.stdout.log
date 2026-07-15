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

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Map;

/**
 * Stable citation metadata propagated with every retrieved chunk.
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ChunkCitation {

    private String chunkId;
    private String rawId;
    private String sourceType;
    private String repository;
    private String number;
    @Builder.Default
    private List<String> versions = new ArrayList<>();
    private String title;
    private String url;
    private String collectedAt;
    private String state;
    private String releaseTag;

    public static ChunkCitation from(String chunkId, Map<String, Object> metadata) {
        Map<String, Object> safe = metadata == null ? Map.of() : metadata;
        return ChunkCitation.builder()
                .chunkId(valueOr(firstString(safe, "chunk_id", "chunkId"), chunkId))
                .rawId(firstString(safe, "raw_id", "rawId"))
                .sourceType(firstString(safe, "source_type", "sourceType"))
                .repository(firstString(safe, "repository"))
                .number(numberString(firstValue(safe, "number")))
                .versions(stringList(firstValue(safe, "version", "versions", "normalized_versions")))
                .title(firstString(safe, "title"))
                .url(firstString(safe, "url"))
                .collectedAt(firstString(safe, "collected_at", "collectedAt"))
                .state(firstString(safe, "state"))
                .releaseTag(firstString(safe, "release_tag", "releaseTag"))
                .build();
    }

    private static String firstString(Map<String, Object> values, String... keys) {
        for (String key : keys) {
            Object value = values.get(key);
            if (value != null && !String.valueOf(value).isBlank()) {
                return String.valueOf(value);
            }
        }
        return null;
    }

    private static String valueOr(String value, String fallback) {
        return value == null || value.isBlank() ? fallback : value;
    }

    private static String numberString(Object value) {
        if (value instanceof Number number && number.doubleValue() == Math.rint(number.doubleValue())) {
            return String.valueOf(number.longValue());
        }
        return value == null ? null : String.valueOf(value);
    }

    private static Object firstValue(Map<String, Object> values, String... keys) {
        for (String key : keys) {
            if (values.containsKey(key)) {
                return values.get(key);
            }
        }
        return null;
    }

    private static List<String> stringList(Object value) {
        if (value == null) {
            return List.of();
        }
        if (value instanceof Collection<?> collection) {
            return collection.stream().map(String::valueOf).filter(item -> !item.isBlank()).toList();
        }
        String text = String.valueOf(value);
        return text.isBlank() ? List.of() : List.of(text);
    }
}
