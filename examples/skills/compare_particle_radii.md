# Compare two particle radii

Use get_configuration and report the model, material pair, current particle
radius in micrometres, protocol and model calibration limitations. Ask which two
radii to compare if the user has not specified them. Keep other inputs fixed.

Use validate_simulation with changes.parameters.an_part for each candidate.
Only use submit_simulation when bounded run tools are enabled and the configured
budget permits both candidates. Do not change the user's material selectors.
For composite anodes, an_part refers to primary graphite; do not change the
secondary silicon radius unless explicitly requested.

Keep each job ID, poll with get_job_status, then obtain get_result_summary for
completed jobs. Compare measured final voltage, capacity and energy with units.
Report failed runs and unavailable metrics. Explain that numerical sensitivity
is not experimental validation. Respect time and round limits; never retry
indefinitely or request arbitrary code execution.
