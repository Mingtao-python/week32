# Product A Test Evidence

Environment: Windows 11, Python 3.12.10, SQLite 3.49.1.

Final automated result:

```text
25 passed in 1.62s
```

The suite validates:

- persistence across closing and reopening the SQLite file
- tenant, user, owner, and document integrity
- predictable invalid-input failures
- parameterized injection resistance
- metadata-filtered exact cosine search
- cross-tenant document denial
- cache miss, hit, expiry, invalidation, and Redis outage fallback
- SQLite backup and restore
- identical-vector cosine behavior and dimension mismatch

The first test run found that a missing owner was correctly raising the product's
`InputError`, but the test expected a raw foreign-key exception. The test was
corrected to verify the public API contract, and the final suite passed.
