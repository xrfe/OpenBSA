# Exhibit simulation recipes and release checks

These are numerically checked research demonstrations, not fitted commercial-cell
models or an assertion that every arbitrary combination of editable inputs works.
The UI layout, colour theme, results columns and Run/Cancel lifecycle are retained.

## Loading a visitor demonstration

1. Select **SPM** under Battery Model for the fastest interactive demonstrations.
   Select **CCCV** under Cycling Protocols.
2. Choose **Cylindrical**, 21 mm diameter and 70 mm height, for full cells.
   Choose **Coin**, 20 mm casing diameter and 3.2 mm casing height, for any
   `*_lithium` or `lithium_*` recipe. Leave Pack Simulation off.
3. Use **Import Materials** on the existing Physical Parameters dashboard (or
   the existing **Open** action where available) to load a JSON file from
   `examples/demo_presets/`. If the introductory view is shown, revisit the
   Physical Parameters heading after inspecting a material to show its dashboard.
4. Review the material selectors, enabled degradation modes and CCCV fields, then
   press the existing Run Simulation button. The file loads one charging phase,
   one cycle, material fields and CCCV current/voltage/cutoff settings.

The files intentionally do not silently switch the selected geometry, model or
protocol. Ordinary parameter-only imports continue to leave protocol fields alone.
The JSON `metadata` records the required selections. Re-open the same file after
manually changing material/model selections if you want to restore its fields.

| File stem | Working chemistry | Nominal imposed charge current |
| --- | --- | --- |
| `graphite_nmc` | Graphite/NMC | 2.5 A |
| `composite_nmc` | Graphite/silicon/NMC | 2.5 A |
| `lto_nmc` | LTO/NMC research example | 1 A |
| `graphite_lco` | Graphite/LCO | 1 A |
| `lithium_nmc` | NMC versus Li | 1 mA |
| `lithium_lco` | LCO versus Li | 1 mA |
| `graphite_lithium` | Graphite versus Li | 3 mA |
| `composite_lithium` | Graphite/silicon versus Li | 3 mA |
| `lto_lithium` | LTO versus Li, research example | 1 mA |

`_ageing` files enable all mechanisms allowed for that recipe: graphite and
composites have SEI/plating/LAM/cracking; LTO excludes plating; Li/NMC permits SEI
only. No ageing bundle is supplied for LCO. Graphite/silicon has independent
primary/secondary OCPs, kinetics, transport and phase-specific degradation data.
Silicon mechanics and LTO properties remain uncalibrated research assumptions.
Coin currents are milliamps because the reaction area is a single electrode disc,
not the wound electrode area of a cylindrical cell.

## Defects corrected

- Composite initialization previously scanned a potential interval inflated by
  the silicon OCP endpoint regularizer. Its 401 samples could miss the physical
  voltage root. The initializer now bounds the search using admissible cathode
  lithium inventory before solving the voltage and SOC roots. It retains phase
  concentration bounds and lithium conservation; it does not change the user's
  cutoffs or invent lithium to make an inconsistent cell run.
- Hidden lower/upper protocol fields now use the same material-specific voltage
  defaults as the UI. Charge-only half cells no longer inherit a 2.5 V full-cell
  lower cutoff. Pulse and GITT also receive their working chemistry's window.
- The ideal LTO/Li research example defaults to 1.4–1.7 V, avoiding the nearly
  depleted/saturated endpoints implied by its previous 1.2–1.9 V window.
  The graphite/silicon versus Li demonstration uses 0.1–0.8 V to stay below
  silicon's finite delithiation OCP endpoint rather than targeting 1.5 V.
- Later-step solver errors stop the run instead of returning earlier partial
  steps as a successful completed result. Phase execution, termination and skipped
  steps are recorded in live/history results and AI summaries. A CV duration limit
  is explicitly distinguished from reaching the requested current cutoff.
- Unsupported material recipes are rejected explicitly before queue submission.
  Lithium-metal particle ageing, LTO plating and unsupported chemistry/degradation
  combinations cannot silently substitute another model. Invalid parameter files
  leave existing values intact and display an Invalid file status with details.

## Verification coverage

`tests/test_exhibit_protocols.py` uses the same collector, configuration builder
and protocol generators as the UI, followed by real PyBaMM solves. It includes
the exact saved graphite/silicon DFN CCCV/all-degradation failure; full CCCV
experiments for SPM/SPMe/DFN over the supplied recipes with baseline and all
allowed ageing modes; and complete pulse, GITT and uploaded CSV protocols over
the SPM material recipes. This is a defined verification matrix, not every possible
degradation subset, mesh, current, temperature or protocol a visitor could enter.
Tests check finite results and actual phase coverage, not just a successful return.

`tests/test_exhibit_validation.py` covers initialized lithium conservation across
SOC and silicon OCP branches, unreachable cutoffs, material-window defaults,
unsupported recipes, partial solver-error handling and real Dash preset imports.
Broader physics, history, AI, result contract and original UI tests remain required.
Current run logs use the `test-results-exhibit-*.txt` prefix.

Final consolidated verification on 2026-10-21, PyBaMM 26.10.1.1:

- **82 protocol cases passed**, 88 upstream/deprecation warnings, 642.24 s:
  one exact reported DFN failure, 48 CCCV cases (16 recipe/ageing choices × three
  models), 27 complete SPM pulse/GITT/custom experiments, and six full SPM
  charge/rest/discharge cycles. Evidence: `test-results-exhibit-release.txt`
  and machine-readable `test-results-exhibit-release.xml`.
- **133 broader regression checks passed**, 56 warnings, 207.39 s: modular
  degradation, scientific scope, history, result contract, original UI, AI
  providers/lifecycle, parameter imports and exhibit validation. Evidence:
  `test-results-exhibit-regressions.txt`.
- Final import/history/UI checks: **42 passed**, 22 warnings, 18.03 s
  (`test-results-exhibit-import-history-final.txt`). Final validation/UI checks
  after explicit CC duration-limit reporting: **33 passed**, 11 warnings, 4.59 s
  (`test-results-exhibit-final-validation.txt`). These checks overlap; their
  counts must not be added as distinct coverage.

An exported JSON alone is not verification evidence. All 16 supplied preset files
were decoded and loaded through real Dash callbacks. They restore physical fields
and CCCV inputs; invalid dashboard imports return only error feedback and leave
existing fields unchanged. The exact reported CCCV case also passed in the initial
isolated reproduction (104.74 s).

Live browser check: importing `composite_nmc_ageing.json` into SPM loaded the
Graphite/Silicon material, all four degradation selections and CCCV fields.
UI job `ba5f7c4359904256af22aba744cc7700` completed in 5.7 s. Both CC and CV
executed: CC reached 4.2 V after 1190.16 s, then CV ran for 7200 s. Final current
was -0.25375 A (positive-discharge convention), above the 0.05 A cutoff. The
existing button/dashboard correctly showed a warning; this is a time-limited
charge demonstration, not evidence of full charge. The warning reason is available
in Log Info and AI measured-result summaries. The original terminal-disabled Run
button behaviour was retained.

## Exhibit operating limits

Use operator-prepared recipes and a supervised station initially. Keep credentials
out of visitor chat, disable cloud sharing unless deliberately configured, and
limit concurrent jobs through the existing worker queue. Reset chat and restore
the preset between visitors. Long DFN ageing runs are less suitable for a quick
walk-up interaction than SPM. The pack workflow remains a separate limited demo,
not an ageing/BMS/fault/thermal-propagation simulator.

Before opening an unattended exhibit, still verify repeated browser interactions,
restart/recovery and long-session resource use on the actual exhibit workstation.
Numerical regression tests do not establish measured battery calibration or
unrestricted public-kiosk readiness.
