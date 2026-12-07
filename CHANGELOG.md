# Changelog

All notable changes to OpenBSA will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-06

### Windows engineering release

- Qualified LG M50 DFN v2 for 5 A discharge and 1.5 A CCCV charge at 25 °C within the documented measurement scope. The charge protocol switches to CV at 4.2 V and ends at 50 mA.
- Reduced LG M50 profile submit time and history size while retaining PyBaMM's full saved state.
- Verified the Windows wheel, Chrome workflow, and version-matched backup and rollback on Windows 11 x64 with Python 3.12.
- Promoted the verified RC3 build with the existing simulation defaults and interface. See the [Windows production release record](docs/LG_M50_WINDOWS_PRODUCTION_RELEASE.md) for acceptance evidence and operating limits.

### Added
- Package structure for pip installation
- Command-line interface (`openbsa` and `openbsa-server` commands)
- Enhanced parameter validation with tooltips
- New battery parameters:
  - Anode effective electrode diffusivity (`an_D_eff`)
  - Anode reference exchange-current density (`an_i_ref`)
  - Cathode effective electrode diffusivity (`ca_D_eff`)
  - Cathode reference exchange-current density (`ca_i_ref`)
  - Current collector heat transfer coefficient (`kappa_eff_cc`)

### Changed
- Restructured project for pip distribution
- Updated validation system with comprehensive parameter ranges
- Enhanced tooltip system for better user guidance

### Fixed
- Parameter validation integration across all callbacks
- Tooltip display consistency

## [0.1.0] - 2025-01-XX

### Added
- Initial release of OpenBSA
- Web-based battery simulation interface
- PyBaMM integration for electrochemical modeling
- Multiple cell geometries (cylindrical, prismatic, pouch, coin)
- Protocol support (CCCV, Pulse, GITT, Custom)
- Real-time visualization and analysis
- Parameter validation and optimization
- Caching system for simulation data
- Comprehensive test suite
- Docker deployment support

### Features
- **Models**: DFN, SPMe, SPM, ECM
- **Materials**: Multiple anode and cathode chemistries
- **Protocols**: Flexible charging/discharging protocols
- **Visualization**: Interactive plots and dashboards
- **Export**: Multiple data export formats
- **Performance**: Optimized for large-scale simulations
