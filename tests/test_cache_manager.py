"""Cache schema, session path boundaries and filtered history."""
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pytest
from modules.cache_manager import CacheManager, collect_all_ui_inputs

@pytest.fixture
def cache(tmp_path, monkeypatch):
    manager = CacheManager(str(tmp_path / "cache"))
    monkeypatch.setattr(manager.parameters_manager, "get_model_parameters", lambda *args: {"Nominal cell capacity [A.h]": 5})
    return manager

def test_roundtrip_by_path_and_basename(cache):
    data = {"geometry": {"type": "pris"}, "label": "Battery μm", "unused": None}
    path = cache.save_ui_inputs(data, "SPM", "cccv")
    loaded = cache.load_ui_inputs(path)
    assert loaded["ui_parameters"] == {"geometry": {"type": "pris"}, "label": "Battery μm"}
    assert cache.load_ui_inputs(Path(path).name) == loaded
    assert loaded["metadata"]["model_type"] == "SPM"

def test_cache_rejects_other_session_paths(cache, tmp_path):
    path = tmp_path / "private.json"
    path.write_text('{"secret": true}')
    with pytest.raises(ValueError, match="this session"):
        cache.load_ui_inputs(str(path))

def test_filtering_works_without_model_filter(cache):
    cache.save_ui_inputs({}, "SPM", "cccv")
    expected = cache.save_ui_inputs({}, "DFN", "pulse")
    cache.save_ui_inputs({}, "SPMe", "cccv")
    assert cache.get_latest_inputs_file(protocol_type="pulse") == expected
    assert len(cache.list_cached_inputs(model_type="SPM")) == 1

def test_concurrent_saves_have_distinct_complete_files(cache):
    with ThreadPoolExecutor(max_workers=4) as pool:
        paths = list(pool.map(lambda n: cache.save_ui_inputs({"run": n}, "SPM", "cccv"), range(12)))
    assert len(set(paths)) == 12
    assert sorted(cache.load_ui_inputs(path)["ui_parameters"]["run"] for path in paths) == list(range(12))

def test_corrupt_file_is_not_listed(cache):
    (cache.inputs_dir / "ui_inputs_broken.json").write_text("broken")
    assert cache.list_cached_inputs() == []

def test_active_geometry_and_disabled_pack_snapshot():
    data = collect_all_ui_inputs(geometry_type="pouch", pouch_L=100, pouch_W=80, pouch_T=6,
                                 protocol_type="cccv", cccv_phases=["charging"])
    assert data["geometry"]["type"] == "pouch"
    assert data["geometry"]["pouch"] == {"length": 100, "width": 80, "thickness": 6}
    assert data["geometry"]["pack"] == {}
    assert "cylindrical" not in data["geometry"]
