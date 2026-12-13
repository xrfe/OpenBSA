# Local workstation installation and operation

The first supported deployment target is one trusted user on a local workstation.
See [workstation release qualification](WORKSTATION_RELEASE_SCOPE.md) for
the measured engineering scope and verified Windows artifact.

Use Python 3.10–3.12. From a writable working directory, activate your environment
and install the source:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]" -c constraints-tested.txt
python -m pip check
openbsa --server --host 127.0.0.1 --port 8050
```

Normal startup uses Waitress with eight request threads. Debug mode is opt-in.
Keep the localhost binding for workstation use. The working directory owns
`cache/` and `logs/`; an installed wheel includes browser assets and model data.
The command-line `--config` file option is not implemented; use the documented
environment variables below. Do not rely on that option to change settings.

## Health and job diagnostics

- `GET /health/live` verifies that the HTTP process can answer.
- `GET /health/ready` verifies that the job supervisor thread is alive, the
  cache volume accepts a small write, and SQLite accepts a write transaction.
  A 503 identifies a stopped supervisor or unavailable store. A concurrent
  writer can briefly make the readiness probe fail. Retry before restarting.
- Find supervisor events in `logs/openbsa.log` and worker events in
  `logs/job-workers.log`. Filter by exact job ID. Records contain a stage,
  outcome code and OpenBSA release. Terminal records include elapsed seconds
  and termination status. They omit prompts, credentials, inputs and result
  arrays. Job failures also remain visible in the owning browser session.

## Backup, restore and rollback

Stop OpenBSA and wait for its workers to exit before copying data. Copy the
entire `cache/` directory, including `session.secret`, the SQLite job files
and the session directories. Keep the corresponding wheel, constraints and
`pip freeze` output with the backup. Retain the browser's session cookie and,
if configured, the same external signing secret. API keys entered through
the settings dialog must be entered again after restart.

Restore the cache to its **original working-directory path**. Existing
history indexes store absolute solution paths. Preserve the current
cache under a separate name before restoring a known-good copy. Install
the matching wheel into a clean virtual environment and run `pip check`.
Start OpenBSA from the original working directory and check readiness,
then reopen a saved solution from History. For a rollback, export any new
results you need as CSV or a versioned JSON report. Stop the app, archive the
current `cache/` with its wheel, and restore the pre-upgrade backup to
`cache/` at the original working-directory path. Start the previous wheel
with its matching dependencies. Verify readiness, the existing session and a
saved solution. Restore the newer archive with its own wheel to recover the
full PyBaMM state of results created after the upgrade. RC1 cannot reopen
charge solutions created by the RC2 or RC3 LG M50 v2 charge model.
Keep backups private.
Export analysis as CSV or a versioned JSON report for portable sharing.
Keep PyBaMM pickle files within trusted, local History storage.

## Local container

`docker compose up --build --wait` publishes only `127.0.0.1:8050`.
Named volumes retain app data and logs across recreation. The
`local-ai` profile can start Ollama on the internal Compose network.
Use `docker compose --profile local-ai up --build --wait`, pull the model
inside the Ollama container and set its URL to `http://ollama:11434` in
OpenBSA. The local Compose file has no reverse proxy or external database.
Ordinary `docker compose down` preserves data volumes.

## Jobs and recovery

`OPENBSA_MAX_JOBS` defaults to 2, `OPENBSA_MAX_QUEUED_JOBS` to 10, and
`OPENBSA_JOB_TIMEOUT` to 300 seconds. Set these before launching the app.
Start with one worker on a memory-constrained workstation. Simulation workers
are separate processes; cancel and timeout terminate the worker process.

SQLite stores job states/configurations/results in `cache/jobs.sqlite3`.
Queued jobs resume when the supervisor restarts. Interrupted running jobs are
marked failed rather than silently restarted. After an abrupt shutdown, stale
supervisors are detected after 30 seconds; worker watchdogs stop orphaned work.
Reloading the page starts a fresh workspace. Saved History Solutions and AI
provider settings remain available in the browser session.

Browser sessions have separate history, input snapshots, chat buffers and logs.
Keep `cache/session.secret` to preserve signed sessions between launches, or set
a stable `SECRET_KEY` in the environment. Back up the entire `cache/` directory
while the app is stopped. Clearing browser cookies loses access to that session.
Legacy shared history is not automatically assigned to a new private session.
Job expiry is disabled by default. Set `OPENBSA_JOB_RETENTION_DAYS` to a positive
number to expire terminal job records older than that age (checked hourly).
Queued/running jobs and separately saved solution history are excluded. SQLite
reuses freed pages; expiry does not immediately shrink the database file.
Monitor disk usage and back up before removing old data. Never delete a live
SQLite database.

History retains between 1 and 10 runs per session. The configured limit persists
across restarts. Legacy history indexes are backed up byte-for-byte before their
first write to schema version 1. Corrupt indexes and unsupported future schemas
raise an error and are preserved for recovery. Known legacy configuration fields
are normalized as well. This does not reassign shared history to a session or
guarantee compatibility of PyBaMM pickle files across versions.

Input snapshots and simulation configurations now use schema version 1. Reading
an unversioned input snapshot normalizes a copy without rewriting its source.
`CacheManager.migrate_ui_inputs(path)` explicitly upgrades the file with a
byte-for-byte backup; concurrent migrations share the history lock.

Legacy numerical arrays can be converted through
`modules.result_contract.migrate_legacy_result`, with explicit `source_units`
for each series and `current_convention` (`positive_discharge` or
`positive_charge`). Seconds/hours, Kelvin and fractional SOC are converted to
the canonical minutes, Celsius and percent. Ah/Wh are recalculated. Unknown
schemas, conflicting declared units and ambiguous capacity fields are rejected.
This is a backend migration API; no automatic legacy-result import is exposed.

`CacheManager.cleanup_old_files(days_old=30)` previews expired input snapshots.
Pass `dry_run=False` to apply the preview rules. It preserves snapshots referenced
by history or any retained job record, as well as malformed/future documents and
symlinks. Supply `jobs_database` when using a nondefault job database. Damaged
history or an unreadable database aborts cleanup. Backups and orphaned solution
files are not removed by this operation. No cleanup is enabled automatically.

## Orphan solution recovery

`SolutionHistory.quarantine_orphans(min_age_days=1)` previews old `sol_*.pkl`
files unreferenced by the current index or its legacy backups. Recent files,
symlinks and other filenames are excluded. A corrupt backup aborts recovery.
Pass `dry_run=False` to move candidates into the session's `quarantine/`
directory. Each move writes a durable JSON manifest first; the returned ticket
identifies the archived bytes. If a move fails, inspect the manifest and original
path before retrying. Quarantined files are never loaded or automatically deleted.

`SolutionHistory.restore_quarantined(ticket)` restores the original path and
refuses to overwrite an occupied path. It restores bytes only, without inventing
configuration or adding a history entry. Preserve the manifests for manual
reconciliation. These are backend maintenance APIs, not automatic startup tasks.

When a simulation solves but history saving fails, current results remain
available with a visible warning in the button, status and log. Export them
before closing the session. A completed job's numerical payload and its saved
PyBaMM history file are separate persistence paths.

## Verification and limitations

See [Scientific scope](SCIENTIFIC_SCOPE.md) for supported chemistry bundles,
protocol units, initial-SOC behavior and the circuit benchmark tolerances.
Unsupported chemistry, pack and degradation combinations fail admission checks.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
python -m pytest --tb=short -p no:cacheprovider
python -m pip wheel --no-deps --no-build-isolation --wheel-dir dist .
```

The active suite tests current public interfaces and real PyBaMM smoke runs.
Original tests for removed interfaces are retained in `docs/legacy-tests/` for
audit; test counts before and after this migration are not directly comparable.
Reference datasets, representative performance budgets and live AI-provider
round trips remain release gates. See [AI provider setup](AI_PROVIDERS_AND_SKILLS.md)
and the [workstation qualification scope](WORKSTATION_RELEASE_SCOPE.md).
Authentication and shared-server deployment remain future scope.
