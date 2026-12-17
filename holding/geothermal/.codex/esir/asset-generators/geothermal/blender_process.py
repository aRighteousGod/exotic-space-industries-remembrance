"""Launch Blender with native thread limits; no external affinity polling.

Blender's --threads/FIXED setting owns render parallelism. OIDN_NUM_THREADS
explicitly bounds the CPU denoiser; OIDN_SET_AFFINITY=0 keeps Blender's existing
choice to disable OIDN thread pinning. These variables affect only this child.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess

THREADS=14


def child_environment(parent):
    env=dict(parent)
    requested=int(env.get('OIDN_NUM_THREADS','0'))
    if requested<0:
        raise ValueError('OIDN_NUM_THREADS must be nonnegative')
    env['OIDN_NUM_THREADS']=str(min(THREADS,requested) if requested else THREADS)
    env['OIDN_SET_AFFINITY']='0'
    return env


def run_blender(command, *, cwd, log_path, receipt_path, check=False):
    command=[str(value) for value in command]
    if not command or Path(command[0]).name.lower()!='blender.exe':
        raise ValueError('This entry point launches Blender only')
    prefix=command[:command.index('--')] if '--' in command else command
    if '--threads' not in prefix or prefix[prefix.index('--threads')+1]!=str(THREADS):
        raise ValueError('Blender argv must retain the approved14fixed workers')
    log_path,receipt_path=Path(log_path),Path(receipt_path)
    if log_path.resolve()==receipt_path.resolve() or log_path.exists() or receipt_path.exists():
        raise FileExistsError('Retain existing logs/receipts and reconcile before retry')
    env=child_environment(os.environ)
    record={'schema':1,'status':'starting','command':command,
            'implementation_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'started_utc':datetime.now(timezone.utc).isoformat(),'blender_threads':THREADS,
            'child_environment':{name:env[name] for name in ('OIDN_NUM_THREADS','OIDN_SET_AFFINITY')},
            'affinity_monitor':False,'scope':'Native Blender/OIDN worker limits. No external affinity correction or machine-wide environment change.'}
    receipt_path.write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
    try:
        with log_path.open('x',encoding='utf8') as log:
            flags=(subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name=='nt' else 0
            with subprocess.Popen(command,cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=flags) as process:
                record.update(status='running',process_id=process.pid)
                receipt_path.write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
                returncode=process.wait()
        record.update(status='exited',exit_code=returncode,finished_utc=datetime.now(timezone.utc).isoformat())
    except Exception as error:
        record.update(status='failed',error=str(error),finished_utc=datetime.now(timezone.utc).isoformat())
        raise
    finally:
        receipt_path.write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
    result=subprocess.CompletedProcess(command,returncode)
    if check:result.check_returncode()
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',type=Path)
    parser.add_argument('log',type=Path)
    parser.add_argument('cwd',type=Path)
    parser.add_argument('receipt',type=Path)
    args=parser.parse_args()
    command=json.loads(args.command.read_text(encoding='utf-8-sig'))
    if not isinstance(command,list) or not command or not all(isinstance(value,str) for value in command):
        parser.error('Command must be a nonempty string argv array')
    raise SystemExit(run_blender(command,cwd=args.cwd,log_path=args.log,receipt_path=args.receipt).returncode)
