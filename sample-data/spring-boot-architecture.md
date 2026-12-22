# Spring Boot Architecture — DEMO DOCUMENT

> ⚠️ **DEMO DOCUMENT — NOT FOR PRODUCTION USE**
> This is a synthetic document created for smoke testing the AI Interview Knowledge Assistant.

---

## Overview

Spring Boot is a framework built on top of the Spring Framework that simplifies the configuration and deployment of Spring applications. It follows the convention-over-configuration philosophy and eliminates most of the boilerplate XML or Java configuration that traditional Spring applications required.

## Core Concepts

### Auto-Configuration

Auto-configuration is the heart of Spring Boot. When Spring Boot detects specific classes on the classpath, it automatically creates and configures the appropriate Spring Beans.

For example:
- If `spring-webmvc` is on the classpath, Spring Boot configures a `DispatcherServlet` and a default web application context.
- If `H2` is on the classpath, Spring Boot configures an in-memory datasource.
- If `spring-data-jpa` is on the classpath, Spring Boot configures `JpaRepositories`.

Auto-configuration classes are listed in `META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports` (Spring Boot 2.7+).

### @SpringBootApplication

This meta-annotation combines three annotations:

```java
@SpringBootConfiguration  // marks this as a configuration class
@EnableAutoConfiguration   // enables auto-configuration
@ComponentScan             // scans for components in the package
public class MyApplication {
    public static void main(String[] args) {
        SpringApplication.run(MyApplication.class, args);
    }
}
```

### Embedded Server

Spring Boot embeds a web server directly into the application JAR. The default is **Tomcat**, but it can be replaced with Jetty or Undertow.

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-web</artifactId>
    <!-- Tomcat is included by default -->
</dependency>
```

The application starts with `java -jar myapp.jar` — no external server installation is needed.

## Application Startup Lifecycle

1. `SpringApplication.run()` creates the `ApplicationContext`.
2. `EnvironmentPostProcessor` beans customize the `Environment` before the context is refreshed.
3. Auto-configuration classes are loaded and evaluated by `@Conditional` annotations.
4. `ApplicationContext` is refreshed — all beans are instantiated and wired.
5. `ApplicationRunner` and `CommandLineRunner` beans execute.
6. The embedded server starts and begins accepting requests.

## Spring Boot Starters

Starters are pre-packaged dependency descriptors that simplify dependency management. Common starters:

| Starter | Purpose |
|---|---|
| `spring-boot-starter-web` | REST controllers, embedded Tomcat |
| `spring-boot-starter-data-jpa` | JPA, Hibernate, Spring Data |
| `spring-boot-starter-security` | Spring Security |
| `spring-boot-starter-test` | JUnit, Mockito, MockMvc |
| `spring-boot-starter-actuator` | Health endpoints, metrics |

## Actuator

Spring Boot Actuator exposes production-ready endpoints:
- `/actuator/health` — health status
- `/actuator/metrics` — application metrics
- `/actuator/info` — custom application information
- `/actuator/env` — environment properties

## Configuration Management

Spring Boot uses a hierarchical configuration system. Properties are loaded from multiple sources in priority order:

1. Command-line arguments
2. `SPRING_APPLICATION_JSON` environment variable
3. Environment variables
4. `application.properties` / `application.yml` from the classpath
5. Default values in `@ConfigurationProperties` classes

Profile-specific files (`application-dev.properties`) override the base configuration when the profile is active.

## Common Interview Questions

1. **What is the difference between Spring and Spring Boot?** Spring is a framework requiring manual configuration; Spring Boot adds auto-configuration, embedded servers, and opinionated defaults.
2. **How does auto-configuration work?** It uses `@Conditional` annotations to create beans only when certain conditions are met (class on classpath, property set, bean missing, etc.).
3. **What is a Spring Boot Starter?** A curated set of Maven/Gradle dependencies for a specific use case.
4. **How do you configure Spring Boot?** Via `application.properties`/`application.yml`, environment variables, or `@ConfigurationProperties` beans.
5. **What is the Spring Boot Actuator?** A production-ready module that exposes health, metrics, and management endpoints.
