---
name: database-engineering
description: Change relational persistence, schemas, migrations, and repository behavior safely.
---

# Database engineering

Use this skill when changing relational data models, SQL, repositories, migrations, or database-backed retrieval.

1. Inspect the current schema, repository API, migration history, and database configuration before proposing a change.
2. Keep SQL and ORM queries inside the repository layer. Pass validated domain values into repositories and return typed records to services.
3. Use bound parameters for values, constrain result sizes, and validate filters. Never interpolate user-provided SQL fragments or identifiers.
4. Add a forward migration for persisted schema changes. Keep migrations ordered and review upgrade behavior against existing rows and indexes.
5. For vector storage, persist the embedding model and dimension with records. Reject incompatible searches; model or dimension changes need migration and re-indexing.
6. Test query construction, filtering, and result mapping without a live database where possible. Use isolated database tests only for behavior that cannot be verified otherwise.
