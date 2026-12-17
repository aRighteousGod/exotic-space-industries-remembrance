"""Launch one isolated Open RV session and address only its authenticated review tag."""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import time
import uuid

from media_core import identity, read_json, run_process, select_frames, write_json
from tooling import HERE


def environment(review):
    env = os.environ.copy()
    support = Path(review['directory']) / 'support'
    env.update(RV_SUPPORT_PATH=str(support), APPDATA=str(support / 'appdata'), LOCALAPPDATA=str(support / 'localappdata'),
               ESIR_REVIEW_MANIFEST=str(Path(review['directory']) / 'review.json'),
               ESIR_REVIEW_ID=review['review_id'], RVPUSH_RV_EXECUTABLE_PATH='none', PYTHONDONTWRITEBYTECODE='1')
    return env


def is_running(pid):
    """Check only the recorded process. Never kill or reuse a discovered RV session."""
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        if ctypes.get_last_error() == 87:
            return False
        raise RuntimeError('Cannot verify the assigned viewer process; retain its session and caches')
    try:
        code = wintypes.DWORD()
        if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)):
            raise RuntimeError('Cannot read assigned viewer process state')
        return code.value == 259
    finally:
        kernel.CloseHandle(handle)


def control(review, request, tools):
    viewer = review.get('viewer')
    if not viewer or viewer['tag'] != 'esir-' + review['review_id']:
        raise ValueError('This review has no assigned viewer; open it first')
    command = request.get('command', 'status')
    allowed = ('status', 'play', 'pause', 'step', 'sample', 'seek', 'loop', 'speed', 'zoom', 'pan',
               'comparison', 'bookmark', 'save', 'close', 'crop', 'annotate', 'snapshot')
    if command not in allowed:
        raise ValueError('Unknown viewer command: ' + command)
    payload = dict(request)
    if command in ('seek', 'loop'):
        source_index = request.get('source', 0)
        if type(source_index) is not int or not 0 <= source_index < len(review['sources']):
            raise ValueError('Invalid source index')
        indices = select_frames(review['sources'][source_index], request['selection'])
        payload['indices'] = indices
        if command == 'seek' and len(indices) != 1:
            raise ValueError('Seek requires exactly one identified source frame')
    token = uuid.uuid4().hex
    folder = Path(review['directory']) / 'support' / 'commands'
    folder.mkdir(exist_ok=True)
    path = folder / (token + '.json')
    response = folder / (token + '.response.json')
    payload.update(command=command, review_id=review['review_id'], nonce=token)
    write_json(path, payload)
    code = 'import esir_review; esir_review.dispatch(' + repr(str(path)) + ')'
    run_process([tools['rvpush'], '-tag', viewer['tag'], 'py-exec', code], env=environment(review), timeout=30)
    deadline = time.monotonic() + 30
    while not response.exists() and time.monotonic() < deadline:
        time.sleep(0.1)
    if not response.exists():
        raise RuntimeError('Tagged viewer did not acknowledge the command; see viewer.log')
    result = read_json(response)
    if result.get('review_id') != review['review_id'] or result.get('nonce') != token:
        raise ValueError('Viewer response identity mismatch')
    if result.get('error'):
        raise RuntimeError('Open RV: ' + result['error'])
    review['view'].update(result.get('view', {}))
    viewer['last_response'] = result
    return result


def open_viewer(review, tools):
    if not all(key in tools for key in ('rv', 'rvpush', 'rvio')):
        raise ValueError('The pinned Open RV portable payload is not installed completely')
    if review.get('viewer'):
        # Never create a second instance merely because a command timed out.
        if is_running(review['viewer']['pid']):
            return control(review, {'command': 'status'}, tools)
        review['viewer'] = None
    directory = Path(review['directory'])
    support = directory / 'support'
    python = support / 'Python'
    python.mkdir(parents=True, exist_ok=True)
    (support / 'commands').mkdir(exist_ok=True)
    (support / 'prefs').mkdir(exist_ok=True)
    (support / 'appdata').mkdir(exist_ok=True)
    (support / 'localappdata').mkdir(exist_ok=True)
    extension = python / 'esir_review.py'
    shutil.copyfile(HERE / 'openrv' / 'esir_review.py', extension)
    ready = support / 'ready.json'
    ready.unlink(missing_ok=True)
    tag = 'esir-' + review['review_id']
    with socket.socket() as reservation:
        reservation.bind(('127.0.0.1', 0))
        port = reservation.getsockname()[1]
    startup = "(__import__('sys').path.insert(0," + repr(str(python)) + "),__import__('esir_review').start())"
    args = [tools['rv'], '-network', '-networkHost', '127.0.0.1', '-networkPort', str(port), '-networkTag', tag, '-networkPerm', '1',
            '-prefsPath', str(support / 'prefs'), '-noPrefs', '-autoRetime', '0', '-resampleMethod', 'nearest',
            '-geometry', '100', '100', '1200', '850', '-pyeval', startup]
    session = directory / 'session.rv'
    if session.exists():
        args.append(str(session))
    with (directory / 'viewer.log').open('ab') as log:
        process = subprocess.Popen(args, env=environment(review), stdout=log, stderr=log)
    review['viewer'] = {'tag': tag, 'port': port, 'pid': process.pid, 'extension': identity(extension), 'command': args}
    write_json(directory / 'review.json', review)
    deadline = time.monotonic() + 55
    while not ready.exists() and process.poll() is None and time.monotonic() < deadline:
        time.sleep(0.2)
    if not ready.exists():
        raise RuntimeError(f'Open RV failed to become ready (exit={process.poll()}); inspect {directory / "viewer.log"}')
    result = read_json(ready)
    if result.get('error'):
        raise RuntimeError('Open RV extension startup: ' + result['error'])
    for attempt in range(20):
        try:
            return control(review, {'command': 'status'}, tools)
        except RuntimeError as error:
            if 'exited 11' not in str(error) or process.poll() is not None or attempt == 19:
                raise
            time.sleep(0.2)


def close_viewer(review, tools):
    if not is_running(review['viewer']['pid']):
        # A user may close the window, or the application may exit unexpectedly.
        # Preserve its last saved evidence and release consumers only after exit.
        directory = Path(review['directory'])
        result = {'already_closed': True, 'session_exists': (directory / 'session.rv').is_file(),
                  'saved_state_exists': (directory / 'viewer-state.json').is_file(),
                  'boundary': 'Last saved state retained; unsaved edits after that state are unknown'}
        review['viewer'] = None
        review['last_viewer_close'] = result
        return result
    result = control(review, {'command': 'close'}, tools)
    deadline = time.monotonic() + 30
    while is_running(review['viewer']['pid']) and time.monotonic() < deadline:
        time.sleep(0.1)
    if is_running(review['viewer']['pid']):
        raise RuntimeError('Viewer shutdown was not acknowledged; retain consumer caches')
    review['viewer'] = None
    review['last_viewer_close'] = {'saved_and_closed': True}
    return result
