"""Summarize closed, identity-bound bullet benchmarks without rerunning them."""
from pathlib import Path
import hashlib
import importlib.util
import json
import statistics
import zipfile

ROOT=Path(__file__).resolve().parents[3]
OUTPUT=ROOT/'output/bullet-visuals/production-r1'
spec=importlib.util.spec_from_file_location('native_graphics_stats',ROOT/'scripts/qc/native_graphics_stats.py')
parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)


def collect():
    rows=[];sources=[]
    for mode in ('off','lean','standard'):
        result=json.loads((OUTPUT/(mode+'-performance.json')).read_text())
        assert result['overall_status']=='ok',result
        run_id=result['run_id'];archive=ROOT/'.factorio-qc/managed'/run_id/'evidence.zip'
        with zipfile.ZipFile(archive) as zipped:
            def read(suffix):
                names=[n for n in zipped.namelist() if n==suffix or n.endswith('/'+suffix)]
                assert len(names)==1,(suffix,names)
                return zipped.read(names[0])
            capture=json.loads(read('graphics-observation.json'))
            assert capture['passed'] and capture['run_id']==run_id
            csv=read('graphics.csv');destination=OUTPUT/'performance';destination.mkdir(exist_ok=True)
            path=destination/(mode+'-graphics.csv');path.write_bytes(csv)
            capture.update(sha256=hashlib.sha256(csv).hexdigest(),clean_exit=0)
            summary=parser.summarize(path,capture)
            inputs=json.loads(read('inputs.json'))['files']
            # Only forced fidelity and identity vary in loaded benchmark sources.
            # The benchmark owns control.lua and never imports the functional
            # suite or its trajectory helper; retain their hashes but exclude
            # them from this equivalence claim.
            sources.append({k:v for k,v in inputs.items() if k not in
                ('helper/performance-config.lua','helper/settings-updates.lua','helper/native-suite.lua','helper/physics.lua')})
        rows.append({'fidelity':mode,'run_id':run_id,'headless_means_ms':result['headless_mean_ms'],
            'headless_mean_ms':statistics.mean(result['headless_mean_ms']),
            'headless_p95_ms':result['headless_p95_ms'],'graphics':summary,'capture':capture,
            'shots_at_replay_tick_3500':result['ending']['shots'],'graphics_shots':result['graphics_ending']['shots'],
            'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest()})
    assert sources[0]==sources[1]==sources[2],'Benchmark source copies differ outside mode/identity'
    assert len({row['shots_at_replay_tick_3500'] for row in rows})==1
    baseline=rows[0]['headless_mean_ms']
    for row in rows:row['headless_delta_percent']=100*(row['headless_mean_ms']/baseline-1)
    report={'passed':True,'engine_version':'2.1.24','scene':'100 gun turrets and one electric Gatling turret',
        'source_equivalence':True,'unloaded_helpers_excluded':['native-suite.lua','physics.lua'],
        'headless_samples_per_mode':3,'headless_selected_ticks_per_sample':3000,
        'graphical_samples_per_mode':1,'rows':rows,
        'boundary':'Fixed private native scene on this workstation. Rendering uses a continuous warmed ten-second CSV interval; not tick-aligned. No multiplayer, package or full-QC claim.'}
    (OUTPUT/'performance-summary.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps([{'mode':r['fidelity'],'update_mean_ms':r['headless_mean_ms'],
        'gpu_draw':r['graphics']['metrics']['gpu-draw-engine'],'cpu_render':r['graphics']['metrics']['cpu-render'],
        'viewport':r['capture']['viewport']} for r in rows],indent=2))


if __name__=='__main__':collect()
