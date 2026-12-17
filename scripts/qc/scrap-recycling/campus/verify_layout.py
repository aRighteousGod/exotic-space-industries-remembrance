"""Check actual generated belt successors, including native underground pairs."""
import json
from pathlib import Path
from router import VECTORS

ROOT=Path(__file__).resolve().parents[4]/'output/fulgora-scrap-campus'
plan=json.loads((ROOT/'layout.json').read_text())
tiles={}
for e in plan['entities']:
    if e['name'] in ('ei-neo-belt','ei-neo-underground-belt'):
        tiles[(int(e['x']),int(e['y']))]=e

successors={}
for point,e in tiles.items():
    dx,dy=VECTORS[e['direction']//4]
    if e.get('belt_to_ground_type')=='input':
        target=None
        for distance in range(1,19):
            other=(point[0]+dx*distance,point[1]+dy*distance)
            b=tiles.get(other,{})
            if b.get('name')=='ei-neo-underground-belt' and b['direction']==e['direction']:
                if b.get('belt_to_ground_type')=='output':target=other
                break
        assert target,('Unpaired underground',point,e)
    else:
        target=(point[0]+dx,point[1]+dy)
        other=tiles.get(target,{})
        assert other.get('belt_to_ground_type')!='output',('Surface belt enters an underground exit',point,e,other)
    successors[point]=target

failures=[]
for route in plan['connections']:
    if route['kind']!='item':continue
    point=tuple(route['start']);end=tuple(route['end']);seen=set()
    while point!=end and point in successors and point not in seen:
        seen.add(point);point=successors[point]
    if point!=end:failures.append(dict(route=route,stopped=point,entity=tiles.get(point)))
(ROOT/'transport-check.json').write_text(json.dumps({'routes':len(plan['connections']),'failures':failures},indent=2))
assert not failures,(len(failures),failures[:3])
print('All generated belt route successors connect, including underground pairing.')

# Model the surface-facing side of underground pipes and both pump ports.
# Checking actual native geometry catches crossed fluids and reversed pumps.
fluid={};ports={};links={};underground={}
for e in plan['entities']:
    name=e['name'];p=(int(e['x']),int(e['y']));d=e['direction']//4
    if name not in ('pipe','pipe-to-ground','pump'):continue
    fluid[e['id']]=e;links[e['id']]=set()
    if name=='pipe':
        for direction in range(4):ports[(p,direction)]=(e['id'],'both')
    elif name=='pipe-to-ground':
        ports[(p,d)]=(e['id'],'both');underground[p]=e
    else:
        dx,dy=VECTORS[d]
        back=(int(e['x']-dx*.5),int(e['y']-dy*.5))
        front=(int(e['x']+dx*.5),int(e['y']+dy*.5))
        ports[(back,(d+2)%4)]=(e['id'],'in')
        ports[(front,d)]=(e['id'],'out')
for (p,d),(ident,flow) in ports.items():
    dx,dy=VECTORS[d]
    other=ports.get(((p[0]+dx,p[1]+dy),(d+2)%4))
    if other:
        assert fluid[ident].get('net')==fluid[other[0]].get('net'),('Mixed fluids',fluid[ident],fluid[other[0]])
        if flow!='in' and other[1]!='out':links[ident].add(other[0])
for p,e in underground.items():
    d=e['direction']//4;dx,dy=VECTORS[(d+2)%4];target=None
    for distance in range(1,11):
        b=underground.get((p[0]+dx*distance,p[1]+dy*distance))
        if b and b['direction']//4==(d+2)%4:target=b;break
    assert target,('Unpaired underground pipe',e)
    assert target.get('net')==e.get('net'),('Underground fluid crossed',e,target)
    links[e['id']].add(target['id'])
pipe_at={(int(e['x']),int(e['y'])):e['id'] for e in fluid.values() if e['name']!='pump'}
for route in plan['connections']:
    if route['kind']!='fluid':continue
    start=pipe_at[tuple(route['start'])];end=pipe_at[tuple(route['end'])]
    pending=[start];seen={start}
    while pending and end not in seen:
        at=pending.pop()
        for other in links[at]-seen:seen.add(other);pending.append(other)
    assert end in seen,('Disconnected fluid route',route)
print('All fluid routes connect with correct pump direction and no crossed fluid identities.')
