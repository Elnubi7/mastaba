---
name: testing-quality-engineering
description: Add reliable tests and quality checks for Python application components.
---

# Testing and quality engineering

Use this skill when adding or changing tests, fixtures, lint configuration, or validation workflows for a Python component.

1. Identify observable behavior and failure cases at the component boundary. Prefer a small set of meaningful assertions over tests tied to implementation details.
2. Use temporary directories and deterministic fakes for filesystem, database, provider, and tool behavior. Keep ordinary tests independent of API keys, Docker, and network access.
3. Cover valid behavior, invalid inputs, expected errors, and important security or permission boundaries.
4. Test generated output by creating a fresh project and exercising its imports and tests, rather than checking only template metadata.
5. Run the project's complete test suite and configured lint and format checks. Report unavailable checks as blocked and preserve failing assertions until the cause is understood.
6. Keep cross-platform tests portable: use pathlib, explicit UTF-8, and platform-neutral process arguments.
