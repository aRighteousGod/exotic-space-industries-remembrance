"""Capture geothermal presentation through the shared hidden native client."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"scripts/qc/native-tests"))
import runner


def write_json(path,value):
    Path(path).write_text(json.dumps(value,indent=2),encoding="utf-8")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",type=Path,required=True)
    parser.add_argument("--asset",choices=("survey-station","boring-rig","alpha-overview","scenes","animation-probe","encasement","blight","bloom","purge","quench-assembly","machinery-motion","barrier-matrix"),default="survey-station")
    parser.add_argument("--plan",action="store_true")
    parser.add_argument("--scratch-estimate-mib",type=int,default=8192,
        help="Per-run graphical scratch allowance; full ESIR sprite loading exceeded headless estimates. Does not change shared defaults.")
    parser.add_argument("--draft-bundle",type=Path,
        help="Review an unpromoted crop bundle, purge catalogue or five-organ Bloom catalogue")
    parser.add_argument("--bloom-pulse-only",action="store_true",
        help="Review only the five organs at day/night; reuse accepted units and terrain stills")
    parser.add_argument("--shipping-bundle",type=Path,
        help="Verify this accepted purge catalogue against real shipping files, without applying draft graphics")
    parser.add_argument("--factoriopedia-gui",action="store_true",help="Open the actual purge encyclopedia window and witness its simulation controller")
    parser.add_argument("--factoriopedia-family",action="store_true",help="Actual GUI and simulation witnesses for the other 30 canonical pages; reuse purge review")
    parser.add_argument("--factoriopedia-page",action="append",default=[],help="Explicit canonical page for a bounded family recapture; repeat for multiple pages")
    parser.add_argument("--upper-bundle",type=Path,
        help="Optional upper layer: 3-tile crop bundle or bands.json catalogue of size-specific bundles")
    parser.add_argument("--upper-motion-check",action="store_true",help="Capture every native pulse frame and loop closure")
    parser.add_argument("--encasement-clarity",action="store_true",help="Warm a fixed native camera before final-stage and pulse clarity captures")
    parser.add_argument("--foam-matrix",action="store_true",help="Capture sixteen purge headings at near/far range, with true-radius witnesses")
    parser.add_argument("--foam-footprints",action="store_true",help="Capture each exact landing variant alone at peak/collapse, with clean and radius-guide pairs")
    parser.add_argument("--foam-footprints-only",action="store_true",help="Small isolated landing comparison; omit turret/firing matrices")
    parser.add_argument("--foam-transition-variant",type=int,help="Add six consecutive native ages19–24 for one isolated landing variant")
    parser.add_argument("--foam-playback",action="store_true",help="Capture 264 gameplay-scale frames of start, sustained fire, starvation, restart and final clearing, plus eight matched night views")
    parser.add_argument("--connector-matrix",action="store_true",
        help="Also capture disconnected caps and attached underground pipes")
    parser.add_argument("--muzzle-probe",action="store_true",help="Isolate particle orientation and source-height projection in six private variants")
    parser.add_argument("--muzzle-origin-probe",action="store_true",help="Compare scalar versus explicit projected launch positions; private synthetic artwork only")
    parser.add_argument("--foam-composition-probe",action="store_true",help="Compare six spine/packet opacity balances at gameplay scale; private presentation only")
    parser.add_argument("--foam-structure-probe",action="store_true",help="Isolate spine/packet and compare native width versus sprite scale; private presentation only")
    parser.add_argument("--foam-detail-probe",action="store_true",help="Small spine-plus-detail versus spine-only comparison at near/far and cardinal/oblique headings")
    parser.add_argument("--foam-density-probe",action="store_true",help="Matched-age 33-frame spine-only alpha A/B; four grass/snow near/far contexts")
    parser.add_argument("--foam-packet-probe",action="store_true",help="Matched-age full/quarter/disabled travelling detail at the current spine opacity")
    parser.add_argument("--foam-landing-probe",action="store_true",help="Isolate initial/recurring landing accumulation and compare two reduced opacity pairs")
    parser.add_argument("--foam-onset-probe",action="store_true",help="Authored spine versus same-size UV strip at the first links and sustained fire")
    parser.add_argument("--foam-nozzle-probe",action="store_true",help="Current spray versus narrower particle starts and scaled spine artwork at the aperture")
    parser.add_argument("--foam-endpoint-probe",action="store_true",help="Private target crops comparing native end alpha and fade thresholds; gameplay endpoints stay fixed")
    parser.add_argument("--foam-endpoint-methods",action="store_true",help="Compare short native fade duration and explicit cosmetic endpoints 0.75/1.5 tiles toward turret")
    parser.add_argument("--foam-contact-probe",action="store_true",help="Private SE/NW contact registration: spine/packet isolation and visual endpoint compensation")
    parser.add_argument("--foam-contact-reanchor",action="store_true",help="With contact probe: compare zero longitudinal shift and one-tick terminal fades")
    parser.add_argument("--foam-orientation-probe",action="store_true",help="Eight repeated incoming bearings: fixed versus two native explosion rotation modes")
    parser.add_argument("--foam-orientation-trace",action="store_true",help="With orientation probe: overlay a bound diagnostic axis and trace post-creation/arrival context")
    parser.add_argument("--foam-directions-playback",action="store_true",help="Full unmarked eight-bearing start/sustain/stop/restart review on a neutral native floor")
    parser.add_argument("--foam-rescue",action="store_true",help="Native cannon destroys a registered cocoon around an ordinary assembler")
    parser.add_argument("--foam-moving",action="store_true",help="Native moving target and continuous head turns through the atlas wrap")
    parser.add_argument("--foam-parity",action="store_true",help="Two finite supplies with exact native launch/debit/damage/treatment traces; no captures")
    parser.add_argument("--foam-ground-layer",action="store_true",help="Private layer-only comparison of shallow landing below machine bodies")
    parser.add_argument("--foam-work-light",action="store_true",help="Private native cannon work-light comparison during day/night playback")
    parser.add_argument("--foam-night-light-probe",action="store_true",help="Twenty-four matched sprite-light/native-light/unlit captures after actual-night warmup")
    parser.add_argument("--foam-night-cycle",action="store_true",help="Actual-night production light across eight chassis, turning and fully stopped states")
    parser.add_argument("--foam-night-turn-only",action="store_true",help="Capture only the eight changed-head night views; reuse accepted active/stopped views")
    parser.add_argument("--foam-endpoint-feather",type=float,default=0,
        help="Private alpha-only horizontal endpoint fraction for the moving-stream comparison")
    parser.add_argument("--cold-states",action="store_true",help="Actual Aquilo cold and thawed conditions for eight chassis facings")
    parser.add_argument("--foam-performance",type=int,choices=(1,8,32),help="Fixed-camera warmed graphics benchmark; no screenshot work during measurements")
    parser.add_argument("--foam-performance-night",action="store_true",help="Run the same graphics benchmark at actual midnight to include nozzle-light cost")
    parser.add_argument("--fit-probe",action="store_true",help="Compare uniform turret sizes with stock covers; private preview only")
    parser.add_argument("--fit-scales",type=float,nargs='+',default=[1,1.15,1.30,1.45],help="Private fit multipliers; use 1 for final-size capture")
    args=parser.parse_args()
    assert args.scratch_estimate_mib>0, 'Graphical scratch estimate must be positive'
    assert not args.encasement_clarity or args.asset=='encasement' and args.upper_bundle
    assert not args.upper_bundle or args.asset=='encasement', 'Upper tissue belongs to encasement'
    assert not args.upper_motion_check or args.asset=='encasement' and args.upper_bundle
    assert args.asset!='blight' or args.draft_bundle, 'Blight adjacency needs an explicit retained draft'
    if args.asset=='quench-assembly':
        assert args.draft_bundle and not args.connector_matrix, 'Quench requires its compact base draft; the matrix is automatic'
        allowed={'engine','asset','plan','scratch_estimate_mib','draft_bundle'}
        assert all(value==parser.get_default(key) for key,value in vars(args).items() if key not in allowed)
    assert not (args.draft_bundle and args.shipping_bundle), 'Choose draft or shipping verification'
    if args.shipping_bundle:
        assert args.asset in ('purge','scenes')
        allowed={'foam_matrix','foam_playback','connector_matrix'}
        assert not any(value for key,value in vars(args).items()
            if key not in allowed and (key.startswith('foam_') or key.endswith('_probe')
                                       or key in ('cold_states','upper_bundle','upper_motion_check'))), \
            'Shipping captures allow composition/playback/connectors or authored scenes; private probes remain separate'
    purge_bundle=args.draft_bundle or args.shipping_bundle
    if args.factoriopedia_gui:
        assert args.asset=='scenes' and purge_bundle, 'Actual purge preview requires an explicit catalogue'
    assert not args.factoriopedia_page or args.factoriopedia_family, 'Page selection requires family review'
    family_pages=None
    if args.factoriopedia_family:
        from factoriopedia_family import select_pages
        family_pages=select_pages(args.factoriopedia_page or None)
        assert args.asset=='scenes' and not purge_bundle
        allowed={'engine','asset','plan','scratch_estimate_mib','factoriopedia_family','factoriopedia_page'}
        assert all(value==parser.get_default(key) for key,value in vars(args).items() if key not in allowed), \
            'Actual family review is isolated from draft art and private probes'
    assert not args.foam_orientation_trace or args.foam_orientation_probe
    if args.foam_directions_playback:
        assert args.asset=='purge' and args.draft_bundle
        assert not any(value for key,value in vars(args).items()
            if (key.startswith('foam_') or key.endswith('_probe') or key in ('cold_states','connector_matrix'))
            and key!='foam_directions_playback'), 'Directional playback is an isolated native review'
    if args.foam_orientation_probe:
        assert args.asset=='purge' and args.draft_bundle
        assert not any(value for key,value in vars(args).items()
            if (key.startswith('foam_') or key.endswith('_probe') or key in ('cold_states','connector_matrix'))
            and key not in ('foam_orientation_probe','foam_orientation_trace')), 'Orientation probe is an isolated native comparison'
    assert not args.foam_performance_night or args.foam_performance
    assert math.isfinite(args.foam_endpoint_feather) and 0<=args.foam_endpoint_feather<=.5
    assert not args.foam_endpoint_feather or args.foam_moving, 'Endpoint diagnostic requires moving/start/clearing captures'
    assert not args.foam_night_turn_only or args.foam_night_cycle
    if args.foam_night_cycle:
        assert args.asset=='purge' and args.draft_bundle
        assert not any((args.foam_moving,args.foam_rescue,args.cold_states,args.foam_matrix,args.foam_playback,
            args.foam_footprints,args.foam_footprints_only,args.connector_matrix,args.foam_performance,
            args.foam_density_probe,args.foam_packet_probe,args.foam_landing_probe,args.foam_onset_probe,
            args.muzzle_probe,args.muzzle_origin_probe,args.foam_composition_probe,args.foam_structure_probe,
            args.foam_detail_probe,args.fit_probe,args.foam_night_light_probe,args.foam_work_light,args.foam_ground_layer))
    if args.foam_night_light_probe:
        assert args.asset=='purge' and args.draft_bundle
        assert not any((args.foam_moving,args.foam_rescue,args.cold_states,args.foam_matrix,args.foam_playback,
            args.foam_footprints,args.foam_footprints_only,args.connector_matrix,args.foam_performance,
            args.foam_density_probe,args.foam_packet_probe,args.foam_landing_probe,args.foam_onset_probe,
            args.muzzle_probe,args.muzzle_origin_probe,args.foam_composition_probe,args.foam_structure_probe,
            args.foam_detail_probe,args.fit_probe))
        args.foam_work_light=True
    assert not args.foam_ground_layer or (args.foam_moving or args.foam_rescue or args.foam_playback
        or args.foam_footprints_only or args.foam_night_light_probe), 'Ground-layer pilot needs complete composition'
    assert not args.foam_work_light or args.foam_playback or args.foam_night_light_probe, 'Work-light pilot needs night comparison'
    assert not (args.foam_packet_probe and args.foam_landing_probe), 'Choose one visual layer comparison'
    if args.foam_packet_probe or args.foam_landing_probe:
        args.foam_density_probe=True
    if args.foam_rescue or args.foam_moving or args.cold_states:
        assert args.asset=='purge' and args.draft_bundle
        assert sum((args.foam_rescue,args.foam_moving,args.cold_states))==1
        assert not any((args.foam_density_probe,args.foam_performance,args.muzzle_probe,args.muzzle_origin_probe,
            args.foam_detail_probe,args.foam_composition_probe,args.foam_structure_probe,args.fit_probe,
            args.foam_matrix,args.foam_playback,args.foam_footprints,args.foam_footprints_only,args.connector_matrix,
            args.foam_onset_probe))
    if args.foam_contact_probe:
        assert args.asset=='purge' and args.draft_bundle
        assert not any(value for key,value in vars(args).items()
            if (key.startswith('foam_') or key.endswith('_probe') or key in ('cold_states','connector_matrix'))
            and key not in ('foam_contact_probe','foam_contact_reanchor')), 'Contact diagnostic is isolated'
        args.foam_onset_probe=True
    assert not args.foam_contact_reanchor or args.foam_contact_probe
    if args.foam_endpoint_methods:args.foam_endpoint_probe=True
    assert not (args.foam_nozzle_probe and args.foam_endpoint_probe), 'Choose aperture or endpoint comparison'
    if args.foam_nozzle_probe or args.foam_endpoint_probe:args.foam_onset_probe=True
    if args.foam_onset_probe:
        assert args.asset=='purge' and args.draft_bundle
        assert not any((args.foam_density_probe,args.foam_performance,args.muzzle_probe,args.muzzle_origin_probe,
            args.foam_detail_probe,args.foam_composition_probe,args.foam_structure_probe,args.fit_probe,
            args.foam_matrix,args.foam_playback,args.foam_footprints,args.foam_footprints_only,args.connector_matrix))
    if args.muzzle_origin_probe:
        assert not any((args.muzzle_probe,args.foam_composition_probe,args.foam_structure_probe,args.foam_detail_probe))
        args.muzzle_probe=True
    if args.foam_performance:
        assert args.asset=='purge' and args.draft_bundle
        assert not any((args.muzzle_probe,args.foam_detail_probe,args.foam_composition_probe,
            args.foam_structure_probe,args.fit_probe,args.foam_matrix,args.foam_playback,
            args.foam_footprints,args.foam_footprints_only,args.connector_matrix,args.foam_density_probe))
    if args.foam_density_probe:
        assert args.asset=='purge' and args.draft_bundle
        assert not any((args.muzzle_probe,args.foam_detail_probe,args.foam_composition_probe,
            args.foam_structure_probe,args.fit_probe,args.foam_matrix,args.foam_playback,
            args.foam_footprints,args.foam_footprints_only,args.connector_matrix))
    if args.foam_footprints_only:
        assert not (args.foam_matrix or args.foam_playback or args.connector_matrix)
        args.foam_footprints=True
    assert not args.foam_transition_variant or args.foam_footprints_only
    if args.foam_detail_probe:
        assert not (args.foam_composition_probe or args.foam_structure_probe), 'Choose one foam comparison'
        args.foam_structure_probe=True
    if args.foam_composition_probe or args.foam_structure_probe:
        assert not args.muzzle_probe, 'Choose one private comparison'
        assert not (args.foam_composition_probe and args.foam_structure_probe), 'Choose one foam comparison'
        args.muzzle_probe=True
    assert not args.fit_probe or args.asset=='purge' and args.draft_bundle and not (args.muzzle_probe or args.foam_matrix or args.foam_playback or args.connector_matrix)
    assert not args.muzzle_probe or args.asset=='purge' and args.draft_bundle and not (args.foam_matrix or args.foam_playback or args.connector_matrix)
    assert not (args.foam_matrix or args.foam_playback) or args.asset=='purge', 'Foam capture belongs to purge'
    assert not args.foam_footprints or args.asset=='purge' and args.draft_bundle and not (args.fit_probe or args.muzzle_probe)
    if (args.foam_matrix or args.foam_playback or args.foam_footprints or args.foam_density_probe or args.foam_performance
            or args.foam_onset_probe or args.foam_moving or args.foam_parity or args.foam_rescue or args.foam_directions_playback) and purge_bundle:
        foam=runner.read_json(purge_bundle/'native-catalogue.json')['purge'].get('foam',{})
        assert {'spine','particle','splash'}<=set(foam)<={'spine','particle','splash','additional_splashes','oriented_splashes','target_pullback'}, 'Foam matrix requires all three authored families'
        assert foam.get('oriented_splashes') in (None,True), 'Unsupported landing orientation'
        if 'additional_splashes' in foam:
            assert 1<=len(foam['additional_splashes'])<=3, 'Expected two to four complete landing variants'
    assert not args.upper_bundle or args.asset=="encasement" and args.draft_bundle, "Upper artwork needs an encasement ground draft"
    assert not args.upper_motion_check or args.upper_bundle, "Motion checks need an upper draft"
    if args.foam_parity:
        assert args.asset=='purge' and args.draft_bundle
        assert not any(value for key,value in vars(args).items()
            if (key.startswith('foam_') or key.endswith('_probe') or key in ('cold_states','connector_matrix')) and key!='foam_parity')
    assert not args.bloom_pulse_only or args.asset=='bloom', 'Pulse-only belongs to Bloom'
    if args.asset=='bloom':
        allowed={'engine','asset','plan','scratch_estimate_mib','draft_bundle','bloom_pulse_only'}
        assert all(value==parser.get_default(key) for key,value in vars(args).items() if key not in allowed), 'Bloom capture cannot mix private probes'
    if args.asset=='machinery-motion':
        allowed={'engine','asset','plan','scratch_estimate_mib','draft_bundle'}
        assert args.draft_bundle and all(value==parser.get_default(key) for key,value in vars(args).items() if key not in allowed), 'Machinery capture requires one isolated draft export'
    assert args.asset!="alpha-overview" or not (args.connector_matrix or args.draft_bundle), "Overview uses shipping art"
    assert args.asset!="scenes" or not args.connector_matrix, "Scene captures retain their authored arrangement"
    purge_head_directions=16;purge_idle_motion=True;footprints=[]
    if args.asset=='purge' and purge_bundle:
        purge=runner.read_json(purge_bundle/'native-catalogue.json')['purge']
        purge_head_directions=purge.get('direction_count',16);purge_idle_motion=bool(purge.get('motion'))
        if args.foam_footprints:
            staged=runner.read_json(args.draft_bundle/'native-catalogue.json')
            for index,part in enumerate([purge['foam']['splash'],*purge['foam'].get('additional_splashes',[])],1):
                footprints.append({'index':index,'body':part['body'],'scale':part['scale'],'shift':part['shift'],
                    'body_sha256':next(f['sha256'] for f in staged['files'] if f['target']==part['body']),
                    'ages':[14,15,19,20,21,22,23,24,32,33] if args.foam_transition_variant==index else [14,15,32,33]})
    assert not args.foam_transition_variant or 1<=args.foam_transition_variant<=len(footprints)
    footprint_images=sum(len(part['ages']) for part in footprints)
    expected_images=((96 if args.connector_matrix else 48)+purge_head_directions*2+(33 if purge_idle_motion else 0)+(64 if args.foam_matrix else 0)) if args.asset=="purge" else 40 if args.asset=="encasement" else 18 if args.asset=="animation-probe" else 62 if args.asset=="scenes" else 36 if args.connector_matrix else 12
    if args.upper_motion_check:expected_images+=33
    if args.encasement_clarity:expected_images=10+(33 if args.upper_motion_check else 0)
    if args.asset=='blight':expected_images=6
    if args.asset=='quench-assembly':expected_images=6
    if args.asset=='bloom':expected_images=110 if args.bloom_pulse_only else 418
    if args.asset=='machinery-motion':expected_images=680
    if args.asset=='barrier-matrix':
        allowed={'engine','asset','plan','scratch_estimate_mib'}
        assert all(value==parser.get_default(key) for key,value in vars(args).items() if key not in allowed), 'Barrier review uses isolated shipping/vanilla topology matrices'
        expected_images=7
    if args.foam_playback:expected_images+=272
    expected_images+=footprint_images
    if args.foam_footprints_only:expected_images=footprint_images
    if args.muzzle_probe:expected_images=16 if args.foam_detail_probe else 96
    if args.muzzle_origin_probe:expected_images=208
    if args.foam_density_probe:expected_images=660 if args.foam_landing_probe else 396 if args.foam_packet_probe else 264
    if args.foam_onset_probe:expected_images=60 if args.foam_endpoint_probe else 190 if args.foam_nozzle_probe else 76
    if args.foam_contact_probe:expected_images=40
    if args.foam_orientation_probe:expected_images=96 if args.foam_orientation_trace else 288
    if args.foam_directions_playback:expected_images=552
    if args.foam_rescue:expected_images=5
    if args.foam_moving:expected_images=128
    if args.foam_night_light_probe:expected_images=24
    if args.foam_night_cycle:expected_images=8 if args.foam_night_turn_only else 24
    if args.cold_states:expected_images=32
    if args.foam_performance:expected_images=0
    if args.factoriopedia_gui:expected_images=2
    if args.factoriopedia_family:expected_images=2*len(family_pages)
    if args.foam_parity:expected_images=0
    if args.fit_probe:
        assert 1<=len(args.fit_scales)<=4 and all(.5<=value<=2 for value in args.fit_scales)
        expected_images=56*len(args.fit_scales)
    if args.plan:
        plan={"engine":"2.1.24","asset":args.asset,"frames":expected_images,
            "scratch_estimate_bytes":args.scratch_estimate_mib*1024*1024,
            "directions":"east/southeast endpoint crops at9 tiles; baseline/end-alpha0 fade thresholds0.9/0.75/0.5/0.25" if args.foam_endpoint_probe else "east/northeast nozzle isolation at9 tiles" if args.foam_nozzle_probe else "east/southeast onset at9 tiles" if args.foam_onset_probe else "four matched-age density contexts" if args.foam_density_probe else f"{len(footprints)} isolated landing variants" if args.foam_footprints_only else "north/northeast at 6/12 tiles" if args.foam_detail_probe else f"8 chassis / {purge_head_directions} aim" if args.asset=="purge" else "authored scene cameras" if args.asset=="scenes" else 4,
            "planets":0 if args.asset in ("scenes","purge") else 1 if args.asset=='barrier-matrix' else 6,"terrains":1 if args.asset=='barrier-matrix' or args.foam_onset_probe or args.foam_performance or args.muzzle_origin_probe else 2 if args.foam_density_probe else min(len(footprints),6) if args.foam_footprints_only else 1 if args.foam_detail_probe else 6 if args.asset=="purge" else None,
            "draft_bundle":str(args.draft_bundle) if args.draft_bundle else None,
            "shipping_bundle":str(args.shipping_bundle) if args.shipping_bundle else None,
            "upper_bundle":str(args.upper_bundle) if args.upper_bundle else None,
            "foam_endpoint_feather":args.foam_endpoint_feather,
            "foam_night_light_probe":args.foam_night_light_probe,
            "performance":{'active':args.foam_performance,'bodies':32,'ticks':3600,'window_seconds':10,'night':args.foam_performance_night,'repetitions':'one per invocation'} if args.foam_performance else None,
            "native_client":"scripts/qc/factorio-2.1/native_client.py"}
        if args.factoriopedia_family:
            plan.update(directions=f"{len(family_pages)} actual encyclopedia pages; purge review reused",terrains=1,planets=0,
                pages=len(family_pages),selected_pages=family_pages,frames_per_page=2,outer_ticks=[60,600],native_update_witness=600,
                actual_gui=True,timeout_seconds=900,private_welcome_suppression=True)
        if args.asset=='bloom':
            plan.update(directions="five organ gallery and native eastward unit approach/attack",terrains=3,planets=0,surfaces=8,
                organs=5,units=2,pulse_samples=55,pulse_interval_ticks=5,unit_samples=151,unit_interval_ticks=2)
            if args.bloom_pulse_only:
                plan.update(directions="five organ pulses at daylight/actual night",terrains=1,surfaces=2,
                    units=0,unit_samples=0,unit_interval_ticks=None)
        if args.asset=='machinery-motion':
            plan.update(directions="four facings at actual day/night, native running/stopped/restarted; ambient supports stay decorative",
                terrains=1,planets=0,surfaces=8,samples_per_context=85,interval_ticks=5,duration_ticks=420,
                candidate_validation="Exact exported catalogue, original-precision raw/atlas checks and shipping animation functions; validated before native staging")
        if args.asset=='blight':
            plan.update(directions="four static variants, adjacent and isolated",terrains=3,planets=1)
        if args.asset=='quench-assembly':
            plan.update(directions="four compact base facings; native regular/capped/underground joins, clean/debug pairs",terrains=1,planets=1)
        if args.asset=='encasement':
            plan.update(directions=("five size bands, final stages"+
                (" and full pulse" if args.upper_motion_check else "; accepted pulse reused")) if args.encasement_clarity
                else "five size bands, four rescue stages",terrains=1,planets=1,
                fixed_camera_warmup=args.encasement_clarity)
        if args.foam_rescue:
            plan.update(directions="east native cocoon rescue",terrains=1)
        if args.foam_moving:
            plan.update(directions="continuous north tracking across atlas wrap",terrains=1)
        if args.foam_parity:
            plan.update(directions="east finite-supply native parity",terrains=1,planets=0)
        if args.cold_states:
            plan.update(directions="8 chassis, capped/connected, cold/thawed",terrains=1,planets=1)
        if args.foam_night_light_probe:
            plan.update(directions="matched northeast sprite/native/off lighting",terrains=1,planets=0)
        if args.foam_night_cycle:
            plan.update(directions="8 changed-head active night views" if args.foam_night_turn_only
                else "8 production chassis, sustained/turning/stopped",terrains=6,planets=0)
        if args.foam_orientation_probe:
            plan.update(directions=f"8 incoming bearings, 3 rotation modes, 2 bursts, {2 if args.foam_orientation_trace else 6} matched impact ages",terrains=1,planets=0)
        if args.foam_directions_playback:
            plan.update(directions="8 incoming bearings, two four-scene264-sample clips, all landing variants",terrains=1,planets=0)
        if args.foam_endpoint_methods:
            plan.update(directions="E/SE target crops: baseline, fade duration2, duration2/end-alpha0, measured-fluid-debit cosmetic endpoint offsets0.75/1.5 tiles; private placement only")
        if args.foam_contact_probe:
            plan.update(directions="SE/NW: current, spine-only, packet-only, extra0.375/0.75 visual compensation; marked landing anchors and unchanged native damage")
            if args.foam_contact_reanchor:
                plan.update(directions="SE/NW: current, zero spine shift, fade1, fade1/end-alpha0, zero shift/fade1/end-alpha0; native0.75 anchor fixed")
        print(json.dumps(plan))
        return
    if args.asset=='machinery-motion':
        from machinery_candidate import load
        load(args.draft_bundle)  # Refuse incomplete exports before allocating a native run.
    before=runner.source_inputs.snapshot(ROOT)
    record=runner.managed("stage",{"quality":"enabled","base_only":False,"test_dependencies":[],
        "scratch_estimate_bytes":args.scratch_estimate_mib*1024*1024,
        "scenario":"geothermal-visual","engine":str(args.engine.resolve()),
        "reproduction":subprocess.list2cmdline(["python",*sys.argv])})
    evidence=Path(record["evidence"])
    helper=Path(record["mutable"]["esir-qc-native-tests"])
    main_mod=Path(record["mutable"]["exotic-space-industries-remembrance"])
    result={"passed":False,"run_id":record["run_id"],"scope":"rendered "+args.asset,
            "presentation_source":"shipping" if args.shipping_bundle else "draft" if args.draft_bundle else "current"}
    bloom_staged=None
    machinery_staged=None
    try:
        # The shared graphical client consumes the legacy context aliases while
        # the managed native runner keeps its canonical fields for closeout.
        record.update(mod_view_root=runner.native_path(record["mods"]),
            write_data_root=record["write_data"],scratch_root=record["scratch"])
        write_json(evidence/"context.json",record)
        selected={row["name"]:row["enabled"] for row in runner.read_json(Path(record["mods"])/"mod-list.json")["mods"]}
        info=runner.read_json(helper/"info.json")
        info["dependencies"]=["base = 2.1.24"]+["? "+name for name,enabled in sorted(selected.items())
            if enabled and name not in ("base",info["name"])]
        write_json(helper/"info.json",info)
        if args.asset=='barrier-matrix':
            shutil.copy2(ROOT/'scripts/qc/geothermal-presentation/data-barrier.lua',helper/'data-final-fixes.lua')
        if purge_bundle and args.asset in ("purge","scenes"):
            catalogue=runner.read_json(purge_bundle/"native-catalogue.json")
            for entry in catalogue['implementation']:
                assert hashlib.sha256((ROOT/entry['path']).read_bytes()).hexdigest()==entry['sha256'], 'Purge implementation changed after export'
            for index,entry in enumerate(catalogue.get('sources',[])):
                source=ROOT/entry['path']
                assert hashlib.sha256(source.read_bytes()).hexdigest()==entry['sha256'], 'Purge source evidence changed after export'
                if entry.get('nexus_provenance'):
                    write_json(evidence/f'purge-nexus-source-{index}.json',entry)
            if args.shipping_bundle:
                from purge_shipping import verify_media, native_assertions
                shipping=verify_media(ROOT,catalogue)
                write_json(evidence/'purge-shipping-media.json',shipping)
                result['shipping_media']=shipping
                (helper/'data-final-fixes.lua').write_text(native_assertions(catalogue,runner.lua),encoding='utf8')
            else:
                for entry in catalogue['files']:
                    source=ROOT/entry['source'];assert hashlib.sha256(source.read_bytes()).hexdigest()==entry['sha256']
                    target=(helper/'graphics'/entry['target']).resolve()
                    assert target.is_relative_to((helper/'graphics').resolve())
                    target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
                (helper/'data-final-fixes.lua').write_text(
                    'require("__exotic-space-industries-remembrance__/prototypes/geothermal-purge").apply('+\
                    'data.raw["fluid-turret"]["ei-geothermal-purge-turret"],'+runner.lua(catalogue['purge'])+\
                    ',"__esir-qc-native-tests__/graphics/")\n'+
                    ('require("__exotic-space-industries-remembrance__/prototypes/geothermal-purge").apply_stream('+\
                    'data.raw.stream["ei-geothermal-sterilant-stream"],'+runner.lua(catalogue['purge']['foam'])+\
                    ',"__esir-qc-native-tests__/graphics/")\n' if catalogue['purge'].get('foam') else ''),encoding='utf-8')
            shutil.copy2(purge_bundle/'native-catalogue.json',evidence/'purge-native-catalogue.json')
            if catalogue['purge'].get('foam'):
              with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                target.write('''
local stream=data.raw.stream["ei-geothermal-sterilant-stream"]
local config=require("__exotic-space-industries-remembrance__/lib/geothermal-config")
log("ESIR_PURGE_RADII "..config.purge_radius.." "..stream.initial_action[1].radius.." "..stream.action[1].radius)
''')
                if footprints:
                    target.write('''
for index,animation in ipairs(data.raw.explosion["ei-geothermal-foam-splash"].animations) do
    local variant=table.deepcopy(data.raw.explosion["ei-geothermal-foam-splash"])
    variant.name="esir-qc-purge-footprint-"..index
    variant.animations={table.deepcopy(animation)}
    data:extend{variant}
end
''')
            if args.fit_probe:
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    target.write((ROOT/'scripts/qc/geothermal-presentation/purge-fit-data.lua').read_text())
            if args.foam_density_probe:
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    target.write((ROOT/'scripts/qc/geothermal-presentation/purge-density-data.lua').read_text())
            if args.foam_orientation_probe:
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    target.write((ROOT/'scripts/qc/geothermal-presentation/purge-orientation-data.lua').read_text())
            if args.foam_directions_playback:
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    target.write('''
local visual=data.raw.stream["ei-geothermal-sterilant-stream-visual"]
if visual then
    visual.created_effect={type="direct",action_delivery={type="instant",target_effects={
        {type="script",effect_id="esir-qc-purge-visual-created"}}}}
    visual.action={type="direct",action_delivery={type="instant",target_effects={
        {type="script",effect_id="esir-qc-purge-visual-landed"}}}}
end
for _,role in ipairs{"initial","sustained"} do
    local name=role=="initial" and "ei-geothermal-foam-splash" or "ei-geothermal-foam-splash-sustained"
    data.raw.explosion[name].created_effect={type="direct",action_delivery={type="instant",target_effects={
        {type="script",effect_id="esir-qc-purge-continuity-"..role}}}}
end
''')
            if args.foam_performance:
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    target.write('''
local visual=assert(data.raw.stream["ei-geothermal-sterilant-stream-visual"],"Benchmark requires the current cosmetic controller on both sides")
visual.created_effect={type="direct",action_delivery={type="instant",target_effects={
    {type="script",effect_id="esir-qc-purge-performance-visual"}}}}
''')
            if args.foam_moving or args.foam_parity:
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    target.write('''
local delivery=data.raw["fluid-turret"]["ei-geothermal-purge-turret"].attack_parameters.ammo_type.action.action_delivery
local effects=delivery.source_effects or {}
if effects.type then effects={effects} end
effects[#effects+1]={type="script",effect_id="esir-qc-purge-moving-launch"}
delivery.source_effects=effects
for _,role in ipairs{"initial","recurring"} do
    local name=role=="initial" and "ei-geothermal-foam-splash" or "ei-geothermal-foam-splash-sustained"
    data.raw.explosion[name].created_effect={type="direct",action_delivery={type="instant",target_effects={
        {type="script",effect_id="esir-qc-purge-moving-"..role}}}}
end
''')
                    if args.foam_parity:
                        target.write('''
-- Keep observer names distinct while retaining identical native delivery.
local effects=data.raw["fluid-turret"]["ei-geothermal-purge-turret"].attack_parameters.ammo_type.action.action_delivery.source_effects
effects[#effects].effect_id="esir-qc-purge-parity-launch"
for _,role in ipairs{"initial","recurring"} do
    local name=role=="initial" and "ei-geothermal-foam-splash" or "ei-geothermal-foam-splash-sustained"
    data.raw.explosion[name].created_effect.action_delivery.target_effects[1].effect_id="esir-qc-purge-parity-"..role
end
''')
            if args.foam_endpoint_feather:
                from spine_endpoint import stage
                part=catalogue['purge']['foam']['spine']
                source=(helper/'graphics'/part['body']).resolve()
                destination=helper/'graphics/spine-endpoint-probe.png'
                write_json(evidence/'spine-endpoint-probe.json',
                    stage(source,destination,part,args.foam_endpoint_feather))
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    target.write('data.raw.stream["ei-geothermal-sterilant-stream"].spine_animation.filename='
                        '"__esir-qc-native-tests__/graphics/spine-endpoint-probe.png"\n')
            if args.foam_ground_layer:
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    target.write('''
for _,name in ipairs{"ei-geothermal-foam-splash","ei-geothermal-foam-splash-sustained"} do
    data.raw.explosion[name].render_layer="lower-object-above-shadow"
end
for name,prototype in pairs(data.raw.explosion) do
    if string.match(name,"^esir%-qc%-purge%-footprint%-%d+$") then
        prototype.render_layer="lower-object-above-shadow"
    end
end
''')
            if args.foam_rescue:
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    target.write('''
local stream=data.raw.stream["ei-geothermal-sterilant-stream"]
local config=require("__exotic-space-industries-remembrance__/lib/geothermal-config")
for _,actions in ipairs{stream.initial_action,stream.action} do
    assert(#actions==3 and actions[1].type=="area" and actions[2].type=="direct" and actions[3].type=="direct")
    local area=actions[1]
    assert(area.force=="enemy" and area.ignore_collision_condition==true)
    assert(area.radius==config.purge_radius and area.action_delivery.type=="instant")
    local effects=area.action_delivery.target_effects
    assert(#effects==2 and effects[1].type=="script" and effects[2].type=="damage" and effects[2].damage.amount==3)
    assert(effects[1].effect_id==config.sterilize_effect and effects[2].damage.type=="fire")
end
log("ESIR_PURGE_RESCUE_SINGLE_AREA_DELIVERY")
''')
            if args.foam_work_light:
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    if args.foam_night_light_probe:
                        target.write('local measured='+runner.lua(catalogue['purge']['muzzle'])+'\n')
                        target.write('''
local control=table.deepcopy(data.raw["fluid-turret"]["ei-geothermal-purge-turret"])
control.name="esir-qc-purge-night-control"
control.hidden=true;control.hidden_in_factoriopedia=true;control.minable=nil
data:extend{control}
local lamp=table.deepcopy(control)
lamp.name="esir-qc-purge-night-muzzle"
lamp.muzzle_light={size=24,intensity=.6,color={1,.98,.92}}
lamp.muzzle_animation={filename="__core__/graphics/empty.png",size=1}
local shift={rotations={}}
for direction=0,63 do
    local angle=direction*2*math.pi/64
    shift.rotations[#shift.rotations+1]={frames={{
        measured.center.north_east[1]+math.sin(angle)*measured.length,
        measured.center.north_east[2]-math.cos(angle)*measured.length/math.sqrt(2)}}}
end
for _,state in ipairs{"folded","preparing","prepared","starting_attack","attacking","ending_attack","folding"} do
    lamp[state.."_muzzle_animation_shift"]=table.deepcopy(shift)
end
data:extend{lamp}
''')
                    target.write('''
local body=data.raw["fluid-turret"]["ei-geothermal-purge-turret"]
local views=body.graphics_set.base_visualisation
if views.animation then views={views} end
views[#views+1]={draw_when_no_ammo=false,draw_when_frozen=false,
    enabled_states={"prepared","starting-attack","attacking","ending-attack"},
    animation={filename="__core__/graphics/light-medium.png",size=300,scale=4,
        draw_as_light=true,blend_mode="additive",tint={r=.25,g=.245,b=.23,a=.25}}}
body.graphics_set.base_visualisation=views
''')
            if args.cold_states:
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    target.write('''
local heater=table.deepcopy(data.raw["heat-interface"]["heat-interface"])
heater.name="esir-qc-purge-heater"
heater.picture={filename="__core__/graphics/empty.png",size=1}
data:extend{heater}
''')
            if args.foam_contact_probe:
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    target.write((ROOT/'.codex/esir/asset-generators/geothermal/purge-contact-data.lua').read_text())
            elif args.foam_onset_probe:
                from PIL import Image, ImageDraw
                part=catalogue['purge']['foam']['spine']
                width,height,columns=part['width'],part['height'],part['columns']
                center_y=round(height/2-part['shift'][1]*32/part['scale'])
                assert 4<=center_y<height-4
                marker=Image.new('RGBA',(columns*width,((32+columns-1)//columns)*height))
                draw=ImageDraw.Draw(marker)
                for frame in range(32):
                    x,y=(frame%columns)*width,(frame//columns)*height+center_y
                    draw.rectangle((x,y-1,x+width-1,y),fill=(255,255,255,255))
                    draw.rectangle((x,y-4,x+2,y+3),fill=(255,32,32,255))
                    draw.rectangle((x+width-3,y-4,x+width-1,y+3),fill=(32,255,255,255))
                marker.save(helper/'graphics/spine-uv-probe.png')
                write_json(evidence/'spine-uv-probe.json',dict(width=width,height=height,columns=columns,
                    scale=part['scale'],shift=part['shift'],center_row=center_y,
                    sha256=hashlib.sha256((helper/'graphics/spine-uv-probe.png').read_bytes()).hexdigest()))
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    target.write((ROOT/'scripts/qc/geothermal-presentation/purge-onset-data.lua').read_text())
            if args.muzzle_probe:
                from PIL import Image, ImageDraw
                marker=Image.new('RGBA',(256,16));draw=ImageDraw.Draw(marker)
                for frame in range(32):
                    x,y=(frame%16)*16,(frame//16)*8
                    draw.ellipse((x+6,y+2,x+9,y+5),fill=(255,255,255,255))
                marker.save(helper/'graphics/muzzle-probe.png')
                spine=Image.new('RGBA',(512,16));draw=ImageDraw.Draw(spine)
                for frame in range(32):
                    x,y=(frame%16)*32,(frame//16)*8
                    draw.rectangle((x,y+3,x+31,y+4),fill=(255,255,255,255))
                spine.save(helper/'graphics/spine-probe.png')
                with (helper/'data-final-fixes.lua').open('a',encoding='utf-8') as target:
                    target.write((ROOT/'scripts/qc/geothermal-presentation/purge-calibration-data.lua').read_text())
        elif args.draft_bundle and args.asset in ("encasement","blight"):
            crop=runner.read_json(args.draft_bundle/"crop-manifest.json")
            frame_count=16 if args.asset=='encasement' else 4
            assert crop["frames"]==frame_count and not crop["split_directions"]
            relative=args.asset+'-draft'
            graphics=helper/'graphics'/relative;graphics.mkdir(parents=True)
            for role,filename in (("Object","body.png"),("Shadow","shadow.png"),("Light A","glow.png")):
                if role not in crop["passes"]:continue
                source=Path(crop["passes"][role]["path"])
                assert hashlib.sha256(source.read_bytes()).hexdigest()==crop["passes"][role]["sha256"]
                shutil.copy2(source,graphics/filename)
            ground={key:crop[key] for key in ("columns","shift","scale")}
            ground.update(width=crop["frame_width"],height=crop["frame_height"],count=frame_count,
                body=relative+"/body.png",shadow=relative+"/shadow.png")
            if "Light A" in crop["passes"]:ground["glow"]=relative+"/glow.png"
            assets={"encasement":{"ground":ground,"upper":{}}} if args.asset=='encasement' else {'blight':ground}
            write_json(evidence/"draft-crop-manifest.json",crop)
            if args.upper_bundle:
                catalogue=args.upper_bundle/"bands.json"
                declarations=runner.read_json(catalogue)["bands"] if catalogue.is_file() else [{"size":3,"bundle":str(args.upper_bundle)}]
                settings=assets["encasement"]["upper"];crops=[]
                for declaration in declarations:
                    size=declaration["size"];assert size in (2,3,5,9) and size not in settings
                    upper=runner.read_json(ROOT/Path(declaration["bundle"])/"crop-manifest.json")
                    cycle=upper.get("group_frames") or 1
                    assert cycle in (1,32) and upper["frames"]==4*cycle and not upper["split_directions"]
                    assert bool(upper.get("split_groups"))==(cycle==32)
                    upper_graphics=helper/f"graphics/encasement-upper-{size}";upper_graphics.mkdir(parents=True)
                    for role,filename in (("Object","body"),("Shadow","shadow")):
                        entries=upper["passes"][role] if cycle==32 else [upper["passes"][role]]
                        for group,entry in enumerate(entries):
                            source=Path(entry["path"])
                            assert hashlib.sha256(source.read_bytes()).hexdigest()==entry["sha256"]
                            shutil.copy2(source,upper_graphics/f"{filename}-{group}.png")
                    row={key:upper[key] for key in ("columns","shift","scale")}
                    row.update(width=upper["frame_width"],height=upper["frame_height"],cycle=cycle,
                        stages=[{role:f"encasement-upper-{size}/{role}-{stage if cycle==32 else 0}.png"
                            for role in ("body","shadow")} for stage in range(4)])
                    settings[size]=row;crops.append(upper)
                assert not args.upper_motion_check or settings.get(3,{}).get("cycle")==32, "Motion probe needs an animated size-3 upper layer"
                write_json(evidence/"upper-crop-manifests.json",crops)
            # Review the production registrar itself, including contact-art mapping.
            # Only incomplete/static pilots relax the complete animated-band gate.
            partial=args.asset=='encasement' and (set(assets["encasement"]["upper"])!={2,3,5,9} or any(
                row["cycle"]!=32 for row in assets["encasement"]["upper"].values()))
            (helper/"data-final-fixes.lua").write_text(
                'local assets='+runner.lua(assets)+'\n'+
                'require("__exotic-space-industries-remembrance__/prototypes/mantle-bloom-ground").apply('+
                'assets,"__esir-qc-native-tests__/graphics/",'+runner.lua(partial)+')\n',encoding="utf-8")
            write_json(evidence/"ground-layer-catalogue.json",{"assets":assets,"partial":partial})
        elif args.asset=='quench-assembly':
            from quench_candidate import stage
            stage(args.draft_bundle,helper,evidence,runner)
        elif args.asset=='bloom' and args.draft_bundle:
            from bloom_candidate import stage
            bloom_staged=stage(args.draft_bundle,helper,evidence,runner)
        elif args.asset=='machinery-motion':
            from machinery_candidate import stage
            machinery_staged=stage(args.draft_bundle,helper,evidence,runner)
        elif args.draft_bundle:
            assert args.asset=="survey-station", "Draft connector pilot is scoped to the survey station"
            crop=runner.read_json(args.draft_bundle/"crop-manifest.json")
            assert not crop["split_directions"] and crop["directions"]==4
            graphics=helper/"graphics/survey-draft"
            graphics.mkdir(parents=True,exist_ok=True)
            for role,filename in (("Object","body.png"),("Shadow","shadow.png"),("Light A","glow.png")):
                source=Path(crop["passes"][role]["path"])
                assert hashlib.sha256(source.read_bytes()).hexdigest()==crop["passes"][role]["sha256"]
                shutil.copy2(source,graphics/filename)
            settings={key:crop[key] for key in ("frame_width","frame_height","columns","animation_frames","shift","scale")}
            (helper/"data-final-fixes.lua").write_text('local crop='+runner.lua(settings)+'''
local station=data.raw["assembling-machine"]["ei-geothermal-survey-station"]
local animation={}
for index,direction in ipairs{"north","east","south","west"} do
    local layers={}
    for _,pass in ipairs{"body","shadow","glow"} do
        layers[#layers+1]={filename="__esir-qc-native-tests__/graphics/survey-draft/"..pass..".png",
            width=crop.frame_width,height=crop.frame_height,
            y=(index-1)*math.ceil(crop.animation_frames/crop.columns)*crop.frame_height,
            scale=crop.scale,shift=crop.shift,frame_count=crop.animation_frames,
            line_length=crop.columns,animation_speed=0.18,draw_as_shadow=pass=="shadow",
            draw_as_glow=pass=="glow",blend_mode=pass=="glow" and "additive" or "normal"}
    end
    animation[direction]={layers=layers}
end
station.graphics_set={animation=animation}
local kit=require("__exotic-space-industries-remembrance__/prototypes/geothermal-connectors")
kit.decorate(station.energy_source.fluid_box,"energy_source.fluid_box",1,1)
''',encoding="utf-8")
            write_json(evidence/"draft-crop-manifest.json",crop)
        source=ROOT/"scripts/qc/geothermal-presentation"/({"alpha-overview":"visual-alpha.lua","scenes":"visual-scenes.lua","animation-probe":"visual-animation-probe.lua","encasement":"visual-encasement.lua","purge":"visual-purge.lua"}.get(args.asset,"visual.lua"))
        if args.asset=='blight':source=source.with_name('visual-blight.lua')
        if args.asset=='bloom':source=source.with_name('visual-bloom.lua')
        if args.asset=='quench-assembly':source=source.with_name('visual-quench.lua')
        if args.asset=='machinery-motion':source=source.with_name('visual-machinery-motion.lua')
        if args.asset=='barrier-matrix':source=source.with_name('visual-barrier.lua')
        if args.muzzle_probe:source=source.with_name('visual-purge-calibration.lua')
        if args.fit_probe:source=source.with_name('visual-purge-fit.lua')
        if args.foam_density_probe:source=source.with_name('visual-purge-density.lua')
        if args.foam_onset_probe:source=source.with_name('visual-purge-onset.lua')
        if args.foam_contact_probe:source=ROOT/'.codex/esir/asset-generators/geothermal/purge-contact-visual.lua'
        if args.foam_orientation_probe:source=source.with_name('visual-purge-orientation.lua')
        if args.foam_directions_playback:source=source.with_name('visual-purge-directions.lua')
        if args.foam_rescue:source=source.with_name('visual-purge-rescue.lua')
        if args.foam_rescue:
            bloom=main_mod/'scripts/control/mantle-bloom.lua'
            original=bloom.read_text(encoding='utf-8')
            assert original.endswith('return model\n'), 'Private Bloom hook needs the known module return'
            bloom.write_text(original.removesuffix('return model\n')+'''
local qc_deaths={}
local original_removed=model.on_removed
model.on_removed=function(event)
    if event.name==defines.events.on_entity_died and ei_lib.entity_check(event.entity) and event.entity.unit_number then
        local cause=ei_lib.get_valid_entity(event.cause)
        qc_deaths[event.entity.unit_number]={tick=event.tick,cause=cause and cause.name,
            cause_id=cause and cause.unit_number}
    end
    return original_removed(event)
end
model.qc={spawn=spawn,deaths=qc_deaths}
return model
''',encoding='utf-8')
        if args.foam_moving:source=source.with_name('visual-purge-moving.lua')
        if args.foam_parity:source=source.with_name('visual-purge-parity.lua')
        if args.cold_states:source=source.with_name('visual-purge-cold.lua')
        if args.foam_performance:
            source=source.with_name('visual-purge-performance.lua')
            bloom=main_mod/'scripts/control/mantle-bloom.lua'
            original=bloom.read_text(encoding='utf-8')
            assert original.endswith('return model\n'), 'Private cleanup profile needs the known module return'
            bloom.write_text(original.removesuffix('return model\n')+
                'model.qc={sterile_step=sterile_step}\nreturn model\n',encoding='utf-8')
        if args.foam_night_light_probe:source=source.with_name('visual-purge-night.lua')
        if args.foam_night_cycle:source=source.with_name('visual-purge-night-cycle.lua')
        if args.asset=="animation-probe":
            from PIL import Image, ImageDraw
            sheet=Image.new("RGBA",(256,256));draw=ImageDraw.Draw(sheet)
            for frame in range(16):
                x,y=(frame%4)*64,(frame//4)*64
                draw.rectangle((x,y,x+63,y+63),fill=(16+frame*15,240-frame*13,40+frame*9,255))
                draw.rectangle((x+frame*3,y+8,x+frame*3+5,y+55),fill=(255,255,255,255))
            (helper/"graphics").mkdir(exist_ok=True)
            sheet.save(helper/"graphics/clock-probe.png")
            shutil.copy2(source.parent/"data-animation-probe.lua",helper/"data-final-fixes.lua")
        if args.asset=="scenes":
            from adapter import stage_fixture
            staged_purge=(helper/"data-final-fixes.lua").read_text() if purge_bundle else ""
            stage_fixture(source.parent,helper)
            if staged_purge:
                final_data=helper/"data-final-fixes.lua"
                final_data.write_text(staged_purge+final_data.read_text(),encoding="utf-8")
        if args.factoriopedia_gui:
            source=source.with_name('visual-purge-factoriopedia.lua')
            with (helper/'data-final-fixes.lua').open('a',encoding='utf8') as target:
                target.write('''
local scene=data.raw["fluid-turret"]["ei-geothermal-purge-turret"].factoriopedia_simulation
assert(#scene.mods==1 and scene.mods[1]=="exotic-space-industries-remembrance")
scene.mods[#scene.mods+1]="esir-qc-native-tests" -- Private observer only.
scene.init=scene.init..'\\nremote.call("esir-geothermal-visual","simulation_probe","init")'
scene.update=scene.update..'\\nremote.call("esir-geothermal-visual","simulation_probe","update")'
data.raw.stream["ei-geothermal-sterilant-stream-visual"].created_effect={type="direct",action_delivery={type="instant",target_effects={
    {type="script",effect_id="esir-qc-purge-simulation-visual"}}}}
''')
        if not args.factoriopedia_family:
            (main_mod/"scripts/control/qc-geothermal-visual.lua").write_text(source.read_text(),encoding="utf-8")
            with (main_mod/"control.lua").open("a",encoding="utf-8") as target:
                target.write('\nrequire("scripts/control/qc-geothermal-visual")\n')
        (helper/"control.lua").write_text('''local config=require("fixture-config")
script.on_init(function()
    if game.simulation then return end
    local defaults={startup={},["runtime-global"]={},["runtime-per-user"]={}}
    for name,prototype in pairs(prototypes.mod_setting) do
        defaults[prototype.setting_type][name]=prototype.default_value
    end
    helpers.write_file("native-setting-defaults.json",helpers.table_to_json{
        run_id=config.run_id,suite=config.suite,profile=config.profile,phase=config.phase,
        input_hash=config.input_hash,engine_version=script.active_mods.base,defaults=defaults},false)
    if remote.interfaces.freeplay then
        remote.call("freeplay","set_skip_intro",true)
        remote.call("freeplay","set_disable_crashsite",true)
    end
end)
script.on_event(defines.events.on_tick,function(event)
    if game.simulation then
        remote.call("esir-geothermal-visual","simulation_step",event.tick)
        return
    end
    remote.call("esir-geothermal-visual","step",event.tick)
end)
script.on_event(defines.events.on_player_created,function(event)
    if game.simulation then return end
    remote.call("esir-geothermal-visual","step",event.tick)
    game.tick_paused=false
end)
''' + ('''
script.on_event(defines.events.on_script_trigger_effect,function(event)
    remote.call("esir-geothermal-visual","observe",event)
end)
''' if args.muzzle_origin_probe or args.foam_onset_probe or args.foam_moving or args.foam_parity or args.foam_landing_probe or args.foam_orientation_probe or args.foam_directions_playback or args.foam_performance or args.factoriopedia_gui else '') + '''
''' + ('''
script.on_event(defines.events.on_trigger_created_entity,function(event)
    remote.call("esir-geothermal-visual","created",event)
end)
''' if args.foam_orientation_probe else '') + '''
''' + ('''
script.on_event(defines.events.on_entity_damaged,function(event)
    remote.call("esir-geothermal-visual","damaged",event)
end)
''' if args.foam_rescue else ''),encoding="utf-8")
        if args.factoriopedia_family:
            from factoriopedia_family import stage
            stage(source.parent,helper)
        fixture={"run_id":record["run_id"],"expected_mods":selected,"input_hash":"pending",
            "suite":"geothermal-visual","profile":args.asset,"phase":"candidate","engine_version":"2.1.24",
            "parameters":{"asset":args.asset,"connector_matrix":args.connector_matrix,"upper_motion_check":args.upper_motion_check,"foam_matrix":args.foam_matrix,"foam_playback":args.foam_playback,
                "encasement_clarity":args.encasement_clarity,
                "factoriopedia_pages":{name:True for name in family_pages} if family_pages is not None else None,
                "factoriopedia_page_count":len(family_pages) if family_pages is not None else None,
                "bloom_pulse_only":args.bloom_pulse_only,
                "bloom_candidate_sha256":bloom_staged['catalogue_sha256'] if bloom_staged else None,
                "machinery_candidate_sha256":machinery_staged['receipt_sha256'] if machinery_staged else None,
                "purge_head_directions":purge_head_directions,"purge_idle_motion":purge_idle_motion,
                "fit_probe":args.fit_probe,"fit_scales":args.fit_scales,"muzzle_probe":args.muzzle_probe,
                "muzzle_origin_probe":args.muzzle_origin_probe,
                "foam_composition_probe":args.foam_composition_probe,
                "foam_structure_probe":args.foam_structure_probe,
                "foam_detail_probe":args.foam_detail_probe,
                "foam_density_probe":args.foam_density_probe,
                "foam_packet_probe":args.foam_packet_probe,
                "foam_landing_probe":args.foam_landing_probe,
                "foam_ground_layer":args.foam_ground_layer,
                "foam_work_light":args.foam_work_light,
                "foam_endpoint_feather":args.foam_endpoint_feather,
                "foam_night_light_probe":args.foam_night_light_probe,
                "foam_night_turn_only":args.foam_night_turn_only,
                "foam_onset_probe":args.foam_onset_probe,
                "foam_nozzle_probe":args.foam_nozzle_probe,
                "foam_endpoint_probe":args.foam_endpoint_probe,
                "foam_endpoint_methods":args.foam_endpoint_methods,
                "foam_contact_probe":args.foam_contact_probe,
                "foam_contact_reanchor":args.foam_contact_reanchor,
                "foam_orientation_probe":args.foam_orientation_probe,
                "foam_orientation_trace":args.foam_orientation_trace,
                "foam_directions_playback":args.foam_directions_playback,
                "foam_parity":args.foam_parity,
                "foam_performance":args.foam_performance,
                "foam_performance_night":args.foam_performance_night,
                "foam_footprints":footprints,
                "foam_footprints_only":args.foam_footprints_only,
                "muzzle":catalogue['purge']['muzzle'] if args.muzzle_probe or args.foam_onset_probe or args.foam_directions_playback else None}}
        (helper/"fixture-config.lua").write_text("return "+runner.lua(fixture)+"\n",encoding="utf-8")
        identity=runner.source_hash({"main":main_mod,"helper":helper})[0]
        fixture["input_hash"]=identity
        (helper/"fixture-config.lua").write_text("return "+runner.lua(fixture)+"\n",encoding="utf-8")
        frozen,inputs=runner.source_hash({"main":main_mod,"helper":helper})
        write_json(evidence/"visual-inputs.json",{"identity":identity,"frozen":frozen,"files":inputs})
        seed=Path(record["scratch"])/"visual-seed.zip"
        selection=runner.phase_inputs(record,identity)[1]
        created=runner.run_process([record["engine"],"--config",runner.native_path(record["config"]),
            "--mod-directory",runner.native_path(record["mods"]),"--disable-audio","--create",seed,
            "--map-gen-seed","741926"],evidence/"create.log",600)
        assert created["exit_code"]==0 and not created["fatal"] and not created["timed_out"]
        runner.verify_engine_log(record,created["log"])
        runner.validate_selection(record,selection,fixture,created,evidence,"visual-seed")
        with (evidence/"client-launcher.log").open("w",encoding="utf-8") as launcher:
            # Match the existing native runner's direct Steam-client launch.
            # Process-local identity leaves installed profiles/settings untouched.
            environment=os.environ.copy()
            environment.update(SteamAppId='427520',SteamGameId='427520')
            subprocess.run([sys.executable,"-B",str(ROOT/"scripts/qc/factorio-2.1/native_client.py"),
                "--run",str(evidence),"--engine",record["engine"],"--save",str(seed),
                "--marker","geothermal-visual.json","--phase","geothermal-visual",
                "--timeout","900" if args.factoriopedia_family else "600","--width","1600","--height","1000",
                *(['--visible'] if args.factoriopedia_family else []),
                *(['--visible','--witness-marker','purge-simulation-witness.json'] if args.factoriopedia_gui else []),
                *(['--benchmark-ticks','3600','--warm-marker','purge-performance-ready.json'] if args.foam_performance else [])],check=True,stdout=launcher,stderr=subprocess.STDOUT,
                env=environment)
        receipt=runner.read_json(evidence/"geothermal-visual.receipt.json")
        assert receipt["run_id"]==record["run_id"] and receipt["input_hash"]==identity
        assert len(receipt["images"])==expected_images and all(check["passed"] for check in receipt["checks"])
        runner.verify_engine_log(record,evidence/"geothermal-visual.client.log")
        if args.factoriopedia_gui:
            log=(evidence/'geothermal-visual.client.log').read_text(encoding='utf8')
            witnesses=[json.loads(match) for match in re.findall(r'ESIR_PURGE_TRUE_SIMULATION (\{[^\r\n]+\})',log)]
            assert witnesses and all(w['run_id']==record['run_id'] and w['input_hash']==identity
                and w['simulation'] is True and w['visual_creations']>=10 and w['gameplay_impacts']>0
                and w['controller_entries']==1 for w in witnesses), 'No valid actual-simulation controller witness'
            result['actual_simulation']=witnesses
        if args.factoriopedia_family:
            from factoriopedia_family import retain
            assert receipt.get('fixture_cheat_mode') is True, 'Private welcome suppression was not active'
            result['actual_family_simulations']=retain(
                (evidence/'geothermal-visual.client.log').read_text(encoding='utf8'),receipt,
                record['run_id'],identity,Path(record['scratch'])/'client/script-output',evidence,family_pages)
        assert runner.source_hash({"main":main_mod,"helper":helper})[0]==frozen
        assert not runner.source_inputs.changes(before,runner.source_inputs.snapshot(ROOT))
        runner.managed("validate",{"run_id":record["run_id"]})
        result.update(passed=True,images=receipt["images"],checks=len(receipt["checks"]),
            review="Native captures require visual inspection before presentation acceptance")
        if args.asset=='bloom':
            result.update(input_hash=identity,engine_version='2.1.24',bloom_pulse_only=args.bloom_pulse_only)
            if bloom_staged:
                from bloom_candidate import verify_log, verify_staged
                verify_staged(bloom_staged)
                for log in ('create.log','geothermal-visual.client.log'):
                    verify_log((evidence/log).read_text(encoding='utf-8'),bloom_staged)
                result['bloom_candidate_sha256']=bloom_staged['catalogue_sha256']
        if machinery_staged:
            from machinery_candidate import verify_log, verify_staged
            verify_staged(machinery_staged)
            for log in ('create.log','geothermal-visual.client.log'):
                verify_log((evidence/log).read_text(encoding='utf-8'),machinery_staged)
            assert receipt['candidate_sha256']==machinery_staged['receipt_sha256']
            result.update(input_hash=identity,engine_version='2.1.24',machinery_candidate_sha256=machinery_staged['receipt_sha256'])
        if args.foam_performance:
            from performance import summarize, summarize_cleanup
            summary=summarize(evidence/'geothermal-visual.performance.csv',receipt['performance_capture'])
            summary.update(fixture=receipt['performance'],capture=receipt['performance_capture'])
            output=Path(record['scratch'])/'client/script-output'
            for name in ('purge-cleanup-times.tsv','purge-cleanup-profile.json'):
                shutil.copy2(output/name,evidence/name)
            summary['cleanup']=summarize_cleanup(evidence/'purge-cleanup-times.tsv',
                runner.read_json(evidence/'purge-cleanup-profile.json'),record['run_id'],identity)
            write_json(evidence/'purge-performance-summary.json',summary)
            result.update(performance=summary,review='One warmed graphics measurement; compare repeated matched catalogue runs separately')
        if purge_bundle and args.asset=='purge' and catalogue['purge'].get('foam'):
            log=evidence/'geothermal-visual.client.log'
            observations=re.findall(r'ESIR_PURGE_RADII ([0-9.]+) ([0-9.]+) ([0-9.]+)',log.read_text(encoding='utf-8'))
            assert len(observations)==1, 'Need one resolved native impact-radius observation'
            config_radius,initial_radius,recurring_radius=map(float,observations[0])
            assert config_radius==initial_radius==recurring_radius
            result.update(input_hash=identity,engine_version='2.1.24',
                catalogue_sha256=hashlib.sha256((evidence/'purge-native-catalogue.json').read_bytes()).hexdigest(),
                native_radius={'config':config_radius,'initial':initial_radius,'recurring':recurring_radius})
            result['native_radius_log']={'path':str(log.relative_to(ROOT)),
                'sha256':hashlib.sha256(log.read_bytes()).hexdigest()}
        if args.shipping_bundle:
            log=evidence/'geothermal-visual.client.log'
            assert log.read_text(encoding='utf8').count('ESIR_PURGE_SHIPPING_PATHS_VERIFIED')==1, 'Need one native shipping-path witness'
    except Exception as error:
        result['passed']=False
        result["error"]=str(error) or type(error).__name__
    finally:
        retained=ROOT/("output/geothermal-barrier-review" if args.asset=='barrier-matrix' else "output/meshy/geothermal/native-review")/record["run_id"]
        images=[]
        for source in sorted((Path(record["scratch"])/"client/script-output/geothermal-visual").glob("*.png")):
            retained.mkdir(parents=True,exist_ok=True)
            target=retained/source.name
            shutil.copy2(source,target)
            images.append({"path":str(target),"sha256":hashlib.sha256(target.read_bytes()).hexdigest()})
        result["retained_captures"]=images
        write_json(evidence/"visual-result.json",result)
        runner.managed("finish",{"run_id":record["run_id"],"overall_status":"ok" if result["passed"] else "failed","result":result})
        print(json.dumps({key:result.get(key) for key in ("passed","run_id","scope","checks","error")}))
    if not result["passed"]:
        raise SystemExit(1)


if __name__=="__main__":
    main()
