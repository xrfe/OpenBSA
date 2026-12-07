"""Local reproducible solver/transport measurements, isolated from the UI session.

Run with the project Python: tools/benchmark_ui.py [--workers]. No cloud calls.
Reports server callback latency (not browser paint/GPU latency).
"""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import argparse
import json
import os
import statistics
import time
from dataclasses import asdict


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers',action='store_true')
    args = parser.parse_args()
    directory = ROOT/'cache/performance-probe'
    directory.mkdir(parents=True,exist_ok=True)
    os.chdir(directory)
    from app import create_app
    from flask import session
    from modules.result_transport import store_result,resolve_result,display_figure
    app = create_app()
    try:
        import psutil
        parent = psutil.Process()
    except ImportError:
        parent = None
    def rss():
        if parent is None: return None
        return parent.memory_info().rss
    report = {'scope':'Local server callbacks and solver processes, not browser paint latency',
              'python':sys.version.split()[0],'rss_before_bytes':rss()}
    n = 50000
    dense = {'time':list(range(n)),'voltage':[3.5+(i%500)/1000 for i in range(n)],'current':[1.0]*n}
    dense['voltage'][23456]=4.5
    with app.server.test_request_context('/'):
        session['openbsa_session']='dense-transport-benchmark'
        start=time.perf_counter(); raw=json.dumps(dense,separators=(',',':')).encode(); baseline=time.perf_counter()-start
        start=time.perf_counter(); ref=store_result(dense); cold=time.perf_counter()-start
        durations=[]
        for _ in range(5):
            start=time.perf_counter(); restored=resolve_result(ref); durations.append(time.perf_counter()-start)
        assert restored==dense
        start=time.perf_counter(); fig=display_figure({'data':[{'type':'scatter','x':dense['time'],'y':dense['voltage']}]}); plot_time=time.perf_counter()-start
        report['dense_display_stress']={'points':n,'full_json_bytes':len(raw),'reference_bytes':len(json.dumps(ref).encode()),
            'baseline_json_encode_ms':baseline*1000,'cold_store_ms':cold*1000,'resolve_median_ms':statistics.median(durations)*1000,
            'display_points':len(fig['data'][0]['x']),'display_json_bytes':len(json.dumps(fig).encode()),'display_sampling_ms':plot_time*1000,
            'spike_preserved':max(fig['data'][0]['y'])==4.5,'full_resolution_equal':restored==dense}
    if args.workers:
        from modules.job_manager import get_job_manager
        from modules.sim_manager import create_simulation_config_from_structured_data
        from tests.test_simulation_regressions import configured_inputs
        from tests.test_ai_providers import callback
        jobs=get_job_manager()
        client=app.server.test_client();client.get('/')
        with client.session_transaction() as data: owner=data['openbsa_session']
        report['runs']=[]
        def wait(ids,owners):
            peak=rss() or 0; peak_children=0; max_active=0
            until=time.monotonic()+100
            while time.monotonic()<until:
                states=[jobs.get(job,who) for job,who in zip(ids,owners)]
                max_active=max(max_active,sum(item['status']=='running' for item in states))
                if parent:
                    peak=max(peak,rss())
                    children=0
                    for child in parent.children(recursive=True):
                        try: children+=child.memory_info().rss
                        except psutil.Error: pass
                    peak_children=max(peak_children,children)
                if all(item['status'] not in ('running','queued') for item in states):
                    return states,{'parent_peak_rss_bytes':peak,'children_peak_rss_bytes':peak_children,'observed_running_jobs':max_active}
                time.sleep(.05)
            raise RuntimeError('Benchmark job did not finish in 100 seconds')
        for model in ('SPM','SPMe','DFN','ECM'):
            config=create_simulation_config_from_structured_data(configured_inputs());config.model_type=model
            started=time.perf_counter();job=jobs.submit(config,owner)
            states,memory=wait([job],[owner]);state=states[0]
            if state['status']!='completed': raise RuntimeError(str(state['error']))
            timings=[];sizes=[]
            for tick in range(5):
                start=time.perf_counter()
                response=callback(app,client,'poll_simulation',{'simulation_job_poll':tick,'simulation_job_store':job},'simulation_job_poll.n_intervals')
                timings.append((time.perf_counter()-start)*1000);sizes.append(len(response.data))
                if response.status_code!=200: raise RuntimeError(response.get_data(as_text=True)[:300])
                assert '_result_ref' in response.get_json()['response']['sim_results_store']['data']
            full=len(json.dumps(state['result']).encode())
            report['runs'].append({'model':model,'wall_seconds':time.perf_counter()-started,'status':state['status'],
                'points':len(state['result']['time']),'full_result_json_bytes':full,'callback_response_bytes':max(sizes),
                'callback_median_ms':statistics.median(timings),'callback_max_ms':max(timings),**memory})
        configs=[]
        for model in ('SPM','DFN'):
            config=create_simulation_config_from_structured_data(configured_inputs());config.model_type=model;configs.append(config)
        started=time.perf_counter()
        ids=[jobs.submit(config,'concurrent-'+str(i)) for i,config in enumerate(configs)]
        states,memory=wait(ids,['concurrent-0','concurrent-1'])
        report['concurrency']={'wall_seconds':time.perf_counter()-started,'statuses':[item['status'] for item in states],**memory}
        jobs.close()
    report['rss_after_bytes']=rss()
    target=ROOT/'performance-results.json'
    target.write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__': main()
