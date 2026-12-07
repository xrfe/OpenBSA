"""Dependency boundaries, stable metadata and injected use-case behavior."""
import ast
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest
from modules.catalog import get_registry
from modules.application.simulation import SimulationService

ROOT = Path(__file__).resolve().parents[1]
LEGACY = json.loads((ROOT / "tests/fixtures/architecture_contract_v1.json").read_text())


@pytest.mark.parametrize("group", ["parameter_save", "ai_snapshot", "reset_extra", "run_extra"])
def test_existing_control_order_and_membership_are_preserved(group):
    assert list(get_registry().fields(group)) == LEGACY[group]


@pytest.mark.parametrize("family", ["ecm", "electrochemical", "degradation"])
def test_result_sources_are_numerically_unchanged(family):
    assert get_registry().result_sources(family) == LEGACY["source_maps"][family]


def test_direct_parameter_names_and_si_scales_are_preserved():
    actual = {p.key: [p.parameter, p.scale] for p in get_registry().parameters}
    assert actual == LEGACY["direct_parameters"]


@pytest.mark.parametrize("model", ["DFN", "SPMe", "SPM", "ECM"])
def test_capability_adapter_has_no_behavior_changes(model):
    from modules.simulations.pybamm_models import get_model_capabilities
    assert get_model_capabilities(model) == LEGACY["capabilities"][model]


def test_catalog_is_cached_and_cannot_be_mutated():
    registry = get_registry()
    assert get_registry() is registry
    with pytest.raises(TypeError):
        registry.models["new"] = registry.models["SPM"]
    with pytest.raises(TypeError):
        registry.groups["ai_parameters"] = ("unrestricted",)
    # Callers get a fresh mapping rather than mutating extraction globally.
    registry.result_sources("ecm")["voltage"] = "incorrect"
    assert registry.result_sources("ecm")["voltage"] == "Voltage [V]"


def test_catalog_import_has_no_web_solver_provider_or_storage_side_effects(tmp_path):
    script = '''
import sys
from pathlib import Path
from modules.catalog import get_registry
get_registry()
assert not any(name in sys.modules for name in ('dash','pybamm','numpy','requests'))
assert not Path('cache').exists()
'''
    # A separate interpreter is required: the normal test session imports Dash.
    environment = __import__("os").environ.copy()
    environment["PYTHONPATH"] = str(ROOT)
    subprocess.run([sys.executable, "-B", "-c", script], cwd=tmp_path,
                   env=environment, capture_output=True, text=True, check=True)


@pytest.mark.parametrize("folder", ["core", "application"])
def test_inner_layers_do_not_import_ui_or_infrastructure(folder):
    for path in (ROOT / "modules" / folder).glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            imports = ([node.module or ""] if isinstance(node, ast.ImportFrom) else
                       [n.name for n in node.names] if isinstance(node, ast.Import) else [])
            assert all(name.split(".")[0] not in {"dash", "pybamm", "flask", "requests", "sqlite3"} for name in imports)
            assert all(not name.startswith("modules.") or name.startswith(("modules.core", "modules.application")) for name in imports)


def test_rejected_configuration_never_reaches_queue_or_physics():
    calls = []
    service = SimulationService(validate=lambda c: ["unsupported pair"],
        preflight=lambda c: calls.append("physics"),
        jobs=SimpleNamespace(submit=lambda *a: calls.append("submit")))
    with pytest.raises(ValueError, match="unsupported pair"):
        service.submit(object(), "owner")
    assert calls == []


def test_service_preserves_session_and_worker_boundary():
    calls = []
    config = object()
    def submit(request, session, inputs):
        calls.append((request, session, inputs))
        return "exact-job"
    service = SimulationService(validate=lambda c: [], preflight=lambda c: None,
        jobs=SimpleNamespace(submit=submit),
        runner=SimpleNamespace(run_simulation=lambda request, path: (request, path)))
    assert service.submit(config, "session-owner", "inputs.json") == "exact-job"
    assert calls == [(config, "session-owner", "inputs.json")]
    assert service.run(config, "inputs.json") == (config, "inputs.json")


def test_physical_preflight_is_explicit_and_uses_injected_adapter():
    calls = []
    service = SimulationService(validate=lambda c: [], preflight=lambda c: calls.append(c))
    config = object()
    service.validate(config)
    assert calls == []
    service.validate(config, physical=True)
    assert calls == [config]


def test_ui_and_ai_are_using_the_same_field_authority():
    from modules.parameters.parameter_io import FIELDS
    from modules.ai_chat.context import SNAPSHOT_FIELDS
    from modules.callbacks.run_callbacks import RESET_EXTRA_FIELDS, SIMULATION_EXTRA_FIELDS
    registry = get_registry()
    assert tuple(FIELDS) == registry.fields("parameter_save")
    assert SNAPSHOT_FIELDS == registry.fields("ai_snapshot")
    assert RESET_EXTRA_FIELDS == registry.fields("reset_extra")
    assert SIMULATION_EXTRA_FIELDS == registry.fields("run_extra")


def test_ai_permissions_do_not_automatically_expand_to_backend_fields():
    allowed = get_registry().fields("ai_parameters")
    assert "an_thk" in allowed and "initial_soc" in allowed
    assert "pack_initial_soc" not in allowed and "python_code" not in allowed


def test_persisting_new_control_does_not_grant_ai_write_permission(monkeypatch):
    from modules.parameters import features
    with monkeypatch.context() as patch:
        patch.setattr(features, "PERSISTED_FIELDS", features.PERSISTED_FIELDS + ("future_control",))
        get_registry.cache_clear()
        try:
            registry = get_registry()
            assert "future_control" in registry.fields("parameter_save")
            assert "future_control" not in registry.fields("ai_parameters")
        finally:
            get_registry.cache_clear()


def test_domain_contracts_and_engine_do_not_import_presentation(tmp_path):
    script = '''
import sys
from modules.parameters import ElectrodeParams
from modules.protocols import ProtocolManager, CyclingProtocol, ProtocolStep
from modules.simulations.contracts import SimulationConfig
from modules.sim_manager import SimulationManager
from modules.ai_chat.tools import SimulationTools
SimulationManager(cache_enabled=False)
assert 'dash' not in sys.modules
assert 'modules.parameters.parameters_ui' not in sys.modules
assert 'modules.protocols.protocols_ui' not in sys.modules
assert 'modules.ai_chat.ai_chat_ui' not in sys.modules
'''
    environment = __import__("os").environ.copy()
    environment["PYTHONPATH"] = str(ROOT)
    subprocess.run([sys.executable, "-B", "-c", script], cwd=tmp_path,
                   env=environment, capture_output=True, text=True, check=True)


def test_contradictory_registered_options_are_rejected():
    from modules.core.features import DegradationSpec, compose_options
    a = DegradationSpec("a", "A", (), (("thermal", "lumped"),))
    b = DegradationSpec("b", "B", (), (("thermal", "isothermal"),))
    with pytest.raises(ValueError, match="Conflicting model option"):
        compose_options([a, b])


def test_legacy_class_imports_still_resolve_to_same_domain_contract():
    from modules.sim_manager import SimulationConfig
    from modules.simulations.contracts import SimulationConfig as DomainConfig
    from modules.protocols.protocols_ui import ProtocolStep
    from modules.protocols.contracts import ProtocolStep as DomainStep
    from modules.parameters.parameters_ui import ElectrodeParams
    from modules.parameters.contracts import ElectrodeParams as DomainElectrode
    assert SimulationConfig is DomainConfig
    assert ProtocolStep is DomainStep
    assert ElectrodeParams is DomainElectrode


@pytest.mark.parametrize("working", ["negative", "positive"])
def test_working_electrode_sources_are_topology_specific(working):
    sources = get_registry().result_sources("working", working=working)
    assert sources["working_lam_percent"] == f"Loss of active material in {working} electrode [%]"
    assert sources["working_secondary_ocp_v"] == f"X-averaged {working} electrode secondary open-circuit potential [V]"
