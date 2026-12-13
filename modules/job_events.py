"""Structured worker lifecycle records without request or result payloads."""
import json
import logging

from constants import __version__

logger = logging.getLogger("openbsa.jobs")


def record(job_id, stage, code, *, duration=None, termination=None):
    fields = {"job_id": job_id, "stage": stage, "code": code, "release": __version__}
    if duration is not None:
        fields["duration_s"] = round(max(0, duration), 3)
    if termination is not None:
        fields["termination"] = termination
    logger.info("%s", json.dumps(fields, separators=(",", ":")))
