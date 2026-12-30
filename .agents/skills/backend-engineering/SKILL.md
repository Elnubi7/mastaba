---
name: backend-engineering
description: Implement Python application services, configuration, and infrastructure with explicit boundaries.
---

# Backend engineering

Use this skill when changing Python application structure, service logic, configuration, or shared infrastructure.

1. Read the repository's architecture and trace the import and call path before editing. Preserve its established layer names and dependency direction.
2. Keep transport concerns in API handlers, application orchestration in services, and external persistence in repositories or adapters.
3. Validate configuration at startup with actionable messages. Load secrets from environment-backed settings and keep them out of logs and exception text.
4. Make resource ownership explicit: create database engines lazily, scope sessions to a request or operation, and close resources deterministically.
5. Add the smallest abstraction that separates a real boundary. Avoid speculative extension points and hidden global state.
6. Test service decisions with fakes and configuration failures directly. Keep unit tests independent of databases, credentials, and networks.
