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

import org.springframework.stereotype.Component;

import java.util.LinkedHashSet;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Deterministic parser for exact Dubbo identifiers that embeddings commonly blur. */
@Component
public class DubboQueryParser {

    private static final Pattern VERSION = Pattern.compile("(?<![\\w.])v?(\\d+\\.\\d+(?:\\.\\d+)?(?:[-._][0-9A-Za-z.-]+)?)(?![\\w.])", Pattern.CASE_INSENSITIVE);
    private static final Pattern CONFIG = Pattern.compile("\\b(?:dubbo(?:\\.[A-Za-z0-9_-]+)+|DUBBO(?:_[A-Z0-9]+)+)\\b");
    private static final Pattern YAML_APPLICATION_NAME = Pattern.compile("(?is)\\bdubbo\\s*:\\s*(?:\\r?\\n\\s*)application\\s*:\\s*(?:\\r?\\n\\s*)name\\b");
    private static final Pattern QUALIFIED_CLASS = Pattern.compile("\\b(?:[a-z_][\\w]*\\.){2,}[A-Z][A-Za-z0-9_$]*\\b");
    private static final Pattern SIMPLE_TECHNICAL_CLASS = Pattern.compile("\\b[A-Z][A-Za-z0-9_$]*(?:Exception|Error|Config|Service|Client|Server|Manager|Factory)\\b");
    private static final Pattern EXCEPTION = Pattern.compile("\\b(?:[A-Za-z_][\\w]*\\.)*[A-Z][A-Za-z0-9_$]*(?:Exception|Error)\\b");
    private static final Pattern PR_NUMBER = Pattern.compile("(?i)\\b(?:pr|pull request)\\s*#?\\s*(\\d+)\\b");
    private static final Pattern ISSUE_NUMBER = Pattern.compile("(?i)\\bissue\\s*#?\\s*(\\d+)\\b");
    private static final Pattern HASH_NUMBER = Pattern.compile("(?<![\\w])#(\\d+)\\b");
    private static final Pattern RELEASE_TAG = Pattern.compile("(?i)\\b(?:release|tag)\\s+(v?\\d+\\.\\d+(?:\\.\\d+)?(?:[-._][0-9A-Za-z.-]+)?)\\b");
    private static final Pattern ERROR_LINE = Pattern.compile("(?im)^(?:caused by:\\s*)?.{0,160}(?:Exception|Error|panic:|failed to).{0,240}$");
    private static final Pattern DUBBO_GO_REPOSITORY = Pattern.compile("(?i)(?<![\\w-])(?:apache/)?dubbo-go(?!-pixiu)(?![\\w-])|\\bdubbo go(?! pixiu)\\b");

    public DubboQuery parse(String query) {
        String safe = query == null ? "" : query;
        String lower = safe.toLowerCase(Locale.ROOT);
        Set<String> repositories = new LinkedHashSet<>();
        if (containsAlias(lower, "dubbo-go-pixiu", "dubbo go pixiu", "pixiu")) repositories.add("apache/dubbo-go-pixiu");
        if (containsAlias(lower, "dubbo-admin", "dubbo admin")) repositories.add("apache/dubbo-admin");
        if (DUBBO_GO_REPOSITORY.matcher(lower).find()) repositories.add("apache/dubbo-go");

        Set<String> versions = matches(VERSION, safe, 1, true);
        Set<String> configKeys = new LinkedHashSet<>();
        Matcher configMatcher = CONFIG.matcher(safe);
        while (configMatcher.find()) configKeys.add(normalizeConfigKey(configMatcher.group()));
        if (YAML_APPLICATION_NAME.matcher(safe).find()) configKeys.add("dubbo.application.name");

        Set<String> classNames = matches(QUALIFIED_CLASS, safe, 0, false);
        classNames.addAll(matches(SIMPLE_TECHNICAL_CLASS, safe, 0, false));
        Set<String> exceptionNames = matches(EXCEPTION, safe, 0, false);
        Set<Integer> prNumbers = integerMatches(PR_NUMBER, safe);
        Set<Integer> issueNumbers = integerMatches(ISSUE_NUMBER, safe);
        Set<Integer> ambiguousNumbers = integerMatches(HASH_NUMBER, safe);
        ambiguousNumbers.removeAll(prNumbers);
        ambiguousNumbers.removeAll(issueNumbers);

        Set<String> releaseTags = matches(RELEASE_TAG, safe, 1, false);
        Set<String> sourceTypes = new LinkedHashSet<>();
        if (lower.matches("(?s).*\\b(?:docs?|documentation|readme)\\b.*")) sourceTypes.add("documentation");
        if (lower.matches("(?s).*\\bissues?\\b.*")) sourceTypes.add("issue");
        if (lower.matches("(?s).*\\b(?:pr|pull request)s?\\b.*")) sourceTypes.add("pull_request");
        if (lower.matches("(?s).*\\breleases?\\b.*")) sourceTypes.add("release");
        Set<String> states = new LinkedHashSet<>();
        for (String state : new String[]{"open", "closed", "merged", "published", "draft"}) {
            if (Pattern.compile("(?i)\\b" + state + "\\b").matcher(safe).find()) states.add(state);
        }
        Set<String> errors = matches(ERROR_LINE, safe, 0, false);

        return DubboQuery.builder()
                .originalQuery(safe)
                .repositories(repositories.stream().toList())
                .versions(versions.stream().toList())
                .configKeys(configKeys.stream().toList())
                .classNames(classNames.stream().toList())
                .exceptionNames(exceptionNames.stream().toList())
                .errorSignatures(errors.stream().map(DubboQueryParser::normalizeWhitespace).toList())
                .issueNumbers(issueNumbers.stream().toList())
                .pullRequestNumbers(prNumbers.stream().toList())
                .ambiguousNumbers(ambiguousNumbers.stream().toList())
                .releaseTags(releaseTags.stream().toList())
                .sourceTypes(sourceTypes.stream().toList())
                .states(states.stream().toList())
                .build();
    }

    private static boolean containsAlias(String query, String... aliases) {
        for (String alias : aliases) if (query.contains(alias)) return true;
        return false;
    }

    private static Set<String> matches(Pattern pattern, String value, int group, boolean normalizeVersion) {
        Set<String> output = new LinkedHashSet<>();
        Matcher matcher = pattern.matcher(value);
        while (matcher.find()) {
            String item = matcher.group(group);
            output.add(normalizeVersion ? item.toLowerCase(Locale.ROOT).replace('_', '-') : item);
        }
        return output;
    }

    private static Set<Integer> integerMatches(Pattern pattern, String value) {
        Set<Integer> output = new LinkedHashSet<>();
        Matcher matcher = pattern.matcher(value);
        while (matcher.find()) output.add(Integer.parseInt(matcher.group(1)));
        return output;
    }

    private static String normalizeConfigKey(String value) {
        if (value.startsWith("DUBBO_")) return value.toLowerCase(Locale.ROOT).replace('_', '.');
        return value.toLowerCase(Locale.ROOT);
    }

    private static String normalizeWhitespace(String value) {
        return value.trim().replaceAll("\\s+", " ");
    }
}
