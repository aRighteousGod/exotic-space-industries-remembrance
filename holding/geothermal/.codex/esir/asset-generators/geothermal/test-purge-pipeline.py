"""Focused host regressions for ultra command propagation and native atlas custody."""
import hashlib
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest
import uuid
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
sys.path.insert(0,str(HERE))
from png_frames import read_frame,write_frame
from purge_render_journal import FrameJournal
spec=importlib.util.spec_from_file_location('purge_packer',HERE/'pack-render.py')
packer=importlib.util.module_from_spec(spec)
spec.loader.exec_module(packer)
spec=importlib.util.spec_from_file_location('purge_integrator',HERE/'integrate-purge.py')
integrator=importlib.util.module_from_spec(spec)
spec.loader.exec_module(integrator)


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.root=ROOT/'output/meshy/geothermal/purge-pipeline-tests'/uuid.uuid4().hex
        self.root.mkdir(parents=True)

    def command(self,*args):
        run=subprocess.run([sys.executable,'-B',*map(str,args)],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        return json.loads(run.stdout)

    def test_frame_recovery_requires_complete_unchanged_passes(self):
        folders=('Object','Shadow')
        for folder in folders:(self.root/folder).mkdir()
        contract={'source':'fixture','quality':'ultra','frames':2}
        journal=FrameJournal(self.root,contract,folders,range(1,3))
        (self.root/'Object/0001.png').write_bytes(b'complete fixture body')
        with self.assertRaises(FileNotFoundError):journal.complete(1,lambda p:{'fixture':True})
        self.assertEqual(journal.pending(),[1,2])
        (self.root/'Shadow/0001.png').write_bytes(b'complete fixture shadow')
        journal.complete(1,lambda p:{'fixture':True})
        # An uncommitted partial second frame is never considered completed.
        (self.root/'Object/0002.png').write_bytes(b'partial')
        self.assertEqual(FrameJournal(self.root,contract,folders,range(1,3)).pending(),[2])
        with self.assertRaises(ValueError):FrameJournal(self.root,{'source':'changed'},folders,range(1,3))
        (self.root/'Shadow/0001.png').write_bytes(b'changed')
        with self.assertRaises(ValueError):FrameJournal(self.root,contract,folders,range(1,3))

    def test_frames_without_custody_are_not_adopted(self):
        (self.root/'Object').mkdir()
        (self.root/'Object/0001.png').write_bytes(b'historical unbound frame')
        with self.assertRaises(ValueError):FrameJournal(self.root,{},('Object',),[1])

    def test_resume_refuses_changed_mapping_or_missing_recorded_frame(self):
        (self.root/'Object').mkdir()
        journal=FrameJournal(self.root,{},('Object',),[1])
        file=self.root/'Object/0001.png';file.write_bytes(b'fixture')
        journal.complete(1,lambda p:{'fixture':True})
        with self.assertRaises(ValueError):FrameJournal(self.root,{},('Object',),[1,2])
        file.unlink()
        with self.assertRaises(ValueError):FrameJournal(self.root,{},('Object',),[1])

    def test_object_render_requires_bound_region_and_clear_alpha_edges(self):
        """Synthetic completion fixtures exercise the gate without running Blender."""
        def save(path,value):
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps(value))
        source=self.root/'source.blend';source.write_bytes(b'synthetic geometry')
        preparation=source.with_suffix('.json');save(preparation,{})
        render=self.root/'render';render.mkdir()
        save(render/'source-verification.json',{'passed':True,
            'input_sha256':integrator.digest(source),'manifest_sha256':integrator.digest(preparation)})
        save(render/'command.json',['blender','--python',str(HERE/'render-purge-nexus-preset.py'),'--passes','object'])
        self.command(HERE/'bind-purge-nexus-render.py','admit','--render',render,'--preparation',preparation)
        save(render/'render-result.json',{'exit_code':0})
        save(render/'Render/purge-framing.json',{'passed':True,'framing_checked_poses':1})
        region={'pixel_bounds_bottom_left':[0,0,24,24],'internal_size':[24,24],
                'crop_to_border':False,'common_all_pose_bounds':True}
        manifest={'source':str(source),'frames':1,'passes':['object'],'scene':{'purge_object_render':region}}
        save(render/'Render/factorio-preset-render-manifest.json',manifest)
        values=np.zeros((12,12,4),dtype='>u2');values[4:8,4:8]=[259,513,1025,1]
        raw=render/'Render/Object/0001.png';raw.parent.mkdir()
        write_frame(raw,values.view(np.uint8).reshape(12,12,8),16,[(b'sRGB',b'\0')])
        command=[sys.executable,'-B',str(HERE/'bind-purge-nexus-render.py'),'complete','--render',str(render)]
        failure=subprocess.run(command,capture_output=True,text=True)
        self.assertNotEqual(failure.returncode,0)
        self.assertIn('requires its render-region receipt',failure.stderr)
        changed=copy.deepcopy(region);changed['internal_size']=[0,24]
        save(render/'Render/purge-object-render.json',changed)
        failure=subprocess.run(command,capture_output=True,text=True)
        self.assertIn('differs from the completed manifest',failure.stderr)
        manifest['scene']['purge_object_render']=changed
        save(render/'Render/factorio-preset-render-manifest.json',manifest)
        failure=subprocess.run(command,capture_output=True,text=True)
        self.assertIn('ordered finite pixel coordinates',failure.stderr)
        changed=copy.deepcopy(region);changed['pixel_bounds_bottom_left'][0]=8
        manifest['scene']['purge_object_render']=changed
        save(render/'Render/factorio-preset-render-manifest.json',manifest)
        save(render/'Render/purge-object-render.json',changed)
        failure=subprocess.run(command,capture_output=True,text=True)
        self.assertIn('approaches the render-region boundary',failure.stderr)
        manifest['scene']['purge_object_render']=region
        save(render/'Render/factorio-preset-render-manifest.json',manifest)
        save(render/'Render/purge-object-render.json',region)
        self.command(HERE/'bind-purge-nexus-render.py','complete','--render',render)
        completed=json.loads((render/'render-completion.json').read_text())
        self.assertEqual(completed['object_render']['edge_checks'][0]['minimum_region_clearance_pixels'],4)

    def test_low_byte_alpha_survives_real_crop_and_pack(self):
        source=self.root/'source with spaces'
        (source/'Object').mkdir(parents=True)
        values=np.zeros((12,14,4),dtype='>u2')
        values[4:8,5:9]=[259,513,1025,1]
        data=values.view(np.uint8).reshape(12,14,8)
        self.assertEqual(packer.visible_bounds(data,16,'Object'),(5,4,9,8))
        for frame in (1,2):
            write_frame(source/'Object'/f'{frame:04d}.png',data,16,[(b'sRGB',b'\0')])
        manifest={'frames':2,'directions':1,'animation_frames':2,'passes':['object'],'ortho_scale':4,
                  'preflight':{'passed':True,'framing':{'framing_risk':False}}}
        (source/'factorio-preset-render-manifest.json').write_text(json.dumps(manifest))
        dest=self.root/'packed'
        self.command(HERE/'pack-render.py','--source',source,'--output',dest,'--columns','2','--alpha')
        crop=json.loads((dest/'crop-manifest.json').read_text())
        sheet,depth,metadata=read_frame(crop['passes']['Object']['path'])
        self.assertEqual(depth,16)
        self.assertEqual(metadata,[(b'sRGB',b'\0')])
        left,top,right,bottom=crop['crop']
        np.testing.assert_array_equal(sheet[:,:right-left],data[top:bottom,left:right])
        self.assertEqual(crop['passes']['Object']['raw_channel_comparisons'],2)

    def test_turret_ultra_plan_has_no_hidden_sample_override(self):
        prepared=self.root/'prepared'
        prepared.mkdir()
        source=prepared/'prepared.blend'
        source.write_bytes(b'plan-only fixture')
        (prepared/'prepared.json').write_text(json.dumps({'prepared_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                                                       'direction_count':64}))
        planned=self.command(HERE/'render-purge-cycles.py','--blender','blender.exe','--prepared',prepared,
            '--output',ROOT/'.factorio-qc/managed/plan-only-purge-ultra','--quality','ultra','--gpu-memory-policy','all-available','--plan')
        for row in planned['jobs']:
            command=row['command']
            self.assertEqual(command[command.index('--quality')+1],'ultra')
            self.assertNotIn('--samples',command)
            self.assertEqual(command[command.index('--cpu-threads')+1],'6')

    def test_nexus_adapter_accepts_ultra_and_transparency_override(self):
        source=self.root/'poses.blend'
        source.write_bytes(b'plan-only fixture')
        source.with_suffix('.json').write_text(json.dumps({'independent':True,'poses':[{}],
            'resources':{'cpu_threads':6},'fps':60,'fps_base':1,'unit_scale':1,'source_frames':[1]}))
        planned=self.command(ROOT/'.codex/skills/esir-asset-pipeline/scripts/nexus/run_nexus.py',
            '--input',source,'--output',self.root/'render','--asset-name','purge-test',
            '--quality','ultra','--transparent-bounces','64','--gpu-memory-policy','all-available','--plan')
        command=planned['commands'][1]
        self.assertEqual(command[command.index('--quality')+1],'ultra')
        self.assertEqual(command[command.index('--transparent-bounces')+1],'64')
        self.assertIn('--fail-framing-risk',command)

    def test_ground_anchor_preserves_crop_and_converts_pixels_once(self):
        """Synthetic custody fixture; no claim about actual foam appearance."""
        def retained(name,value):
            path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(value if isinstance(value,str) else json.dumps(value))
            return {'path':str(path.relative_to(ROOT)),'sha256':integrator.digest(path)}
        def path(entry): return ROOT/entry['path']
        blend=retained('source.blend','synthetic mesh fixture')
        preset=retained('preset.blend','synthetic preset fixture')
        generator=retained('measure.py','synthetic measurement fixture')
        matrix=[[1,0,0,0],[0,1,0,-1.7],[0,0,1,0],[0,0,0,1]]
        preparation=retained('source.json',{'blend_sha256':blend['sha256'],
            'presentation_preparation':{'collapse_source_frame':21,'owning_scene':'synthetic scene',
                'held_components':{'primary':{'first_vertex':4}}},
            'poses':[{'source_frame':21,'objects':[{'name':'primary','matrix_world':matrix,
                'source':'nxMesher_mesh','type':'MESH'}]}]})
        render=retained('render.json',{'preset_blend':str(path(preset))})
        completion=retained('completion.json',{'render_manifest_sha256':render['sha256']})
        atlas=retained('splash/body.png','synthetic pixel fixture')
        crop=retained('splash/crop-manifest.json',{'source_manifest_sha256':render['sha256'],
            'source_dimensions':[1152,1152],'scale':.5,'shift':[-.0078125,-1.7421875],
            'passes':{'Object':atlas}})
        retained('splash/nexus-source.json',{'crop_manifest_sha256':crop['sha256'],
            'preparation_sha256':preparation['sha256'],'render_completion_sha256':completion['sha256']})
        row={'variant':'splash','preparation':preparation,'blend':blend,'render_manifest':render,
            'render_completion':completion,'crop_manifest':crop,'atlas':atlas,'preset':preset,
            'canvas_dimensions':[1152,1152],'anchor_pixels':[560,448],
            'crop_shift':[-.0078125,-1.7421875],'correction_tiles':[.25,2],
            'final_shift':[.2421875,.2578125],'pose':1,'source_frame':21,
            'geometry':{'ground_anchor_world':[-.25,2.828,0],'component':'primary','first_vertex':4,
                'evaluated_matrix':matrix,'evaluated_pose':1,'evaluated_scene':'synthetic scene'}}
        record={'schema':1,'kind':'purge-landing-anchor','neXus_loaded':False,'generator':generator,
            'coordinates':'raw canvas pixels, origin top left, Y downward',
            'method':'synthetic coordinate conversion fixture','variants':[row]}
        receipt=self.root/'anchors.json'
        def check(value):
            receipt.write_text(json.dumps(value))
            return integrator.landing_anchor_shifts(receipt,self.root)
        self.assertEqual(check(record),{'splash':[.2421875,.2578125]})
        bad=[]
        for key,value in [('anchor_pixels',[True,448]),('anchor_pixels',[560,float('nan')]),
                          ('anchor_pixels',[560,-1]),('correction_tiles',[.125,1]),
                          ('crop_shift',[0,0]),('source_frame',22),('pose',0),('pose',True),('pose',1.5)]:
            changed=copy.deepcopy(record);changed['variants'][0][key]=value;bad.append(changed)
        duplicate=copy.deepcopy(record);duplicate['variants']*=2;bad.append(duplicate)
        unevaluated=copy.deepcopy(record)
        unevaluated['variants'][0]['geometry']['evaluated_matrix'][1][3]=0;bad.append(unevaluated)
        for key,value in [('ground_anchor_world',[0,0,float('nan')]),('ground_anchor_world',[0,0,1]),
                          ('ground_anchor_world',[0,0]),('first_vertex',8),('evaluated_scene','unrelated')]:
            changed=copy.deepcopy(record);changed['variants'][0]['geometry'][key]=value;bad.append(changed)
        for changed in bad:
            with self.assertRaises(ValueError): check(changed)
        self.assertEqual(json.loads(path(crop).read_text())['shift'],[-.0078125,-1.7421875])
        self.assertEqual(integrator.digest(path(atlas)),atlas['sha256'])

    def footprint_fixture(self,reuse=False):
        """Synthetic validator input, never native or appearance evidence."""
        def retained(name,value):
            path=self.root/name
            path.write_text(value if isinstance(value,str) else json.dumps(value))
            return {'path':str(path.relative_to(ROOT)),'sha256':integrator.digest(path)}
        owner=integrator.radius_contract();radius=owner['purge_radius']
        atlas=retained('synthetic-atlas.txt','synthetic pixels')
        body='entities/geothermal/purge-turret/foam-splash.png'
        record={'impact_footprint':{'owner':owner},'purge':{'impact_radius':radius,'foam':{'splash':{'body':body,'scale':.5,'shift':[0,0]}}},
            'files':[{'target':body,'sha256':atlas['sha256']}]}
        if reuse:
            record['implementation']=[{'path':name,'sha256':'a'*64} for name in (
                'scripts/qc/geothermal-presentation/visual-purge-performance.lua',
                '.codex/esir/asset-generators/geothermal/integrate-purge.py',
                'scripts/qc/geothermal-presentation/visual-purge.lua')]
        catalogue=self.root/'synthetic-catalogue.json';catalogue.write_text(json.dumps(record))
        identity={'run_id':'synthetic-test-only','input_sha256':'a'*64,'engine_version':'2.1.24'}
        log=retained('synthetic-native.log',f'ESIR_PURGE_RADII {radius} {radius} {radius}\n')
        rows=[];images=[];captures={}
        for phase,age in (('peak',14),('collapse',32)):
            captures[phase]={}
            for role in ('clean','diagnostic'):
                entry=retained(f'synthetic-{phase}-{role}.png',f'synthetic {phase} {role}, not an image')
                captures[phase][role]=entry
                images.append({'path':str(ROOT/entry['path']),'sha256':entry['sha256']})
                rows.append({'path':'geothermal-visual/'+Path(entry['path']).name,'kind':'isolated-footprint',
                    'variant':{'index':1,'body':body,'body_sha256':atlas['sha256'],'scale':.5,'shift':[0,0]},
                    'phase':phase,'debug_radius':role=='diagnostic','guide_radius':radius if role=='diagnostic' else None,
                    'impact_age':age+(role=='diagnostic'),'tick':100+age+(role=='diagnostic'),
                    'first_impact_tick':100,'target_position':{'x':0,'y':0},
                    'effect_position':{'x':0,'y':0},'config_radius':radius})
        report=retained('synthetic-report.json',{'passed':True,'run_id':identity['run_id'],
            'input_hash':identity['input_sha256'],'engine_version':'2.1.24',
            'catalogue_sha256':integrator.digest(catalogue),'native_radius':{k:radius for k in ('config','initial','recurring')},
            'native_radius_log':log,'retained_captures':images})
        marker=retained('synthetic-marker.json',{'passed':True,'run_id':identity['run_id'],
            'input_hash':identity['input_sha256'],'engine':'synthetic/factorio.exe','engine_version':'2.1.24',
            'frames':rows})
        variant={'body':body,'body_sha256':atlas['sha256'],'verdict':'pass',
            'measurement_method':'synthetic validator fixture','excluded_mist':True,
            'measured_radius_interval_tiles':[radius-.01,radius+.01],
            **captures}
        receipt={'schema':1,'verdict':'pass','reviewers':['synthetic-main','synthetic-helper'],**identity,
            'owner':owner,'catalogue_sha256':integrator.digest(catalogue),
            'native_radius':{k:radius for k in ('config','initial','recurring','guide')},
            'native_report':report,'native_marker':marker,'variants':[variant]}
        if reuse:
            native=retained('synthetic-original-catalogue.json',record)
            record['implementation'][0]['sha256']='b'*64
            catalogue.write_text(json.dumps(record))
            receipt['catalogue_sha256']=integrator.digest(catalogue)
            receipt['native_catalogue']=native
            receipt['tooling_reuse']={'verdict':'pass','reviewers':['synthetic-main','synthetic-helper'],
                'catalogue_sha256':receipt['catalogue_sha256'],'native_catalogue_sha256':native['sha256'],
                'changed_implementation':['scripts/qc/geothermal-presentation/visual-purge-performance.lua']}
        return record,catalogue,receipt

    def test_footprint_requires_bound_native_observation_and_complete_variants(self):
        mutations=[lambda r:r.update(catalogue_sha256='b'*64),
            lambda r:r['owner'].update(sha256='b'*64),
            lambda r:r.update(engine_version='2.1.23'),
            lambda r:r.update(input_sha256='b'*64),
            lambda r:r['native_radius'].update(guide=True),
            lambda r:r['native_radius'].update(recurring=float('nan')),
            lambda r:r.update(variants=[]),
            lambda r:r['variants'].append(copy.deepcopy(r['variants'][0])),
            lambda r:r['variants'][0].update(body_sha256='b'*64),
            lambda r:r['variants'][0].update(measured_radius_interval_tiles=[.1,.2]),
            lambda r:r['variants'][0].update(measured_radius_interval_tiles=[True,9]),
            lambda r:r['variants'][0]['collapse'].update(clean=r['variants'][0]['peak']['clean']),
            lambda r:r['variants'][0].pop('collapse')]
        for reuse in (False,True):
            record,catalogue,receipt=self.footprint_fixture(reuse)
            integrator.validate_impact_footprint(record,catalogue,receipt)
            for index,mutate in enumerate(mutations):
                candidate=copy.deepcopy(receipt);mutate(candidate)
                with self.subTest(reuse=reuse,case=index),self.assertRaises((ValueError,KeyError)):
                    integrator.validate_impact_footprint(record,catalogue,candidate)
            if reuse:
                changed=json.loads((ROOT/receipt['native_report']['path']).read_text())
                changed['catalogue_sha256']=receipt['catalogue_sha256']
                (ROOT/receipt['native_report']['path']).write_text(json.dumps(changed))
                altered=copy.deepcopy(receipt)
                altered['native_report']['sha256']=integrator.digest(ROOT/altered['native_report']['path'])
                with self.assertRaisesRegex(ValueError,'exact-catalogue'):
                    integrator.validate_impact_footprint(record,catalogue,altered)
            (ROOT/receipt['native_report']['path']).write_text('{}')
            with self.assertRaisesRegex(ValueError,'changed'):
                integrator.validate_impact_footprint(record,catalogue,receipt)


if __name__=='__main__':
    unittest.main()
