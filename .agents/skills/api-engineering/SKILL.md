---
name: api-engineering
description: Design or change a Python HTTP API with clear contracts, security, and error behavior.
---

# API engineering

Use this skill when designing or changing HTTP routes, request and response contracts, authentication, or API error behavior in any Python service.

1. Inspect the existing API conventions, authentication requirements, and client-facing compatibility guarantees before changing a route.
2. Keep routes focused on HTTP translation and dependency wiring. Put application decisions in services and persistence in repositories.
3. Define bounded request and response schemas. Reject malformed or oversized input before processing it, and avoid echoing sensitive request values in errors.
4. Apply authentication and authorization at the narrowest consistent boundary. Fail closed when credentials or required configuration are missing.
5. Return stable status codes and safe, structured errors. Use centralized handling for expected validation and unexpected failures.
6. Test successful requests, invalid input, authentication, permission boundaries, and central error handling with local fakes; avoid live services.
