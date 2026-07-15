# Dubbo application name configuration

Source: https://dubbo.apache.org/en/overview/mannual/java-sdk/reference-manual/config/properties/
Source type: Apache Dubbo official documentation
Retrieved for runtime smoke: 2026-07-15 (Asia/Shanghai)

The Dubbo application configuration maps to `org.apache.dubbo.config.ApplicationConfig`.
Its `name` property is the application name. Dubbo configuration items can be supplied as JVM
parameters in the `dubbo.{config-name}.{property}` form. For example:

```text
-Ddubbo.application.name=dubbo-demo
```

The same setting can be supplied through an environment variable:

```text
DUBBO_APPLICATION_NAME=dubbo-demo
```
