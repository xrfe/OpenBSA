# OpenBSA tutorials

## Set up and run a cell

1. Follow [Getting started](../getting_started.md) to install and open OpenBSA.
2. Keep the cylindrical Graphite/NMC DFN configuration and select **CCCV** with
   **Charging** enabled. Run the simulation.
3. Open **Results → Cell Performance**, select **Voltage**, **Current**, and
   **Capacity**, then click **Plot**. Use **Export** for the selected data.
4. Read the termination details in **Log Info**. If the CV phase timed out before
   the current cutoff, the voltage plateau and taper still appear in the plots.

## Set up another simulation

- [Model, chemistry, and protocol scope](../SCIENTIFIC_SCOPE.md) covers
  DFN, SPMe, SPM, ECM, Pulse, GITT, and custom protocol CSVs.
- [The parameter map](../P2D_PARAMETER_MAP.md) explains how the physical inputs
  reach PyBaMM. The [coin half-cell guide](../COIN_HALF_CELL.md) explains the
  working and counter electrodes.
- [Ageing mechanisms](../MODULAR_DEGRADATION.md) describes the supported
  combinations and their assumptions.
- [Nyquist and Bode plots](../SCIENTIFIC_SCOPE.md#differential-dfn-and-impedance)
  show how to sweep impedance at different states of charge and export the data.
- [The pack demo](../PACK_IMPLEMENTATION.md#run-the-demo-through-the-existing-ui)
  walks through a 2S2P configuration, pack-terminal CCCV, and result export.
- [The characterized LG M50 profile](../LG_M50_DFN_V2_PROFILE.md#open-a-characterized-cell)
  shows how to import a measured cell profile and reproduce the validation checks.

## Use AI or troubleshoot a run

- [AI providers and tools](../AI_PROVIDERS_AND_SKILLS.md) covers local and cloud
  settings, simulation permissions, and the action trace.
- [Local operations](../LOCAL_OPERATIONS.md#health-and-job-diagnostics) covers
  job status, logs, and health endpoints.
- [Development](../development.md) and the [architecture overview](../architecture.md)
  explain the source layout and testing workflow.
