"""Transactional study records in the same database as their worker jobs."""
import json
import time
import uuid


INTERRUPTIONS = ("Application stopped", "Supervisor stopped", "Worker supervisor stopped")


def initialize(db):
    if "study_id" not in {row["name"] for row in db.execute("PRAGMA table_info(jobs)")}:
        db.execute("ALTER TABLE jobs ADD COLUMN study_id TEXT")
        db.execute("ALTER TABLE jobs ADD COLUMN study_summary TEXT")
    db.execute("""CREATE TABLE IF NOT EXISTS studies (
        id TEXT PRIMARY KEY, session TEXT NOT NULL, created REAL NOT NULL,
        state TEXT NOT NULL, snapshot TEXT NOT NULL
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS study_cases (
        study_id TEXT NOT NULL, position INTEGER NOT NULL, label TEXT NOT NULL, axes TEXT NOT NULL,
        config TEXT NOT NULL, job_id TEXT, attempts INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (study_id, position)
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS studies_owner ON studies(session, created)")
    db.execute("CREATE INDEX IF NOT EXISTS study_case_jobs ON study_cases(job_id)")


def create(db, session, snapshot, cases):
    if not session:
        raise ValueError("A session is required.")
    study_id = uuid.uuid4().hex
    db.execute("INSERT INTO studies VALUES (?, ?, ?, 'running', ?)",
               (study_id, session, time.time(), json.dumps(snapshot, allow_nan=False)))
    db.executemany("INSERT INTO study_cases (study_id,position,label,axes,config) VALUES (?, ?, ?, ?, ?)",
                   [(study_id, index, case["label"], json.dumps(case["axes"], allow_nan=False),
                     json.dumps(case["config"], allow_nan=False)) for index, case in enumerate(cases, 1)])
    return study_id


def listings(db, session):
    return [dict(row) for row in db.execute(
        "SELECT id,created,state FROM studies WHERE session=? ORDER BY created DESC, rowid DESC", (session,))]


def read(db, session, study_id, *, manifest=False):
    study = db.execute("SELECT * FROM studies WHERE session=? AND id=?", (session, study_id)).fetchone()
    if study is None:
        raise KeyError("Study unavailable in this session.")
    result = {key: study[key] for key in ("id", "created", "state")}
    configuration = ", study_cases.config" if manifest else ""
    result["cases"] = []
    for row in db.execute(
        f"""SELECT position,label,axes,study_cases.job_id,attempts,COALESCE(status,'pending') AS status,
                   error,study_summary, jobs.finished - jobs.started AS elapsed_s {configuration}
            FROM study_cases LEFT JOIN jobs ON jobs.id=study_cases.job_id
            WHERE study_cases.study_id=? ORDER BY position""", (study_id,)
    ):
        case = dict(row)
        case["axes"] = json.loads(case["axes"])
        summary = case.pop("study_summary")
        if summary:
            case.update(json.loads(summary))
        if manifest:
            case["config"] = json.loads(case["config"])
        result["cases"].append(case)
    if manifest:
        result["snapshot"] = json.loads(study["snapshot"])
    return result


def set_state(db, session, study_id, *, resume):
    state = db.execute("SELECT state FROM studies WHERE session=? AND id=?", (session, study_id)).fetchone()
    if state is None:
        raise KeyError("Study unavailable in this session.")
    if state["state"] == "completed":
        return
    if resume:
        db.execute(
            """UPDATE study_cases SET job_id=NULL WHERE study_id=? AND job_id IN
                   (SELECT id FROM jobs WHERE study_id=? AND status='failed' AND error IN (?, ?, ?))""",
            (study_id, study_id, *INTERRUPTIONS))
    db.execute("UPDATE studies SET state=? WHERE id=?", ("running" if resume else "paused", study_id))


def reconcile(db):
    # A lost supervisor interrupts the study. Resume retries only the affected operating point.
    db.execute("""UPDATE studies SET state='interrupted' WHERE state IN ('running','paused') AND EXISTS (
        SELECT 1 FROM study_cases JOIN jobs ON jobs.id=study_cases.job_id
        WHERE study_cases.study_id=studies.id AND jobs.status='failed' AND jobs.error IN (?, ?, ?)
    )""", INTERRUPTIONS)
    db.execute("""UPDATE studies SET state='completed' WHERE state IN ('running','paused') AND NOT EXISTS (
        SELECT 1 FROM study_cases LEFT JOIN jobs ON jobs.id=study_cases.job_id
        WHERE study_cases.study_id=studies.id AND (jobs.status IS NULL OR jobs.status IN ('running','queued'))
    ) AND NOT EXISTS (
        SELECT 1 FROM study_cases JOIN jobs ON jobs.id=study_cases.job_id
        WHERE study_cases.study_id=studies.id AND jobs.status='failed' AND jobs.error IN (?, ?, ?)
    )""", INTERRUPTIONS)


def admit_next(db, now):
    """Reserve one case when a worker slot is free, giving interactive jobs priority."""
    case = db.execute("""SELECT studies.id,studies.session,study_cases.position,study_cases.config
        FROM studies JOIN study_cases ON studies.id=study_cases.study_id
        WHERE studies.state='running' AND study_cases.job_id IS NULL AND NOT EXISTS (
            SELECT 1 FROM jobs WHERE jobs.session=studies.session
                AND jobs.status IN ('running','queued')
        )
        ORDER BY studies.created, study_cases.position LIMIT 1""").fetchone()
    if case is None:
        return None
    job_id = uuid.uuid4().hex
    db.execute("""INSERT INTO jobs (id,session,status,config,created,started,heartbeat,study_id)
                  VALUES (?,?,'queued',?,?,?,?,?)""",
               (job_id, case["session"], case["config"], now, now, now, case["id"]))
    db.execute("UPDATE study_cases SET job_id=?,attempts=attempts+1 WHERE study_id=? AND position=?",
               (job_id, case["id"], case["position"]))
    return job_id, case["session"]
