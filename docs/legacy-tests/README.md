# Archived pre-migration test specifications

These originals are retained unchanged for audit. They reference removed modules,
classes and fraction-based parameter schemas, assume synthetic fallback output,
and include algorithms defined entirely inside tests. They are not a valid
release gate for the current application. Current files in `tests/` exercise the
supported interfaces and measured behavior. The original failures remain in
`test-results-after-foundation.txt`; passing-count comparisons across migration
are not meaningful. Do not reintroduce synthetic data or invented physics to
satisfy these old assumptions. Numerical-model validation still needs independent
reference datasets and tolerances beyond smoke tests.
