"""User-authored Markdown workflows, scoped to one browser session."""
import re
from pathlib import Path
from .settings import ai_directory

BUILTIN_SKILLS = {
    "model_selection.md": "Model selection & physical assumptions",
    "numerical_verification.md": "Numerical verification",
    "measured_comparison.md": "Measured-data comparison",
}
BUILTIN_DIRECTORY = Path(__file__).with_name("workflows")

# Adapted scientific workflow guidance: K-Dense scientific-agent-skills/pybamm
# (MIT). Attribution and licence are retained in THIRD_PARTY_NOTICES.md.
SCIENTIFIC_GUIDANCE = """Scientific verification workflow:
Before interpreting a run, establish chemistry, parameter source, cell/pack
scope, initial SOC, temperature, protocol and current-sign convention from the
captured configuration and returned provenance. Parameter sets from publications
are reference parameterizations, not measurements of the user's particular cell.
Use the installed solver's actual capabilities; a newer PyBaMM version does not
automatically enable unimplemented OpenBSA tools or validate material parameters.
Convert C-rate to amperes with the applicable cell or pack Ah capacity. Changing
a nominal-capacity field alone does not resize electrode area or lithium inventory.
OpenBSA protocol current is positive charge, while result current is positive
discharge; preserve that distinction. Time in results is minutes, protocol
durations are hours, and displayed temperature is Celsius. Perform explicit
conversions before comparing data in seconds or Kelvin.
Distinguish solver sensitivity, spatial-mesh sensitivity, and (for coupled packs)
coupling-timestep sensitivity. Hold physics and protocol fixed and change one
numerical control at a time. Only submit supported candidate fields and stay
within the run/time budget. The current AI tools expose mesh_points, not solver
tolerance or pack-timestep overrides; report checks that cannot be executed.
One mesh doubling is a sensitivity check, not proof of convergence. Compare
corresponding phases using local elapsed time and also compare cutoff/event
times; never interpolate across a current discontinuity to claim convergence.
Check requested versus executed phases and termination reasons. A voltage event,
time limit, current cutoff, skipped phase or safety stop have different meanings.
Never label a duration-limited CV run as fully charged without the current cutoff.
Keep protocol and initialized parameter provenance together; an input snapshot
is not necessarily the fully initialized PyBaMM parameter set. Do not claim a
complete parameter export or reproducibility artifact unless the app returned it.
For measured comparisons, check current waveform, sign, units, time origin, SOC,
capacity and temperature before interpreting voltage residuals. Use overlapping
measured coverage only, disclose partial overlap and avoid extrapolation or
unrequested fitted time shifts. Discuss residuals by charge/rest/discharge phase,
voltage RMSE/MAE/bias and current mismatch only when actually computed. Describe
sample weighting: many rest samples can dominate a sample-weighted score.
A small voltage residual under a mismatched input current is not model validation.
Numerical convergence does not establish experimental accuracy or uniquely
identify kinetic/degradation parameters. Synthetic curves are regression evidence.
"""

EXAMPLE = """# Compare particle radii

Inspect the current configuration and report the model's scientific limitations.
Propose two supported particle radii, keeping materials and all other inputs fixed.
Validate each candidate before submitting it. Run only when bounded simulation
tools are enabled, and respect the configured run/time limits.
Use exact job IDs and measured summaries. Check phase coverage and termination
before comparing voltage, charge/discharge throughput and energy. A time-limited
CV stage is not evidence of full charge. Preserve current sign and units.
Describe this as physical-parameter sensitivity, not a mesh-convergence study.
Report failed runs and unavailable metrics. Do not claim calibration.
"""


def validate_name(name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}\.md",name):
        raise ValueError("Skill filename must be a simple name ending in .md")
    return name


def list_skills(session):
    folder = ai_directory(session)/"skills"
    saved = {p.name for p in folder.glob("*.md") if not p.is_symlink() and re.fullmatch(r"[A-Za-z0-9_-]{1,64}\.md",p.name)}
    return sorted(saved | set(BUILTIN_SKILLS))


def skill_label(session, name):
    if name not in BUILTIN_SKILLS:
        return name
    customized = (ai_directory(session)/"skills"/validate_name(name)).is_file()
    return BUILTIN_SKILLS[name] + (" (customized)" if customized else " (built-in)")


def read_skill(session,name):
    path = ai_directory(session)/"skills"/validate_name(name)
    if not path.exists() and not path.is_symlink() and name in BUILTIN_SKILLS:
        path = BUILTIN_DIRECTORY/name
    if path.is_symlink() or path.stat().st_size>32768:
        raise ValueError("Skill must be a regular Markdown file of at most 32 KiB")
    return path.read_text(encoding="utf-8")


def save_skill(session,name,content):
    name = validate_name(name)
    if not isinstance(content,str) or not content.strip() or len(content.encode("utf-8"))>32768:
        raise ValueError("Skill must contain Markdown text of at most 32 KiB")
    folder = ai_directory(session)/"skills"
    folder.mkdir(parents=True,exist_ok=True)
    if not (folder/name).exists() and not (folder/name).is_symlink() and len(list(folder.glob("*.md")))>=32:
        raise ValueError("At most 32 skill files per session")
    path = folder/name
    if path.is_symlink():
        raise ValueError("Skill must be a regular file")
    import uuid
    temporary = path.with_suffix(f".{uuid.uuid4().hex}.tmp")
    temporary.write_text(content,encoding="utf-8")
    temporary.replace(path)
    return name


def enabled_instructions(session,names):
    content = [(name,read_skill(session,name)) for name in names]
    if sum(len(text.encode("utf-8")) for _,text in content)>65536:
        raise ValueError("Combined enabled skills exceed 64 KiB")
    return "\n\n".join(f"<user_skill name='{name}'>\n{text}\n</user_skill>" for name,text in content)
