# Security & Configuration

<cite>
**Referenced Files in This Document**
- [backend/main.py](file://backend/main.py)
- [backend/model.py](file://backend/model.py)
- [backend/batch.py](file://backend/batch.py)
- [backend/README.md](file://backend/README.md)
- [dashboard/src/App.tsx](file://dashboard/src/App.tsx)
- [dashboard/src/batchTools.ts](file://dashboard/src/batchTools.ts)
- [dashboard/src/modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [mosquitto-test.conf](file://mosquitto-test.conf)
- [FEATURE_EXTRACTION_README.md](file://FEATURE_EXTRACTION_README.md)
- [src/extract_pcap.py](file://src/extract_pcap.py)
- [src/feature_extractor.py](file://src/feature_extractor.py)
- [src/feature_validator.py](file://src/feature_validator.py)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure](#project-structure)
3. [Core Components](#core-components)
4. [Architecture Overview](#architecture-overview)
5. [Detailed Component Analysis](#detailed-component-analysis)
6. [Dependency Analysis](#dependency-analysis)
7. [Performance Considerations](#performance-considerations)
8. [Troubleshooting Guide](#troubleshooting-guide)
9. [Conclusion](#conclusion)
10. [Appendices](#appendices)

## Introduction
This document provides security and configuration guidance for MQTTGuard deployments. It focuses on input validation, request sanitization, protection against common web vulnerabilities, authentication and authorization patterns, API key management, access control strategies, secure configuration of external dependencies such as TShark and MQTT brokers, environment-specific configuration management, secrets handling, network security considerations, firewall rules, secure communication protocols, vulnerability assessment guidelines, security audit procedures, and configuration templates for different deployment scenarios.

MQTTGuard consists of:
- A FastAPI prediction service that loads a frozen Random Forest model and exposes health, single-row prediction, and batch CSV classification endpoints.
- A React dashboard that validates user inputs, calls the backend, and visualizes results.
- An offline PCAP feature extraction pipeline using TShark to produce the 33 features expected by the model.
- A test Mosquitto broker configuration used for local development.

The current codebase does not implement built-in authentication or authorization at the HTTP layer. Security therefore depends on deployment controls, reverse proxy configuration, network isolation, strict input validation, and careful handling of external tools and artifacts.

## Project Structure
The relevant security surface areas are concentrated in:
- Backend API endpoints and model loading logic.
- Dashboard client-side validation and file upload handling.
- Feature extraction and validation utilities that invoke TShark.
- Broker configuration for local testing.

```mermaid
graph TB
Client["Browser Dashboard"] --> API["FastAPI Prediction Service"]
API --> ModelArtifacts["Frozen Model Artifacts"]
Client --> BatchCSV["Batch CSV Upload"]
BatchCSV --> API
OfflineTool["PCAP Feature Extraction CLI"] --> Extractor["TShark-based Extractor"]
Extractor --> Validator["Feature Validator"]
TestBroker["Mosquitto Test Broker"] -.->|Local Development| OfflineTool
```

**Diagram sources**
- [backend/main.py:38-132](file://backend/main.py#L38-L132)
- [backend/model.py:13-70](file://backend/model.py#L13-L70)
- [src/extract_pcap.py:30-116](file://src/extract_pcap.py#L30-L116)
- [src/feature_extractor.py:33-96](file://src/feature_extractor.py#L33-L96)
- [src/feature_validator.py:37-105](file://src/feature_validator.py#L37-L105)
- [mosquitto-test.conf:1-5](file://mosquitto-test.conf#L1-L5)

**Section sources**
- [backend/main.py:1-132](file://backend/main.py#L1-L132)
- [backend/model.py:1-118](file://backend/model.py#L1-L118)
- [backend/batch.py:1-206](file://backend/batch.py#L1-L206)
- [dashboard/src/App.tsx:96-256](file://dashboard/src/App.tsx#L96-L256)
- [dashboard/src/batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [mosquitto-test.conf:1-5](file://mosquitto-test.conf#L1-L5)
- [FEATURE_EXTRACTION_README.md:1-99](file://FEATURE_EXTRACTION_README.md#L1-L99)

## Core Components
This section maps the security-relevant behavior of each core component.

### FastAPI Prediction Service
- Exposes `/health`, `/predict`, and `/predict/batch`.
- Loads model artifacts during application startup; if loading fails, `/health` returns a 503 and prediction endpoints also return 503 when artifacts are unavailable.
- Single-row prediction validates the JSON schema through Pydantic and rejects unsupported values.
- Batch endpoint enforces a 50 MB upload limit, decodes UTF-8 text, cleans the provided file name, and delegates CSV parsing and classification to the batch module.
- Errors from prediction and batch processing are logged and mapped to appropriate HTTP status codes without exposing internal stack traces to clients.

Security implications:
- No built-in authentication or authorization is present.
- Input validation is strong at the API boundary but should be combined with rate limiting, request size limits, and TLS termination at a reverse proxy.
- Error responses avoid leaking implementation details, which is good practice.

**Section sources**
- [backend/main.py:38-132](file://backend/main.py#L38-L132)
- [backend/README.md:1-52](file://backend/README.md#L1-L52)

### Model Loading and Prediction Contract
- The model directory path is fixed relative to the backend package.
- Artifact loading reads `features.json`, `label_mapping.json`, and a serialized pipeline.
- Metadata is validated: feature names must be unique non-empty strings; label mapping must map class names to integer IDs; the pipeline must expose a `predict` method.
- Prediction requires all required features, restricts value types to string, number, boolean, or null, rejects non-finite floats, and maps predicted IDs back to class names.

Security implications:
- Frozen model loading prevents training or modification at runtime.
- Strict metadata validation protects against malformed artifact directories.
- Type and finiteness checks reduce risk from malformed or adversarial feature payloads.

**Section sources**
- [backend/model.py:13-70](file://backend/model.py#L13-L70)
- [backend/model.py:81-118](file://backend/model.py#L81-L118)

### Batch CSV Processing
- Enforces a maximum upload size of 50 MB.
- Strips optional UTF-8 BOM and rejects empty files.
- Parses CSV headers and requires all model feature columns.
- Recognizes one unambiguous label column among allowed names.
- Processes data in chunks, tracks classified and rejected records, truncates per-record detail and rejection detail to bounded sizes, and reports aggregate counts for the full file.
- Rejection reasons are preserved so operators can diagnose encoder failures.

Security implications:
- Chunked processing reduces memory pressure.
- Output truncation prevents excessively large responses while preserving accurate totals.
- Label column recognition avoids inferring labels from filenames.

**Section sources**
- [backend/batch.py:21-27](file://backend/batch.py#L21-L27)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/batch.py:168-206](file://backend/batch.py#L168-L206)

### Dashboard Client Validation
- Performs client-side validation before sending requests.
- For single-row prediction, it ensures all required features are filled, converts values according to feature metadata, enforces known categories where applicable, and validates numeric constraints.
- For batch uploads, it checks file type, emptiness, and size against the same 50 MB limit.
- Displays health status and error messages from the backend.

Security implications:
- Client-side validation improves usability but must not be treated as the only security boundary.
- The dashboard trusts the backend’s response shape and displays errors safely.

**Section sources**
- [dashboard/src/App.tsx:418-551](file://dashboard/src/App.tsx#L418-L551)
- [dashboard/src/App.tsx:781-800](file://dashboard/src/App.tsx#L781-L800)
- [dashboard/src/batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [dashboard/src/modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)

### PCAP Feature Extraction and Validation
- Provides a CLI to extract 33 TCP/MQTT features from PCAP files using TShark.
- Validates TShark installation and version.
- Builds TShark commands with explicit display filters, field extraction, and CSV output formatting.
- Parses TShark output into a DataFrame, validates column count and ordering, and writes the result CSV.
- Validates extracted features against expected columns, missing values, numeric ranges, and saved category vocabularies when available.

Security implications:
- External command execution depends on trusted arguments; operator-controlled paths and decode-as parameters must be sanitized.
- Large PCAP files may require significant CPU and I/O resources; resource limits should be enforced externally.
- Validation helps ensure downstream model compatibility and reduces unexpected runtime failures.

**Section sources**
- [FEATURE_EXTRACTION_README.md:1-99](file://FEATURE_EXTRACTION_README.md#L1-L99)
- [src/extract_pcap.py:30-116](file://src/extract_pcap.py#L30-L116)
- [src/extract_pcap.py:131-235](file://src/extract_pcap.py#L131-L235)
- [src/feature_extractor.py:33-96](file://src/feature_extractor.py#L33-L96)
- [src/feature_extractor.py:148-165](file://src/feature_extractor.py#L148-L165)
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [src/feature_extractor.py:273-380](file://src/feature_extractor.py#L273-L380)
- [src/feature_validator.py:37-105](file://src/feature_validator.py#L37-L105)
- [src/feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [src/feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)

### Local Mosquitto Test Broker
- Listens on loopback address `127.0.0.1` port `1884`.
- Allows anonymous connections.
- Disables persistence.
- Enables detailed logging.

Security implications:
- Loopback binding limits exposure to the local machine.
- Anonymous access is acceptable only for isolated local testing.
- Persistence disabled reduces disk leakage risk in temporary environments.

**Section sources**
- [mosquitto-test.conf:1-5](file://mosquitto-test.conf#L1-L5)

## Architecture Overview
The MQTTGuard security architecture relies on layered controls rather than a single mechanism.

```mermaid
sequenceDiagram
participant Browser as "Dashboard"
participant Proxy as "Reverse Proxy / WAF"
participant API as "FastAPI"
participant Model as "Model Artifacts"
participant Batch as "Batch Processor"
Browser->>Proxy : HTTPS request
Proxy->>API : Forwarded request after authN/authZ
API->>Model : Load or use frozen artifacts
alt Single-row prediction
API->>API : Validate JSON schema and feature types
API->>Model : predict_class()
Model-->>API : Class name and ID
API-->>Browser : Prediction response
else Batch CSV upload
API->>API : Enforce upload size and UTF-8 decoding
API->>Batch : analyse_csv()
Batch->>Model : Chunked predictions
Batch-->>API : Batch summary and truncated detail
API-->>Browser : Batch result
end
```

**Diagram sources**
- [backend/main.py:57-122](file://backend/main.py#L57-L122)
- [backend/model.py:81-118](file://backend/model.py#L81-L118)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)

## Detailed Component Analysis

### Input Validation and Request Sanitization
- Single-row prediction uses a Pydantic model with extra fields forbidden, ensuring only the expected `features` object is accepted.
- Feature values are restricted to JSON scalars, with additional checks for finite numbers and supported types.
- Batch CSV upload enforces:
  - Maximum upload size of 50 MB.
  - UTF-8 text decoding.
  - Required feature columns.
  - One unambiguous label column.
  - Chunked processing and bounded result detail.
- File name parameter is cleaned to base name and length-limited before being included in reporting.

Recommended hardening:
- Add reverse proxy request size limits even though the API has its own limit.
- Add rate limiting and throttling for `/predict` and `/predict/batch`.
- Add CORS policies restricting origins to the dashboard domain.
- Add Content Security Policy and other browser security headers at the proxy.

**Section sources**
- [backend/main.py:30-36](file://backend/main.py#L30-L36)
- [backend/main.py:64-85](file://backend/main.py#L64-L85)
- [backend/main.py:87-129](file://backend/main.py#L87-L129)
- [backend/batch.py:21-27](file://backend/batch.py#L21-L27)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [dashboard/src/batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)

### Protection Against Common Web Vulnerabilities
- SQL injection is not directly relevant because the API does not query a database.
- Command injection risk exists in the PCAP extraction tool through subprocess invocation of TShark; operator-controlled arguments must be validated and constrained.
- Path traversal is mitigated by cleaning uploaded file names, but absolute paths should still be avoided in production configurations.
- Denial-of-service risks include large CSV uploads, large PCAP files, and expensive model preprocessing; enforce limits at multiple layers.
- Information disclosure is partially mitigated by generic error responses, but logs may contain sensitive details and should be protected.

Recommended hardening:
- Use a reverse proxy with TLS, request size limits, rate limiting, and IP allowlists.
- Restrict TShark invocation to trusted users and validate all CLI arguments.
- Store logs outside web-accessible directories and rotate them securely.
- Avoid exposing `/docs` or debug interfaces in production.

**Section sources**
- [backend/main.py:71-83](file://backend/main.py#L71-L83)
- [backend/main.py:108-121](file://backend/main.py#L108-L121)
- [src/extract_pcap.py:66-96](file://src/extract_pcap.py#L66-L96)
- [src/feature_extractor.py:122-147](file://src/feature_extractor.py#L122-L147)
- [src/feature_extractor.py:217-232](file://src/feature_extractor.py#L217-L232)

### Authentication and Authorization Patterns
Current state:
- No built-in authentication or authorization in the FastAPI endpoints.
- Health and prediction endpoints are publicly reachable unless protected by infrastructure.

Recommended patterns:
- Reverse proxy authentication using OAuth2, OpenID Connect, or mutual TLS.
- API key validation via middleware or proxy header inspection.
- Role-based access control separating analysts, operators, and administrators.
- Least privilege for model artifacts, configuration files, and log directories.

Implementation options:
- Add FastAPI dependency injection for authenticated requests.
- Integrate an identity provider through a reverse proxy and propagate user identity via headers.
- Maintain an allowlist of permitted source networks for the prediction API.

**Section sources**
- [backend/main.py:57-122](file://backend/main.py#L57-L122)

### API Key Management and Access Control Strategies
Recommended approach:
- Issue short-lived API keys or tokens scoped to specific operations.
- Store keys in a secrets manager rather than environment variables or configuration files.
- Rotate keys regularly and revoke compromised keys immediately.
- Log access events without including secret values.
- Restrict batch endpoints more strictly than single-row prediction due to higher resource usage.

Operational controls:
- Enforce per-user or per-client quotas.
- Monitor failed authentication attempts and suspicious request patterns.
- Separate development, staging, and production access controls.

[No sources needed since this section provides general guidance]

### Secure Configuration of External Dependencies

#### TShark
- Verify TShark is installed and accessible before extraction.
- Pin TShark versions and validate checksums.
- Run extraction under a restricted service account.
- Limit input file size and processing time.
- Do not pass untrusted paths or decode-as mappings directly from user input.

**Section sources**
- [src/feature_extractor.py:148-165](file://src/feature_extractor.py#L148-L165)
- [src/extract_pcap.py:66-96](file://src/extract_pcap.py#L66-L96)

#### MQTT Brokers
- Bind listeners to loopback or private networks in development.
- Require authentication and encryption in production.
- Disable anonymous access except in isolated test environments.
- Disable persistence unless required, and protect stored data.
- Use separate brokers for capture, analysis, and production traffic.

**Section sources**
- [mosquitto-test.conf:1-5](file://mosquitto-test.conf#L1-L5)

#### Model Artifacts
- Treat model directories as immutable artifacts.
- Validate `features.json`, `label_mapping.json`, and pipeline integrity.
- Store artifacts in read-only volumes or signed repositories.
- Never train or modify models through the prediction API.

**Section sources**
- [backend/model.py:13-70](file://backend/model.py#L13-L70)

### Environment-Specific Configuration Management
Recommended structure:
- Separate configuration for development, staging, and production.
- Use environment variables for secrets and sensitive paths.
- Use configuration files for non-sensitive settings such as listener ports, chunk sizes, and limits.
- Validate configuration at startup and fail fast on invalid values.

Secrets handling:
- Use a secrets manager or encrypted vault.
- Inject secrets into the process environment at runtime.
- Avoid committing secrets to version control.
- Audit secret access and rotation policies.

Configuration file security:
- Restrict file permissions to the service account.
- Encrypt configuration files at rest.
- Exclude configuration files from logs and error responses.

[No sources needed since this section provides general guidance]

### Network Security Considerations
- Terminate TLS at a reverse proxy or load balancer.
- Restrict inbound traffic to the dashboard and API ports.
- Allow only necessary outbound connections for TShark and broker communication.
- Use firewalls to isolate the prediction service, broker, and data directories.
- Monitor network flows for unusual MQTT activity or excessive API usage.

[No sources needed since this section provides general guidance]

### Secure Communication Protocols
- Use HTTPS for dashboard-to-proxy and proxy-to-API communication.
- Use TLS for MQTT broker connections in production.
- Prefer mutually TLS for high-security environments.
- Validate certificates and reject weak cipher suites.

[No sources needed since this section provides general guidance]

### Vulnerability Assessment Guidelines
- Perform static analysis on Python and TypeScript code.
- Scan dependencies for known vulnerabilities.
- Test input validation with malformed JSON, oversized CSVs, and unexpected feature values.
- Validate TShark integration with crafted PCAP files.
- Assess model artifact integrity and compatibility.
- Review logs for sensitive information leaks.

[No sources needed since this section provides general guidance]

### Security Audit Procedures
- Verify authentication and authorization controls.
- Confirm TLS configuration and certificate validity.
- Inspect firewall rules and network segmentation.
- Review secrets storage and rotation practices.
- Validate rate limits, upload limits, and resource quotas.
- Check that logs do not contain secrets or raw payloads.
- Test recovery procedures for model loading failures and broker outages.

[No sources needed since this section provides general guidance]

## Dependency Analysis
The following diagram shows how components depend on each other and where security boundaries matter most.

```mermaid
graph LR
Dashboard["Dashboard App.tsx"] --> API["FastAPI main.py"]
Dashboard --> BatchTools["batchTools.ts"]
Dashboard --> ModelMetadata["modelMetadata.ts"]
API --> ModelModule["model.py"]
API --> BatchModule["batch.py"]
OfflineCLI["extract_pcap.py"] --> Extractor["feature_extractor.py"]
OfflineCLI --> Validator["feature_validator.py"]
Extractor --> TShark["External TShark Process"]
TestBroker["mosquitto-test.conf"] --> OfflineCLI
```

**Diagram sources**
- [dashboard/src/App.tsx:96-256](file://dashboard/src/App.tsx#L96-L256)
- [dashboard/src/batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [dashboard/src/modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [backend/main.py:38-132](file://backend/main.py#L38-L132)
- [backend/model.py:13-70](file://backend/model.py#L13-L70)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [src/extract_pcap.py:30-116](file://src/extract_pcap.py#L30-L116)
- [src/feature_extractor.py:33-96](file://src/feature_extractor.py#L33-L96)
- [src/feature_validator.py:37-105](file://src/feature_validator.py#L37-L105)
- [mosquitto-test.conf:1-5](file://mosquitto-test.conf#L1-L5)

**Section sources**
- [backend/main.py:38-132](file://backend/main.py#L38-L132)
- [backend/model.py:13-70](file://backend/model.py#L13-L70)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [dashboard/src/App.tsx:96-256](file://dashboard/src/App.tsx#L96-L256)
- [dashboard/src/batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [dashboard/src/modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [src/extract_pcap.py:30-116](file://src/extract_pcap.py#L30-L116)
- [src/feature_extractor.py:33-96](file://src/feature_extractor.py#L33-L96)
- [src/feature_validator.py:37-105](file://src/feature_validator.py#L37-L105)
- [mosquitto-test.conf:1-5](file://mosquitto-test.conf#L1-L5)

## Performance Considerations
- Batch CSV processing uses chunked reading to reduce memory usage.
- Result detail is truncated to prevent excessively large responses while preserving accurate totals.
- Model prediction is performed against a frozen pipeline; no training occurs at request time.
- TShark extraction can be CPU- and I/O-intensive for large PCAP files.

Recommendations:
- Configure chunk sizes and result truncation based on workload expectations.
- Use asynchronous workers or queueing for large batch jobs.
- Monitor CPU, memory, disk I/O, and TShark process lifetimes.
- Cache repeated health checks and baseline metrics where appropriate.

**Section sources**
- [backend/batch.py:21-27](file://backend/batch.py#L21-L27)
- [backend/batch.py:108-165](file://backend/batch.py#L108-L165)
- [backend/model.py:81-118](file://backend/model.py#L81-L118)
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)

## Troubleshooting Guide
Common issues and their security-related diagnostics:

- Model artifacts unavailable:
  - Health endpoint returns 503.
  - Logs indicate failure to load model artifacts.
  - Action: verify model directory, permissions, and artifact integrity.

- Invalid feature payload:
  - Single-row prediction returns 422 for missing or unsupported features.
  - Action: ensure all 33 features are present and match expected types and categories.

- Batch CSV upload failures:
  - 413 for oversized files.
  - 422 for non-UTF-8 content or missing required columns.
  - Action: check file encoding, size, and column schema.

- TShark not found or failing:
  - Extraction CLI reports missing executable or command failure.
  - Action: install TShark, verify PATH, validate decode-as and display filter arguments.

- Category incompatibility:
  - Validation reports unseen categories or incompatible records.
  - Action: align feature extraction with the saved preprocessing vocabulary.

**Section sources**
- [backend/main.py:57-85](file://backend/main.py#L57-L85)
- [backend/main.py:87-121](file://backend/main.py#L87-L121)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [backend/model.py:81-118](file://backend/model.py#L81-L118)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [src/extract_pcap.py:131-235](file://src/extract_pcap.py#L131-L235)
- [src/feature_extractor.py:122-165](file://src/feature_extractor.py#L122-L165)
- [src/feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)

## Conclusion
MQTTGuard’s current security posture relies on strong input validation, frozen model artifacts, bounded batch processing, and careful separation of concerns between the dashboard, backend, and offline extraction tools. Production deployments should add authentication, authorization, TLS, rate limiting, secrets management, and network isolation. External dependencies such as TShark and MQTT brokers require hardened configuration, least-privilege execution, and ongoing monitoring. Regular vulnerability assessments and security audits will help maintain a robust and defensible deployment.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Configuration Templates

#### Minimal Production API Deployment
- Enable HTTPS termination at a reverse proxy.
- Restrict API access to authorized networks or identities.
- Set request size limits below or equal to the API’s 50 MB limit.
- Enable rate limiting per client or IP.
- Protect `/docs` or disable it in production.
- Store model artifacts in read-only storage.
- Configure structured logging without secrets.

[No sources needed since this section provides general guidance]

#### Secure Mosquitto Broker Template
- Bind listeners to private or loopback interfaces.
- Require username/password or certificate-based authentication.
- Enable TLS with strong cipher suites.
- Disable anonymous access.
- Restrict publish/subscribe permissions per client.
- Use persistent storage only when required and encrypt it.
- Monitor broker logs and connection metrics.

**Section sources**
- [mosquitto-test.conf:1-5](file://mosquitto-test.conf#L1-L5)

#### TShark Integration Hardening
- Install a pinned, verified TShark binary.
- Run extraction under a dedicated service account.
- Validate all CLI arguments server-side.
- Limit input file size and processing timeout.
- Isolate PCAP input and output directories.
- Avoid logging raw packet data.

**Section sources**
- [src/feature_extractor.py:122-165](file://src/feature_extractor.py#L122-L165)
- [src/extract_pcap.py:66-96](file://src/extract_pcap.py#L66-L96)