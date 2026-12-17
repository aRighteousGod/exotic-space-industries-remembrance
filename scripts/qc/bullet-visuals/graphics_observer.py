"""Read-only warm/terminal and child-window witness for private graphics benchmarks."""
from pathlib import Path
import json
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts/qc/factorio-2.1'))
from native_client import native_window_geometry


def observe(record,stop):
    run_id=record['run_id'];assert len(run_id)==32 and all(c in '0123456789abcdef' for c in run_id)
    output=Path(record['evidence'])/'graphics-observation.json'
    script_output=Path(record['write_data'])/'script-output'
    result={'run_id':run_id,'warm_observed':None,'terminal_observed_seconds':None,'maximum_poll_gap_seconds':0}
    started=time.time();clock=time.monotonic();previous=clock
    try:
        while time.monotonic()-clock<600 and not stop.wait(.1):
            now=time.monotonic();result['maximum_poll_gap_seconds']=max(result['maximum_poll_gap_seconds'],now-previous);previous=now
            for marker,key in [('bullet-performance-warm.json','warm_observed'),('bullet-performance-end.json','terminal_observed_seconds')]:
                path=script_output/marker
                if result[key] is None and path.exists() and path.stat().st_mtime>=started:
                    try:value=json.loads(path.read_text())
                    except json.JSONDecodeError:continue
                    assert value['run_id']==run_id
                    if key=='warm_observed':
                        result[key]={'elapsed_seconds':now-clock,'value':value}
                        command="Get-CimInstance Win32_Process -Filter \"Name = 'factorio.exe'\" | Where-Object { $_.CommandLine -like '*"+run_id+"*' -and $_.CommandLine -like '*--benchmark-graphics*' } | Select-Object -ExpandProperty ProcessId"
                        pids=subprocess.check_output(['powershell','-NoProfile','-Command',command],text=True,timeout=5).split()
                        assert len(pids)==1,'Expected exactly the owned graphical benchmark'
                        result['process_id']=int(pids[0]);result['viewport']=native_window_geometry(int(pids[0]))
                    else:result[key]=now-clock
            if result['terminal_observed_seconds'] is not None:break
        assert result['warm_observed'] and result['terminal_observed_seconds'] is not None,'Missing fresh native timing markers'
        assert result['terminal_observed_seconds']-result['warm_observed']['elapsed_seconds']>=20
        assert result['maximum_poll_gap_seconds']<2,'Ambiguous host polling gap'
        assert any(r['width']==1920 and r['height']==1080 for r in result.get('viewport',[])),'Expected a native 1920x1080 viewport'
        result['passed']=True
    except Exception as error:result.update(passed=False,error=str(error))
    output.write_text(json.dumps(result,indent=2)+'\n')
    return result
