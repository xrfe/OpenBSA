"""Transport, scientific fidelity and incremental callback regressions."""
import copy
import json
import numpy as np
import pytest
from modules.result_transport import store_result,resolve_result,display_figure
from tests.test_ai_providers import callback


def test_result_reference_is_session_owned_and_full_resolution(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('OPENBSA_SESSION_CACHE',str(tmp_path/'shared-host-cache'))
    from app import create_app
    app = create_app()
    data = {"time":list(range(20000)),"voltage":[4.1]*20000}
    with app.server.test_request_context('/'):
        from flask import session
        session['openbsa_session']='owner'
        ref = store_result(data)
        from modules.result_transport import WorkerPayload
        assert store_result(WorkerPayload(json.dumps(data, separators=(",", ":")))) == ref
        assert len(json.dumps(ref))<150
        assert resolve_result(ref)==data
        mutable = resolve_result(ref); mutable['voltage'][0]=0
        assert resolve_result(ref)['voltage'][0]==4.1
        session['openbsa_session']='other'
        with pytest.raises(ReferenceError): resolve_result(ref)
        with pytest.raises(ReferenceError): resolve_result({'_result_ref':'../bad','_transport_version':1})


def test_line_sampling_retains_spike_endpoints_and_analysis_source():
    values = np.zeros(20000); values[12345]=100; values[9876]=-20
    fig = {'data':[{'type':'scatter','x':list(range(20000)),'y':values.tolist(),'customdata':[["label",float(i)] for i in range(20000)]}]}
    original = copy.deepcopy(fig)
    output = display_figure(fig)
    assert len(output['data'][0]['y'])<=1600
    assert max(output['data'][0]['y'])==100 and min(output['data'][0]['y'])==-20
    assert output['data'][0]['x'][0]==0 and output['data'][0]['x'][-1]==19999
    assert fig==original
    assert isinstance(output['data'][0]['customdata'][0][1],float)


def test_field_sampling_preserves_axes_and_full_color_range():
    z = np.zeros((300,1000)); z[1,1]=99
    fig = {'data':[{'type':'heatmap','x':list(range(1000)),'y':list(range(300)),'z':z.tolist()}]}
    output = display_figure(fig)['data'][0]
    assert len(output['z'])==len(output['y'])==256
    assert len(output['z'][0])==len(output['x'])==256
    assert output['zmax']==99
    assert len(fig['data'][0]['z'])==300


def test_idle_job_poll_stops_and_active_chat_restarts_it(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    from app import create_app
    from modules.ai_chat import runtime
    app = create_app(); client = app.server.test_client(); client.get('/')
    idle = callback(app,client,'poll_simulation',{'simulation_job_poll':1},'simulation_job_poll.n_intervals').get_json()['response']
    assert idle['simulation_job_poll']['disabled'] is True
    monkeypatch.setattr(runtime,'state',lambda session:{'running':True,'text':'Working','trace':[],'jobs':['exact-job']})
    output = callback(app,client,'display',{'chat_store':[{'role':'user','content':'Run'}]},'chat_store.data').get_json()['response']
    assert output['simulation_job_poll']['disabled'] is False
    assert output['simulation_job_store']['data']=='exact-job'


def test_streaming_sends_a_patch_without_reposting_history(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    from app import create_app
    from modules.ai_chat import runtime
    app = create_app(); client = app.server.test_client(); client.get('/')
    state = {'running':True,'text':'First','trace':[],'jobs':[]}
    monkeypatch.setattr(runtime,'state',lambda session:state)
    first = callback(app,client,'display',{'chat_store':[{'role':'user','content':'Explain'}]},'chat_store.data').get_json()['response']
    state['text']='First and second'
    output = callback(app,client,'stream_updates',{'stream_interval':1,'chat_render_state':first['chat_render_state']['data']},'stream_interval.n_intervals').get_json()['response']
    assert output['chat_history']['children']['__dash_patch_update']=='__dash_patch_update'
    spec = next(spec for spec in app.callback_map.values() if getattr(spec.get('callback'),'__name__','')=='stream_updates')
    assert all(item['id']!='chat_store' for item in spec['state'])
    assert 'ai_action_trace' not in output


def test_history_reference_keeps_the_recorded_capacity_in_dashboard(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    from app import create_app
    from tests.test_result_contract import profile
    app = create_app();client = app.server.test_client();client.get('/')
    with client.session_transaction() as data: owner=data['openbsa_session']
    with app.server.test_request_context('/'):
        from flask import session
        session['openbsa_session']=owner
        ref = store_result({'solutions':[profile()]})
    output = callback(app,client,'update_results_info_content',{'active_display_store':'results_info','sim_results_store':ref},'sim_results_store.data')
    assert output.status_code==200
    assert '2.00/4.00 Ah' in str(output.get_json())
