# Demo presets

Load these files through the existing Physical Parameters **Open** action after
selecting **SPM**, **CCCV**, and the geometry recorded in the JSON metadata.
Full cells use Cylindrical (21 × 70 mm); Li-counter-electrode recipes use Coin
(20 × 3.2 mm). Pack Simulation must be off.

Files load physical fields, one cycle and CCCV charging settings, including the
milliamps needed by coin cells. They do not switch geometry/model/protocol buttons.
`_ageing` enables all supported mechanisms for that recipe. Plain parameter imports
retain their existing behaviour.

See `docs/EXHIBIT_READINESS.md` for instructions, verification evidence and research
limitations. Regenerate with `python scripts/export_demo_presets.py` after changing
the common recipes in `modules/demo_presets.py`.
