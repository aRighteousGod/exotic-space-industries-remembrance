"""Build native review players from explicitly retained managed PNG evidence."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import shutil
import zipfile
from PIL import Image,ImageDraw

def build(run,destination):
    destination.mkdir(parents=True,exist_ok=True)
    archive=zipfile.ZipFile(run/'evidence.zip')
    names=archive.namelist()
    retained={Path(e['path']).name:e for e in json.loads((run/'evidence-index.json').read_text())['external_evidence']}
    def original(row):
        entry=retained[Path(row['path']).name];path=Path(entry['path'])
        assert hashlib.sha256(path.read_bytes()).hexdigest()==entry['sha256'],str(path)
        return path
    name=next(n for n in names if n.endswith('/script-output/bullet-review-manifest.json'))
    manifest=json.loads(archive.read(name));(destination/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    groups={}
    for row in manifest['frames']:
        if row.get('overview'):
            label='overview-'+('day-' if row['day'] else 'night-')+str(row['bearing'])+'.png'
            shutil.copy2(original(row),destination/label)
            continue
        groups.setdefault((row['family'],row['day'],row['bearing']),[]).append(row)
    first={}
    for (family,day,bearing),rows in groups.items():
        frames=[]
        for row in sorted(rows,key=lambda x:x['frame']):
            path=original(row)
            frames.append(Image.open(path).convert('RGB'))
        label=family+('-day-' if day else '-night-')+str(bearing)
        frames[0].save(destination/(label+'.webp'),save_all=True,append_images=frames[1:],duration=33,loop=0,lossless=True)
        frames[0].save(destination/(label+'-slow.webp'),save_all=True,append_images=frames[1:],duration=133,loop=0,lossless=True)
        if bearing==0:first[(family,day)]=frames[4]
    families=list(dict.fromkeys(row['family'] for row in manifest['frames'] if not row.get('overview')))
    html='''<!doctype html><meta charset="utf-8"><title>ESIR native bullet review</title><style>body{background:#181c20;color:#eee;font:16px system-ui;max-width:1400px;margin:40px auto}select,button{font:inherit;margin:8px;padding:8px}img{width:640px;max-width:100%}article{display:inline-block;width:660px;vertical-align:top;margin:10px}</style><h1>Native Factorio 2.1.24 firing review</h1><p>Actual game captures. Each sample has eight frames, captured every two ticks. The loop resets after the short firing sample. No images were used to fabricate a moving projectile.</p><label>Bearing <select id="bearing">'''+''.join(f'<option>{i}</option>' for i in range(8))+'''</select></label><label>Lighting <select id="day"><option value="day">Day</option><option value="night">Night</option></select></label><label>Playback <select id="speed"><option value="-slow">4× slower for inspection</option><option value="">Native timing</option></select></label>'''
    html+=''.join('<article><h2>'+f+'</h2><img data-family="'+f+'"></article>' for f in families)
    html+='<h2>Distant view, 0.35 zoom</h2><p>One original overview per bearing and lighting condition. The receivers are invisible passive test entities.</p><img id="overview" style="width:1600px;max-width:100%">'
    html+='''<script>function update(){document.querySelectorAll('img[data-family]').forEach(i=>i.src=i.dataset.family+'-'+day.value+'-'+bearing.value+speed.value+'.webp');overview.src='overview-'+day.value+'-'+bearing.value+'.png'}document.querySelectorAll('select').forEach(e=>e.onchange=update);update()</script>'''
    (destination/'index.html').write_text(html,encoding='utf-8')
    contact=Image.new('RGB',(1280,len(families)*240),(20,25,28))
    for i,f in enumerate(families):
        for j,day in enumerate((True,False)):
            # Keep native pixel scale: crop the shot corridor for this horizontal bearing.
            frame=first[(f,day)].crop((0,120,640,360));contact.paste(frame,(j*640,i*240))
        ImageDraw.Draw(contact).text((8,i*240+8),f+' / day and night / 1x pixels',fill='white')
    contact.save(destination/'contact.png')
    print(json.dumps({'run_id':manifest['run_id'],'groups':len(groups),'destination':str(destination)}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    build(Path(a.run),Path(a.output))
