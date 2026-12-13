"""Coin selection is an explicit planar half-cell contract, not just a can shape."""
import math
import pytest
from modules.sim_manager import SimulationConfig
from modules.simulations.pybamm_models import PyBaMMModelManager
from modules.simulations.coin_geometry import COIN_DEFAULTS


@pytest.mark.parametrize("role,materials", [
    ("anode",("Graphite","Li-Metal")), ("cathode",("Li‑Metal","NMC"))])
def test_coin_config_preserves_selected_materials(role,materials):
    config = SimulationConfig(parameters={"geometry_type":"coin","anode_material":materials[0],"cathode_material":materials[1],
                                          "coin_working_electrode":"cathode" if role=="anode" else "anode"})
    assert (config.parameters["anode_material"],config.parameters["cathode_material"]) == materials
    assert all(key in config.parameters for key in COIN_DEFAULTS)


def prepared(overrides=None, role="anode"):
    config = SimulationConfig(parameters={"geometry_type":"coin",
        "anode_material":"Graphite" if role=="anode" else "Li‑Metal",
        "cathode_material":"Li-Metal" if role=="anode" else "NMC",**(overrides or {})})
    manager = PyBaMMModelManager()
    params = manager.get_model_parameters("DFN",{"anode":config.parameters["anode_material"],"cathode":config.parameters["cathode_material"]})
    params = manager.update_parameters(params,config.parameters)
    return config,manager,params


def test_disc_overlap_sets_single_planar_electrode_area():
    _,manager,params = prepared()
    area = params["Electrode height [m]"]*params["Electrode width [m]"]
    assert area == pytest.approx(math.pi*.014**2/4)
    assert params["Number of electrodes connected in parallel to make a cell"] == 1
    assert params["Cell volume [m3]"] == pytest.approx(math.pi*.02**2/4*.0032)
    assert manager.parameters_manager.last_parameter_audit["coin_stack_h"]["minimum_layer_stack_m"] < .0005


@pytest.mark.parametrize("role,positive,negative",[("anode",12e-6,24e-6),("cathode",24e-6,12e-6)])
def test_collectors_follow_their_ui_electrodes_after_domain_conversion(role,positive,negative):
    _,manager,params = prepared({"cu_thk":12.,"al_thk":24.},role=role)
    assert params["Positive current collector thickness [m]"] == pytest.approx(positive)
    assert params["Negative current collector thickness [m]"] == pytest.approx(negative)
    assert manager.parameters_manager.last_parameter_audit["coin_stack_h"]["minimum_layer_stack_m"] >= positive+negative


@pytest.mark.parametrize("overrides,message", [
    ({"coin_electrode_d":21},"fit inside"), ({"coin_sep_d":10},"cover both"),
    ({"coin_stack_h":.01},"exceed"), ({"coin_stack_h":5},"casing height"),
    ({"electrode_area_cm2":100},"overlapping")])
def test_impossible_coin_geometry_is_rejected(overrides,message):
    with pytest.raises(ValueError,match=message):
        prepared(overrides)


@pytest.mark.parametrize("role,material", [("anode","Graphite"),("anode","Graphite/Silicon"),
                                          ("anode","LTO"),("cathode","NMC")])
def test_coin_half_cells_solve_with_actual_disc_area(role,material):
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    from tests.test_scientific_scope import upload
    config = SimulationConfig(model_type="DFN",protocol_type="custom",
        parameters={"geometry_type":"coin",
                    "anode_material":material if role=="anode" else "Li‑Metal",
                    "cathode_material":material if role=="cathode" else "Li-Metal","initial_soc":.5},
        protocol_params={"file_contents":upload("step_type,duration,current\nCC,0.001,-0.001\n")})
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result,result.get("error")
    assert result["_provenance"]["cell_topology"] != "full cell"
    assert result["_provenance"]["electrode_area_m2"] == pytest.approx(math.pi*.014**2/4)


def test_coin_diagram_preserves_original_presentation():
    from modules.visualizations.factory import create_professional_geometry_view
    fig,_,subtitle,_ = create_professional_geometry_view("coin",None,None,None,None,None,
        None,None,None,20,3.2,[],1,1,coin_config={"coin_electrode_d":12,"an_thk":80})
    assert "Graphite versus Li" in subtitle
    from modules.visualizations.geometries.coin import plot_coin_cell
    original = plot_coin_cell(20,3.2)
    assert [trace.name for trace in fig.data] == [trace.name for trace in original.data]
    assert fig.layout.meta["presentation"] == "original coin schematic"


def test_coin_pack_view_does_not_show_cylindrical_pack():
    from modules.visualizations.factory import create_professional_geometry_view
    fig,_,subtitle,_ = create_professional_geometry_view("coin",None,None,None,None,None,
        None,None,None,20,3.2,["enable_pack"],2,2)
    assert not any(trace.type == "mesh3d" for trace in fig.data)


@pytest.mark.parametrize("anode,cathode", [("Graphite","NMC"),("Li-Metal","Li-Metal")])
def test_coin_requires_exactly_one_explicit_metal_selection(anode,cathode):
    with pytest.raises(ValueError,match="exactly one material selector"):
        SimulationConfig(parameters={"geometry_type":"coin","anode_material":anode,"cathode_material":cathode})


def test_geometry_redraw_preserves_material_selection_without_role_controls():
    from app import create_app
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    key,spec = next((k,s) for k,s in app.callback_map.items()
        if getattr(s.get("callback"),"__name__","") == "update_parameter_accordion_for_model")
    values = {"model_type_store":"DFN","geometry_type_store":"coin",
              "anode_material":"Graphite/Silicon","cathode_material":"Li-Metal"}
    response = client.post("/_dash-update-component",json={"output":key,
        "outputs":{"id":"physical-params-container","property":"children"},
        "inputs":[{**item,"value":values.get(item["id"])} for item in spec["inputs"]],
        "state":[{**item,"value":values.get(item["id"])} for item in spec["state"]],
        "changedPropIds":["geometry_type_store.data"]})
    assert response.status_code == 200
    controls = {}
    def walk(node):
        if isinstance(node,dict):
            props = node.get("props",{})
            if isinstance(props.get("id"),str):
                controls[props["id"]] = props
            for item in node.values():
                walk(item)
        elif isinstance(node,list):
            for item in node:
                walk(item)
    walk(response.get_json())
    assert controls["anode_material"]["value"] == "Graphite/Silicon"
    assert controls["cathode_material"]["value"] == "Li-Metal"
    assert not controls["anode_material"].get("disabled",False)
    assert not controls["cathode_material"].get("disabled",False)
    assert "coin_working_electrode" not in client.get("/_dash-layout").get_data(as_text=True)

def test_dash_has_no_duplicate_unhashed_outputs():
    """Duplicate outputs without allow_duplicate can disable the entire browser app."""
    from app import create_app
    app = create_app()
    seen = set()
    for spec in app.callback_map.values():
        outputs = spec["output"] if isinstance(spec["output"],list) else [spec["output"]]
        for output in outputs:
            if output.allow_duplicate:
                continue
            target = (output.component_id,output.component_property)
            assert target not in seen,target
            seen.add(target)
