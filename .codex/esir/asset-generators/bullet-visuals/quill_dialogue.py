"""Explicitly requested, bounded Quill proposals; never apply graphs or preferences.

Import in live Blender after the user accepts Quill's normal consent dialog.
begin() and challenge() submit one bounded attempt each; poll() retains responses.
The user-facing consent boundary is enforced even though the lower API is detached.
"""
from pathlib import Path
import importlib
import hashlib
import json
import time

HERE=Path(__file__).resolve().parent
STATE=None


def backend():
    package='bl_ext.extensions_insydium_ltd.insydium_nexus'
    preferences=importlib.import_module(package+'.preferences')
    prefs=preferences.get_addon_prefs()
    assert prefs is not None and prefs.ai_disclaimer_accepted, 'Accept the normal Quill terms dialog first'
    return importlib.import_module(package+'.libs.theron')


def write(name,value):
    (STATE['root']/name).write_text(json.dumps(value,indent=2,default=str)+'\n',encoding='utf-8')


def release(stop=False):
    # Cleanup must still work if consent is revoked while a request is active.
    api=importlib.import_module('bl_ext.extensions_insydium_ltd.insydium_nexus.libs.theron')
    handle=STATE['handle']
    try:
        if stop:api.question_author_stop(handle)
    finally:
        try:api.question_author_release(handle)
        finally:STATE['handle']=None


def submit(prompt,graph,conversation):
    api=backend()
    request={'provider':STATE['provider'],'prompt':prompt,'max_iterations':1,
        'effort':'high','temperature':.1,'self_check':False,
        'conversation':conversation,'current_graph':graph}
    handle=api.question_author_start(request)
    assert handle,'Quill did not return a request handle'
    STATE.update(handle=handle,started=time.time(),prompt=prompt)
    # The complete provider object is never written. This route uses CLI login,
    # with no credential inspection, copying or saved preference mutation.
    try:
        write(f'turn-{STATE["turn"]}-request.json',{
            'prompt':prompt,'current_graph':graph,'conversation':conversation,
            'provider':'Codex CLI using existing login and model default',
            'max_iterations':1,'effort':'high','self_check':False,
            'applied_to_scene':False,'started':STATE['started']})
    except Exception:
        release(stop=True);raise
    return {'turn':STATE['turn'],'state':'running'}


def begin(root,glsl,codex_exe,prompt=None,challenge_prompt=None,generic_only=False):
    global STATE
    backend()  # Consent check precedes even creating the consultation directory.
    assert STATE is None or STATE.get('handle') is None
    root=Path(root).resolve();assert not root.exists(),'Use a fresh consultation directory'
    executable=Path(codex_exe).resolve();assert executable.is_file()
    if generic_only:
        assert glsl=='particle.velocity *= 1.0;\n' and prompt and challenge_prompt
    api=backend();root.mkdir(parents=True)
    STATE={'root':root,'turn':1,'handle':None,'results':[],
        'challenge_prompt':challenge_prompt,'generic_only':generic_only,
        'provider':{'id':'ESIR bounded fidelity consultation','name':'ESIR bounded fidelity consultation',
            'type':'cli','host':'','model':'','token':'','cli_command':str(executable),
            'cli_args':'exec -s read-only --color never --skip-git-repo-check -c model_reasoning_effort={effort} -m {model}',
            'working_dir':api.cli_working_dir()}}
    (root/'input.glsl').write_text(glsl,encoding='utf-8')
    (root/'adapter-source.py').write_bytes(Path(__file__).read_bytes())
    write('consultation.json',{'dialogue_turn_limit':2,'applied_to_scene':False,
        'generic_only':generic_only,
        'saved_preferences_changed':False,'input_sha256':hashlib.sha256(glsl.encode()).hexdigest(),
        'context_disclosure':'Native Quill context handling follows its user-accepted consent; this adapter does not promise zero scene metadata.'})
    graph={'iterations':1,'nodes':[{'type':'SCRIPT',
        'name':'Generic particle consultation' if generic_only else 'ESIR arc shared-root velocity','glsl':glsl}]}
    if challenge_prompt:(root/'challenge-prompt.txt').write_text(challenge_prompt,encoding='utf-8')
    return submit(prompt if prompt is not None else (HERE/'quill-proposal.txt').read_text(),graph,[])


def begin_generic(root,codex_exe,prompt,challenge_prompt):
    """Start from a literal no-op; caller supplies only non-sensitive questions.

    No project code, recipes, measurements, paths, attachments or screenshots
    belong in these prompts. Follow-ups contain the provider's own graph only.
    Native context handling still follows the user-accepted Quill consent.
    """
    return begin(root,'particle.velocity *= 1.0;\n',codex_exe,prompt,challenge_prompt,True)


def poll():
    assert STATE and STATE.get('handle') is not None,'No active consultation'
    if time.time()-STATE['started']>600:
        cancel();raise TimeoutError('Quill consultation exceeded ten minutes')
    try:
        packet=backend().question_author_poll(STATE['handle'])
        if packet is None:raise RuntimeError('Native Quill poll returned no state')
        status,stream,done,result=packet
    except Exception as error:
        try:write(f'turn-{STATE["turn"]}-error.json',{'error':str(error),'applied_to_scene':False})
        finally:cancel()
        raise
    if not done:return {'turn':STATE['turn'],'state':str(status),'done':False}
    try:
        if isinstance(result,str):result=json.loads(result)
        assert isinstance(result,dict),'Unexpected Quill result structure'
        retained={k:result[k] for k in ['graph','diagnostics','raw_reply','status','error','clean','attempts','aborted'] if k in result}
        retained.update(turn=STATE['turn'],elapsed_seconds=time.time()-STATE['started'],applied_to_scene=False)
        STATE['results'].append({'prompt':STATE['prompt'],'response':retained})
        write(f'turn-{STATE["turn"]}-response.json',retained)
        return {'turn':STATE['turn'],'done':True,'response':retained}
    except Exception as error:
        write(f'turn-{STATE["turn"]}-error.json',{'error':str(error),'applied_to_scene':False})
        raise
    finally:
        release()


def challenge():
    assert STATE and STATE['turn']==1 and STATE['handle'] is None
    previous=STATE['results'][-1];graph=previous['response'].get('graph')
    assert not previous['response'].get('aborted') and not previous['response'].get('error'), 'First response was aborted or errored; inspect retained diagnostics'
    assert isinstance(graph,dict) and isinstance(graph.get('nodes'),list) and graph['nodes'], 'First response did not contain a usable graph; inspect retained diagnostics'
    STATE['turn']=2
    return submit(STATE.get('challenge_prompt') or (HERE/'quill-challenge.txt').read_text(),graph,
        [{'prompt':previous['prompt'],'graph':graph}])


def cancel():
    assert STATE and STATE.get('handle') is not None
    release(stop=True)
    write(f'turn-{STATE["turn"]}-cancelled.json',{'cancelled':True,'applied_to_scene':False})
