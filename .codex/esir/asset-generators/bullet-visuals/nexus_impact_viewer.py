"""Build a portable impact viewer from new atlases and retained Original references."""
from pathlib import Path
import argparse
import base64
import json
import re
import subprocess
import vivid_revision as common


def build(root):
    target=root/'impact';out=target/'review';out.mkdir(parents=True,exist_ok=True)
    manifest=common.read(target/'packed/manifest.json')
    previous=common.read(common.OLD_IMPACT/'review/review-data.json')
    data=dict(previous,families=manifest['families'])
    embedded={}
    for family in data['families']:
        for sheet in family['sheets']:
            name='../packed/'+sheet['filename']
            embedded[name]='data:image/png;base64,'+base64.b64encode((target/'packed'/sheet['filename']).read_bytes()).decode()
        name='../reference/'+family['key']+'-original.png'
        source=common.OLD_IMPACT/'reference'/(family['key']+'-original.png')
        embedded[name]='data:image/png;base64,'+base64.b64encode(source.read_bytes()).decode()
    assert len(embedded)==99
    template=Path(__file__).resolve().parent.parent/'bullet-impacts/viewer.template.html'
    html=template.read_text(encoding='utf-8')
    # The interactive canvas is fully embedded. Historical contact-sheet links
    # and source paths belong to the older review and are not carried forward.
    html=re.sub(r'<details>.*?</details>','',html,flags=re.S)
    html=html.replace('__PILOT_DATA__',json.dumps(data))
    html=html.replace('const images=new Map();','const embedded='+json.dumps(embedded)+';\nconst images=new Map();')
    html=html.replace('image.src=src','image.src=embedded[src]')
    html=html.replace('<h1>Bullet impacts</h1>',
        '<h1>Bullet impacts / native arc revision</h1><p>Arc uses the newly verified native NeXus discharge. The other ten custom families retain their approved atlases.</p>')
    assert not re.search(r'__[A-Z_]+__',html)
    (out/'index.html').write_text(html,encoding='utf-8')
    common.write(out/'review-data.json',data)
    (out/'viewer-check.js').write_text(html.split('<script>')[1].split('</script>')[0],encoding='utf-8')
    subprocess.run(['node','--check',str(out/'viewer-check.js')],check=True)
    checked=subprocess.run(['node',str(template.with_name('check_viewer.cjs')),str(target),'--stdout-only'],
        check=True,text=True,capture_output=True)
    common.write(out/'node-viewer-check.json',json.loads(checked.stdout))
    common.write(out/'embedded-source-hashes.json',{
        key:__import__('hashlib').sha256(base64.b64decode(value.split(',',1)[1])).hexdigest()
        for key,value in embedded.items()})
    print(json.dumps({'viewer':str(out/'index.html'),'embedded_images':len(embedded),
        'native_factorio_validation':False,'browser_playback_reviewed':False}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,required=True)
    build(parser.parse_args().root.resolve())
