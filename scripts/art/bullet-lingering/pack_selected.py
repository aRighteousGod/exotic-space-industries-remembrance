"""Pack the selected NeXus art and build both review-page entry points."""
import argparse
import copy
import json
import math
from pathlib import Path
import shutil

import numpy as np
from PIL import Image
from build_variant_review import biter_sheet, inline, pack_role
from pack import sha
from render_quality import PROFILES
from review import BASE, GRAPHICS, cell, load
from selected_art import PERIOD, RELEASE
import reaction_art
import discharge_art
from variant_art import STATUS

HERE=Path(__file__).resolve().parent
REACTION_COPY={
    "hexafluoride":("Burning acid","Two yellow-green pits glisten on the shell. Amber flame flickers above their rims as liquid runs down and a thin veil lifts away."),
    "compound":("Spalling plate","Watch the silver edge buckle. Two chips tumble away from it while the bright fracture travels on with the target."),
    "neutron":("Cloud-chamber tracks","A pinprick fades on the shell. A long condensation track develops first, then a shorter spur. Both hang over the terrain and evaporate from their tips."),
    "morphium":("Crawling graft","Follow the small outer knot. It pulls a violet strand inward while the two larger pads hold their place, then reaches out again.")}
KINETIC_COPY={
    "compound":("Shivering cyan plate","Watch the petrol-blue plate shiver around its root. Its cyan bevel catches the light as two chips and a spray of fine turquoise filings come off."),
    "neutron":("Cloud-chamber variations","The first trace rakes right. The next doubles back into a dogleg with a late spur. The last opens into a fan and flashes a short, separate echo."),
    "morphium":("Graft in motion","A violet finger hooks inward, two pads spread across the shell, then the left pad crawls under the middle knot. A pale glint follows the pull.")}
CUES={"neutron":[("Raking pair",28),("Dogleg",77),("Fan and echo",124)],
      "morphium":[("Hook",23),("Spread",71),("Crawl",119)]}
TEAL_COPY={"hexafluoride":("Rolling teal folds","Watch the dark foot on the shell. A hooked lip rolls sideways, a second fold parts into two curling puffs, then a broad sheet lifts into a thin veil.")}
TEAL_CUES={"hexafluoride":[("Sideways roll",35),("Split puffs",129),("Peeling veil",206)]}
TITLES={"arc":"Plasma filaments","oxyfluoride":"Shell fire","hexafluoride":"Peeling vapor fold",
        "compound":"Opposed shear","neutron":"Delayed scintillation","morphium":"Tear and mend"}
DESCRIPTIONS={
    "arc":"Follow the white leader. Fine violet tips split from a bend, walk apart and vanish as the next contact lights.",
    "oxyfluoride":"Orange tongues share a low ember bed. A charcoal puff lifts from the flame and spreads as the shell turns away.",
    "hexafluoride":"A pale hook rolls over darker teal gas. Track its lip as the moving shell opens a gap beneath it.",
    "compound":"Silver highlights travel in opposite directions along the two filing beds. The diagonal between the beds stays dark.",
    "neutron":"A recoil flashes on the shell. Three blue-white points then light one at a time along a straight track fixed to the terrain.",
    "morphium":"Watch the lower violet lip. A curl peels out of it, leaves a notch, and drifts clear as the fibers close the tear."}

def opening_glint(path,out,count):
    # Standard briefly catches the hot/high-value faces of the same simulation.
    # The underlying shell motion and all emission timing also work in Lean.
    accent=Image.new("RGBA",(1536,128*math.ceil(count/12)))
    for t in range(min(17,count)):
        frame=np.array(cell(path,128,128,12,t))
        rgb=frame[:,:,:3].astype(float)/255
        bright=rgb.max(axis=2)
        gate=np.clip((bright-.44)/.54,0,1)
        frame[:,:,3]=np.rint(frame[:,:,3]*gate*.38*math.sin(math.pi*(t+1)/18)**2).astype("uint8")
        frame[:,:,:3]=np.rint(255*np.minimum(1,rgb+.19*gate[:,:,None])).astype("uint8")
        accent.paste(Image.fromarray(frame),((t%12)*128,(t//12)*128))
    accent.save(out)

def pack_reactions(study,model,quality,batch="material-r2"):
    revision=study/batch
    batches={
        "material-r2":(reaction_art.PERIOD,reaction_art.ALLOCATION,
                       {k:[v] for k,v in reaction_art.RELEASE.items()},REACTION_COPY,{}),
        "kinetic-r3":(reaction_art.KINETIC_PERIOD,reaction_art.KINETIC_ALLOCATION,
                      reaction_art.KINETIC_RELEASES,KINETIC_COPY,CUES),
          "teal-folds-r4":(reaction_art.TEAL_PERIOD,reaction_art.TEAL_ALLOCATION,
                           reaction_art.TEAL_RELEASES,TEAL_COPY,TEAL_CUES),
          "compound-discharge":({"compound":72},{"compound":2048},{"compound":[(18,41,72)]},
              {"compound":("Contact discharge","Twin cyan contacts charge toward the tip of the metal plate. A white snap ejects a packet of sparks, leaving a dark gap as the plate recoils.")},
              {"compound":[("Charge",10),("Contact",18),("Detached sparks",27)]}),
          "compound-spark-showers":({"compound":72},{"compound":7168},{"compound":[(7,23,72),(23,27,72),(49,23,72)]},
              {"compound":("Pulsed spark showers","The contacts fire a quick forward shower, a backhand spray and a wide final burst. Fast white streaks break away from the shorter cyan embers.")},
              {"compound":[("Forward shower",13),("Reverse spray",30),("Full discharge",56)]}),
          "compound-wave-crests":({"compound":72},{"compound":7168},{"compound":[(7,23,72),(23,27,72),(49,23,72)]},
              {"compound":("Travelling spark crests","A smaller petrol-blue plate throws three curling fans. Yellow crests run through the cyan streaks as each fan expands.")},
              {"compound":[("First crest",14),("Reverse crest",31),("Wide crest",57)]}),
          "compound-full-cycle":(discharge_art.PERIOD,discharge_art.ALLOCATION,discharge_art.RELEASES,
              {"compound":("Four-second discharge","Eleven waves alternate between tight blue rakes, gold curls and broad amber fans. The final spray cools before the plate charges again.")},
              {"compound":[("First crest",14),("Short rake",79),("Amber fold",99),("Wide fan",189),("Final wave",225)]})}
    periods,allocations,releases,copy_by_family,cues=batches["compound-full-cycle" if batch=="compound-open-sparks" else batch]
    pages=revision/"pages"
    out=revision/"packed"
    out.mkdir(exist_ok=True)
    job=json.loads((revision/"native/simulation/job.json").read_text())
    assert job["state"]=="complete" and job["resources_restored"]
    receipt={}
    sheets=[]
    for key,period in periods.items():
        previous=dict(model["families"][key])
        previous.pop("previous",None)
        old_packets = previous.get("releases", [previous["release"]] if previous.get("release") else [])
        for role in ("primary","accent","free",*(f"free{i}" for i in range(2,len(old_packets)+1))):
            image=model["images"].pop(f"{key}-{role}",None)
            if image: model["images"][f"previous-{key}-{role}"]=image
            else: model["images"].pop(f"previous-{key}-{role}",None)
        title,description=copy_by_family[key]
        if batch=="compound-open-sparks":
            title="Single contact plate"
            description="The dark plate follows the target. Long sparks leave the tips and finish their curls in the air behind it."
        row=dict(title=title,description=description,previous=previous,
                 period=period,accent=previous["accent"],duration=previous["duration"])
        render=json.loads((pages/(key+".json")).read_text())
        profile=PROFILES[quality]
        assert (render["samples"],render["min_samples"],render["tile"],render["quality"])==(
            profile["samples"],profile["min_samples"],128*profile["supersampling"],quality)
        assert render["particles"]==allocations[key]
        assert sha(revision/"native"/(key+".npy"))==render["native_sha256"]
        if batch=="teal-folds-r4":
            assert render["underlying_eddy_sha256"]==sha(study/"native-selected/hexafluoride.npy")
            assert render["retained_eddy_particles"]==384
            poses=np.load(revision/"native/hexafluoride.npy")
            assert poses.shape==(period+1,allocations[key],3)
            assert (revision/"native/field.glsl").read_text()==(HERE/"teal-folds.glsl").read_text()
            steps=[]
            for i,(handoff,life,_) in enumerate(releases[key]):
                ids=np.arange(768,2048)
                if i in (1,2): ids=ids[ids%2==(1 if i==1 else 0)]
                xy=poses[handoff,ids,:2]-poses[handoff-1,ids,:2]
                steps.append(round(float((np.linalg.norm(xy,axis=1)*80/2.65).max()),3))
                assert steps[-1]<3 and poses[handoff+life-1,ids,2].max()<.003
            render["max_handoff_step_game_px"]=steps
        roles={"attached":period}
        packets=releases.get(key,[])
        if packets:
            row["release"]=packets[0]
            row["releases"]=packets
        if key in cues: row["cues"]=cues[key]
        for i,(_,life,_) in enumerate(packets,1):
            roles["free" if i==1 else f"free{i}"]=life
        assert roles==render["roles"]
        packed={}
        for role,length in roles.items():
            size=render.get("release_size",128) if role.startswith("free") else 128
            packed[role]=pack_role(pages,out,key,quality,role,length,tile=size*profile["supersampling"],cell_size=size)
        primary=out/(key+"-primary.png")
        accent=out/(key+"-accent.png")
        shutil.copyfile(out/packed["attached"]["sheet"],primary)
        opening_glint(primary,accent,row["accent"])
        family_sheets={"primary":primary,"accent":accent}
        for i in range(1,len(packets)+1):
            role="free" if i==1 else f"free{i}"
            free=out/f"{key}-release-{i}.png"
            shutil.copyfile(out/packed[role]["sheet"],free)
            family_sheets[role]=free
        for role,path in family_sheets.items():
            with Image.open(path) as sheet: model["images"][key+"-"+role]=inline(sheet)
            sheets.append(path)
        receipt[key]={"roles":packed,"render":render,"sheets":{p.name:sha(p) for p in family_sheets.values()}}
        model["families"][key]=row
    (out/"manifest.json").write_text(json.dumps({"native":job["backend"],"fps":60,"families":receipt,
        "release_handoff_lifetime_period":releases},indent=2))
    return sheets

def build(root,promote=False,quality="final"):
    study=root/"selected-motion"
    kinetic=(study/"kinetic-r3/native/periods.json").exists()
    teal=(study/"teal-folds-r4/native/periods.json").exists()
    waves=(study/"compound-open-sparks/pages/compound.json").is_file()
    if promote and not (kinetic and teal and waves):
        raise ValueError("Current game artwork requires the kinetic, teal-fold and Compound wave bakes.")
    out=study/"packed"
    out.mkdir(exist_ok=True)
    review=study/"review"
    review.mkdir(exist_ok=True)
    job=json.loads((study/"native-selected/simulation/job.json").read_text())
    assert job["state"]=="complete" and job["resources_restored"]
    detail_source=study/"native-detail"
    if detail_source.exists():
        detail_job=json.loads((detail_source/"simulation/job.json").read_text())
        assert detail_job["state"]=="complete" and detail_job["resources_restored"]
    model={"families":{},"images":{}}
    receipt={}
    ship=[]
    for key,period in PERIOD.items():
        detail=detail_source.exists() and key in ("arc","oxyfluoride","compound")
        pages=study/("pages-detail" if detail else "pages")
        render=json.loads((pages/(key+".json")).read_text())
        profile=PROFILES[quality]
        assert render["quality"]==quality and render["samples"]==profile["samples"]
        assert render["min_samples"]==profile["min_samples"] and render["particles"]==1024
        assert render["tile"]==128*profile["supersampling"]
        native=study/render.get("native_cache","native-selected")/(key+".npy")
        assert sha(native)==render["native_sha256"]
        roles={}
        for role,length in render["roles"].items():
            roles[role]=pack_role(pages,out,key,quality,role,length,intermittent=key=="arc",tile=render["tile"])
        primary=out/(key+"-primary.png")
        accent=out/(key+"-accent.png")
        attached=out/roles["attached"]["sheet"]
        count=json.loads((root/"packed"/(key+"-accent.json")).read_text())["frames"]
        if key=="arc":
            approved=root/"november-arc-1024/packed/arc-primary.png"
            expected=json.loads(approved.with_suffix(".json").read_text())
            assert sha(approved)==expected["sha256"] and expected["frames"]==48
            with Image.open(approved) as old,Image.open(attached) as trace:
                Image.alpha_composite(trace,old).save(primary)
                model["images"]["approved"]=inline(old)
            shutil.copyfile(root/"packed/arc-accent.png",accent)
            ship.extend((approved,accent))
        else:
            shutil.copyfile(attached,primary)
            opening_glint(primary,accent,count)
            ship.extend((primary,accent))
        row=dict(title=TITLES[key],description=DESCRIPTIONS[key],period=period,accent=count,duration=STATUS[key])
        for role,path in (("primary",primary),("accent",accent)):
            with Image.open(path) as sheet: model["images"][key+"-"+role]=inline(sheet)
        if key in RELEASE:
            row["release"]=RELEASE[key]
            source=out/roles["free"]["sheet"]
            free=out/(key+"-release-1.png")
            shutil.copyfile(source,free)
            ship.append(free)
            with Image.open(free) as sheet: model["images"][key+"-free"]=inline(sheet)
            h,_,_=RELEASE[key]
            if key in ("hexafluoride","morphium"):
                poses=np.load(native)
                before,after=poses[h-1,640:],poses[h,640:]
                visible=(before[:,2]>.06)&(after[:,2]>.06)
                assert visible.any()
                step=np.linalg.norm(after[visible,:2]-before[visible,:2],axis=1)*80/2.65
                assert step.max()<3
                row["largest_handoff_step_px"]=round(float(step.max()),3)
        model["families"][key]=row
        receipt[key]={"roles":roles,"render":render,"primary":sha(primary),"accent":sha(accent)}
    revised=(study/"material-r2/native/periods.json").exists()
    if revised:
        ship=[path for path in ship if path.name.split("-")[0] not in reaction_art.PERIOD]
        ship.extend(pack_reactions(study,model,quality))
    if kinetic:
        assert revised
        archive={"families":copy.deepcopy(model["families"]),"images":dict(model["images"])}
        model["hasArchive"]=True
        # Reinstate the accepted fold byte-for-byte. The dropdown still shows
        # the displaced burning-acid version at the same tick.
        row=model["families"]["hexafluoride"]
        original_fold=row.pop("previous")
        original_fold["previous"]=row
        model["families"]["hexafluoride"]=original_fold
        for role in ("primary","accent","free"):
            current="hexafluoride-"+role
            old="previous-"+current
            model["images"][current],model["images"][old]=model["images"][old],model["images"][current]
        ship=[path for path in ship if path.name.split("-")[0] not in reaction_art.PERIOD]
        ship.extend(out/name for name in ("hexafluoride-primary.png","hexafluoride-accent.png","hexafluoride-release-1.png"))
        ship.extend(pack_reactions(study,model,quality,"kinetic-r3"))
    if teal:
        assert kinetic
        ship=[path for path in ship if not path.name.startswith("hexafluoride-")]
        ship.extend(pack_reactions(study,model,quality,"teal-folds-r4"))
        model["families"]["hexafluoride"]["compareAlongside"]=True
        model["studyTicks"]=reaction_art.TEAL_PERIOD["hexafluoride"]
    if (study/"compound-discharge/pages/compound.json").is_file():
        ship=[path for path in ship if not path.name.startswith("compound-")]
        ship.extend(pack_reactions(study,model,quality,"compound-discharge"))
        model["families"]["compound"]["compareAlongside"]=True
    for batch in ("compound-spark-showers","compound-wave-crests","compound-full-cycle","compound-open-sparks"):
        if (study/batch/"pages/compound.json").is_file():
            ship=[path for path in ship if not path.name.startswith("compound-")]
            ship.extend(pack_reactions(study,model,quality,batch))
            model["families"]["compound"]["compareAlongside"]=True
    for material in ("sand","grass"):
        texture=load(BASE/f"graphics/terrain/{material}-1.png")
        model["images"][material]=inline(texture.crop((0,320,512,576)).resize((256,128),Image.Resampling.LANCZOS))
    model["images"]["biter"]=inline(biter_sheet())
    html=(HERE/"selected_review.html").read_text(encoding="utf8")
    assert html.count("__SELECTED_MOTION__")==1
    if kinetic:
        for name in ("sand","grass","biter"): archive["images"][name]=model["images"][name]
        (review/"material-reactions.html").write_text(
            html.replace("__SELECTED_MOTION__",json.dumps(archive,separators=(",",":"))),encoding="utf8")
    html=html.replace("__SELECTED_MOTION__",json.dumps(model,separators=(",",":")))
    (review/"index.html").write_text(html,encoding="utf8")
    previous=root/"november-arc-1024/review/index.html"
    previous.write_text(html,encoding="utf8")
    if promote:
        target=GRAPHICS/"bullet-lingering"
        for path in ship:
            destination=target/path.name
            if not destination.exists() or sha(path)!=sha(destination):
                shutil.copyfile(path,destination)
        assert all(sha(path)==sha(target/path.name) for path in ship)
        if revised:
            retired=target/"morphium-release-1.png"
            if retired.exists():
                assert sha(retired)==sha(out/retired.name), "Unrecognized Morphium sheet"
                retired.unlink()
    (out/"manifest.json").write_text(json.dumps({"native":job["backend"],"fps":60,"families":receipt,
        "release_handoff_lifetime_period":RELEASE,"promoted":promote and not revised,
        "revision_manifest":"../teal-folds-r4/packed/manifest.json" if teal else "../kinetic-r3/packed/manifest.json" if kinetic else "../material-r2/packed/manifest.json" if revised else None,
        "selected_arc_sha256":sha(approved)},indent=2))
    print(review/"index.html",len(html),"bytes;",len(ship),"selected production sheets",flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("--promote",action="store_true")
    parser.add_argument("--quality",choices=("final","ultra"),default="final")
    args=parser.parse_args()
    build(args.root.resolve(),args.promote,args.quality)
