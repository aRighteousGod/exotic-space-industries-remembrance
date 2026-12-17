"""Resume witnessed mechanical frames with the exact interrupted renderer.

Only dispatch and per-frame journaling are replaced. The frozen renderer still
owns scene setup, all128 framing/border poses, lighting, materials and output.
"""
import argparse
import ast
import json
from pathlib import Path
import struct
import sys
import bpy

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(HERE))
from machinery_recovery import FOLDERS,digest,frozen_program,validate_receipt
from purge_render_journal import FrameJournal
sys.path.insert(0,str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
from png_frames import read_frame

parser=argparse.ArgumentParser(add_help=False)
parser.add_argument('--recovery-receipt',type=Path,required=True)
start=sys.argv.index('--')+1
recovery,arguments=parser.parse_known_args(sys.argv[start:])
receipt,base=validate_receipt(recovery.recovery_receipt)
cpu_threads=receipt.get('resume_cpu_threads',6)
assert cpu_threads in (6,14), 'Unreviewed recovery CPU allowance'
def argument(name):return arguments[arguments.index(name)+1]
assert Path(argument('--input')).resolve()==Path(receipt['prepared']).resolve()
for name,expected in {'--asset-name':'thermal-lance-rig','--asset-role':'motion','--frames':'128',
    '--directions':'4','--animation-frames':'32','--initial-angle':'0',
    '--passes':'object,shadow,light-alpha','--quality':'ultra','--cycles-compute-device':'cuda',
    '--cpu-threads':str(cpu_threads),'--tile-size':'64','--preset-world-strength-scale':'3',
    '--preset-sun-energy-scale':'1.15'}.items():
    assert argument(name)==expected, 'Recovery argument changed: '+name
if cpu_threads==14:
    assert argument('--cpu-reserve-percent')=='12.5', 'Reserve one of eight physical cores'
assert '--no-normalize' in arguments and '--no-auto-ortho-scale' in arguments
assert '--frame-journal' not in arguments, 'Recovery owns the adoption-aware frame journal'
assert float(argument('--ortho-scale'))==base['ortho_scale']
assert Path(argument('--preset-blend')).resolve()==Path(base['preset_blend']).resolve()
assert argument('--footprint-tiles')=='x'.join(str(v) for v in base['preflight']['framing']['footprint']['tiles'])
assert bpy.app.version_string=='5.3.0', 'Recovery requires the original Blender version'
base_log=Path(receipt['completed_base_manifest']).with_name('blender.log')
assert 'Blender '+bpy.app.version_string+' (hash '+bpy.app.build_hash.decode('ascii')+' ' in base_log.read_text(), 'Blender build differs from completed base'
sys.argv=sys.argv[:start]+arguments
frozen=Path(receipt['frozen_renderer'])
namespace={'__name__':'geothermal_frozen_recovery','__file__':str(frozen)}
exec(frozen_program(frozen),namespace)
original_write=namespace['original_write_manifest']
recorded_frames=[]
mechanical_drivers=[]
recovery_contract={'receipt':str(recovery.recovery_receipt.resolve()),
    'receipt_sha256':digest(recovery.recovery_receipt),'original_run':receipt['run_id'],
    'frozen_renderer_sha256':digest(frozen),
    'wrapper_sha256':digest(__file__),'helper_sha256':digest(HERE/'machinery_recovery.py'),
    'journal_sha256':digest(HERE/'purge_render_journal.py'),'argv':arguments,
    'original_base_log_sha256':digest(base_log),
    'blender':bpy.app.version_string,'build':bpy.app.build_hash.decode('ascii')}

def inspect(path):
    data,depth,_=read_frame(path)
    expected=base['scene']['render_quality']['output_dimensions']
    assert [data.shape[1],data.shape[0]]==expected and depth==16, 'Recovered frame dimensions/depth differ'
    assert Path(path).read_bytes()[25]==6
    return {'width':data.shape[1],'height':data.shape[0],'depth':depth}

def render_pending(output_dir):
    output_dir=Path(output_dir);output_dir.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene
    resolved=namespace['active_scene_record']
    assert resolved['render_quality']==base['scene']['render_quality'], 'Resolved render quality changed'
    resources=resolved['render_resources']
    assert resources['cycles_device']['selected']=='CUDA' and resources['cycles_device']['scene_device']=='GPU'
    assert not resources['cycles_device']['include_cpu'] and resources['cpu']['threads']==cpu_threads
    # Blender stores this RNA property as float32; the manifest retains the
    # original double-precision CLI argument. Require its exact stored value.
    expected_ortho=struct.unpack('f',struct.pack('f',base['ortho_scale']))[0]
    assert scene.camera.data.ortho_scale==expected_ortho, 'Stored camera scale differs'
    recovery_contract['camera_ortho_stored']=scene.camera.data.ortho_scale
    # A mid-cycle restart is valid only for these frame-evaluated mechanical
    # poses. Simulation caches and stateful drivers need a different recovery.
    for obj in scene.objects:
        if not obj.name.startswith('geo_'):continue
        assert not obj.rigid_body and not obj.particle_systems, 'Stateful object cannot resume by frame'
        assert not any(mod.type in {'CLOTH','FLUID','SOFT_BODY','DYNAMIC_PAINT','PARTICLE_SYSTEM'} for mod in obj.modifiers)
        for curve in obj.animation_data.drivers if obj.animation_data else []:
            driver=curve.driver
            assert driver.type=='SCRIPTED' and not driver.variables, 'Review non-frame mechanical driver'
            names={node.id for node in ast.walk(ast.parse(driver.expression,mode='eval')) if isinstance(node,ast.Name)}
            assert names<={'frame','sin','cos','pi','tau','floor','abs','min','max','int'}, 'Driver is not a pure frame expression'
            mechanical_drivers.append({'object':obj.name,'property':curve.data_path,'index':curve.array_index,'expression':driver.expression})
    journal=FrameJournal(output_dir,recovery_contract,FOLDERS,range(1,129))
    witness={'receipt_sha256':recovery_contract['receipt_sha256'],'original_run':receipt['run_id'],
        'log_sha256':receipt['role_log_sha256'],'kind':'all-pass saves and final compositor save, complete PNG integrity'}
    for frame in receipt['complete_motion_frames']:
        if frame in journal.pending():
            journal.adopt(frame,{folder:receipt['frames'][folder][str(frame)] for folder in FOLDERS},witness,inspect)
    (output_dir/'recovery-contract.json').write_text(json.dumps(recovery_contract,indent=2)+'\n')
    first,last=scene.frame_start,scene.frame_end
    original_frame=scene.frame_current
    try:
        for frame in journal.pending():
            assert frame in receipt['missing_motion_frames'], 'Would rerender an adopted complete frame'
            scene.frame_start=scene.frame_end=frame
            scene.frame_set(frame)
            if 'FINISHED' not in bpy.ops.render.render(animation=True):
                raise RuntimeError('Frame cancelled; remains pending')
            journal.complete(frame,inspect);recorded_frames.append(frame)
            print(json.dumps({'recovered_frame':frame,'remaining':len(journal.pending())}),flush=True)
    finally:
        scene.frame_start,scene.frame_end=first,last
        scene.frame_set(original_frame)

def write_recovery_manifest(path,payload):
    payload['geothermal_recovery']={**recovery_contract,
        'adopted_complete_frames':receipt['complete_motion_frames'],
        'newly_rendered_frames_this_invocation':recorded_frames,
        'mechanical_drivers':mechanical_drivers,
        'scope':'Combined source-identical motion; original interrupted run remains failed. Render seconds cover this invocation only.'}
    original_write(path,payload)

namespace['original_render_animation']=render_pending
namespace['original_write_manifest']=write_recovery_manifest
namespace['preset'].main()
