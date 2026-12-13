# OpenBSA

Open Battery Simulation Agent is a local, browser-based tool for configuring
and running lithium-ion battery simulations with PyBaMM. It supports DFN, SPMe,
SPM, and ECM, along with cycling protocols, interactive plots, and CSV export.
An AI assistant and small-pack simulations are optional.

## Install and run

Use a virtual environment with Python 3.10–3.12. Python 3.12 is recommended.
Install the package and start the application from a writable directory.

```sh
python -m pip install openbsa
openbsa --server --host 127.0.0.1 --port 8050
```

Open [http://127.0.0.1:8050](http://127.0.0.1:8050). For a first run, keep the
default Graphite/NMC DFN configuration and select **Run Simulation**. Open
**Results → Cell Performance** to plot voltage, current, and capacity.

For optional pack support, install `openbsa[pack]`. Manual simulations work
without an AI provider or API key.

## Documentation and scope

- [Setup, examples, and troubleshooting](https://github.com/xrfe/OpenBSA#install-and-run)
- [AI providers and local models](https://github.com/xrfe/OpenBSA/blob/main/docs/AI_PROVIDERS_AND_SKILLS.md)
- [Supported configurations and limitations](https://github.com/xrfe/OpenBSA/blob/main/docs/SCIENTIFIC_SCOPE.md)
- [Windows LG M50 DFN v2 qualification](https://github.com/xrfe/OpenBSA/blob/main/docs/LG_M50_WINDOWS_PRODUCTION_RELEASE.md)

The engineering qualification applies to the named profile and the locked
Windows release bundle under its documented conditions. OpenBSA is licensed
under the [BSD 3-Clause License](https://github.com/xrfe/OpenBSA/blob/main/LICENSE).
