"""Generate a spacious nine-district campus using ordinary native entities."""
from __future__ import annotations
from collections import defaultdict
import json
import math
from pathlib import Path

from manifest import build, expected
from router import Layout, VECTORS

ROOT = Path(__file__).resolve().parents[4]
HERE = ROOT / 'output/fulgora-scrap-campus'


class Campus:
    def __init__(self, prototypes, coverage, fluid_groups):
        self.p = prototypes
        self.coverage = coverage
        self.fluid_groups = fluid_groups
        self.layout = Layout()
        self.ports = defaultdict(lambda: dict(sources=[], consumers=[]))
        self.cells = []
        self.districts = []
        self.buffers = []
        self.pending = []
        self.used = defaultdict(int)

    def port(self, net, name, kind, role, x, y, cell=None):
        row = dict(net=net, name=name, kind=kind, x=x, y=y, cell=cell)
        if kind == 'item':
            for dx in [-1,0,1]:
                self.layout.add('ei-neo-belt',x+dx,y,1,transport=kind,net=net)
                self.layout.port_guards[(x+dx,y,1,kind)]=net
            for dx in range(-2,3):
                for dy in range(-1,2):self.layout.reserved[(x+dx,y+dy)]=(kind,net,x,y)
        else:
            for dx in [-1,0,1]:self.layout.add('pipe',x+dx,y,transport=kind,net=net)
            self.layout.add('pipe',x,y+1,transport=kind,net=net)
            for dx in range(-13,14):
                for dy in range(-2,3):self.layout.reserved[(x+dx,y+dy)]=(kind,net,x,y)
        self.ports[(kind,net)][role].append(row)
        self.layout.label('[%s=%s]  %s'%(kind,name,'OUT' if role=='sources' else 'IN'),x-2,y-3,scale=.55)
        return row

    def position(self, district):
        i = self.used[district]
        self.used[district] += 1
        # Nine districts in reading order; eight machine bays per row.
        x0 = ((district-1)%3) * 800
        y0 = ((district-1)//3) * 900
        return x0 + 50 + (i%8)*94, y0 + 70 + (i//8)*86

    def cell(self, node, copy):
        L = self.layout
        cx,cy = self.position(node['district'])
        if node.get('power_demo'):
            cx=2450 if node['id']=='power-boiler' else 2500
            cy=2150
        p = self.p['entities'][node['machine']]
        box = p['selection_box']
        w = round(box['right_bottom']['x'] - box['left_top']['x'])
        h = round(box['right_bottom']['y'] - box['left_top']['y'])
        left,top = cx-w//2,cy-h//2
        machine = L.add(node['machine'],left,top,width=w,height=h,
                        recipe=node.get('recipe'),role='machine',cell=len(self.cells)+1,
                        modules=p.get('module_inventory_size',0) or 0)
        cell = dict(id=len(self.cells)+1,group=node['id'],recipe=node.get('recipe'),district=node['district'],
                    entity=machine['id'],x=cx,y=cy,rate=node['rate']/node['count'],
                    inputs=[],outputs=[],taps=[],fluid_ports=[])
        cell['power_demo']=node.get('power_demo',False)
        self.cells.append(cell)
        attachments=[]
        for role, ingredients in [('input',[i for i in node['ingredients'] if i['type']=='fluid']),
                                  ('output',[i for i in node['products'] if i['type']=='fluid'])]:
            groups=self.fluid_groups[node['id']][role]
            by_index={b['index']:b for b in p.get('fluidboxes',[])}
            boxes=[by_index[group[0]] for group in groups]
            assert len(boxes)>=len(ingredients),(node['id'],role,len(boxes),len(ingredients))
            for i,ingredient in enumerate(ingredients):
                b=boxes[i];con=b['pipe_connections'][0];pos=con['positions'][0];d=con['direction']//4
                dx,dy=VECTORS[d]
                point=(round(machine['x']+pos['x']+dx-.5),round(machine['y']+pos['y']+dy-.5))
                L.add('pipe',*point,transport='fluid',net=ingredient['net'])
                attachments.append((role,i,ingredient,b,point,d))
        L.label((str(node['district'])+'.'+str(self.used[node['district']]))+'  '+node['id']+(f' [{copy+1}/{node["count"]}]' if node['count']>1 else ''),
                cx-29,cy-34,node['district'],.65)
        L.label('[entity='+node['machine']+']  '+('%.2f crafts/min'%(cell['rate']*60)),cx-29,cy-31,node['district'],.6)
        # Input stock is a real chest. Physical intake arms are gated against
        # its observed contents; no script copies ingredients into this buffer.
        item_inputs = [i for i in node['ingredients'] if i['type']=='item']
        if item_inputs:
            iy=next(y for y in sorted(range(top,top+h),key=lambda y:abs(y-cy)) if (left+w,y) not in L.occupied and (left+w+1,y) not in L.occupied)
            chest = L.add('steel-chest',left+w+1,iy,role='input-buffer',cell=cell['id'])
            cell['input_chest'] = chest['id']
            L.add('bulk-inserter',left+w,iy,1,role='machine-input',cell=cell['id'])
            intake = L.add('bulk-inserter',left+w+1,iy-1,0,role='buffer-input',cell=cell['id'])
            starts=[]
            for i,ingredient in enumerate(item_inputs):
                px=cx-24+i*6; py=cy-24
                self.port(ingredient['net'],ingredient['name'],'item','consumers',px,py,cell['id'])
                tap=L.add('bulk-inserter',px,py+1,0,filter=ingredient['name'],role='intake-tap',cell=cell['id'])
                stack=self.p['items'][ingredient['name']]['stack_size']
                target=max(2*stack,min(20*ingredient['amount'],4*stack))
                cell['taps'].append(dict(entity=tap['id'],name=ingredient['name'],target=target))
                cell['inputs'].append(dict(name=ingredient['name'],target=target,net=ingredient['net']))
                starts.append((px,py+2))
            # Native side-loading merges the ingredient feeds into the stock
            # chest, which has reserved headroom for every ingredient identity.
            end=(left+w+1,iy-2)
            trunk=(max(cx+18,starts[-1][0]+3),cy-22)
            for i,start in enumerate(starts):
                dest=starts[i+1] if i+1<len(starts) else trunk
                L.route(start,dest,net='local-input-'+str(cell['id']),start_dir=1,end_dir=1)
            L.route(trunk,end,net='local-input-'+str(cell['id']),start_dir=1,end_dir=2)

        products=[p for p in node['products'] if p['type']=='item']
        if products:
            # An explicit splitter filter for every result keeps random secondary
            # finds from lodging at a dead end or entering another material lane.
            sy=cy+13; sx=cx-26
            for i,product in enumerate(products):
                x=sx+i*6
                splitter=L.add('ei-neo-splitter',x,sy,1,width=1,height=2,
                    splitter_filter=product['name'],splitter_output_priority='right',transport='item',net='sort-'+str(cell['id']))
                if i:
                    L.route((x-5,sy),(x-1,sy),net='sort-'+str(cell['id']),start_dir=1,end_dir=1)
                core=(x+1,sy+6)
                self.port(product['net'],product['name'],'item','sources',*core,cell['id'])
                L.route((x+1,sy+1),(core[0],core[1]-1),net=product['net'],start_dir=1,end_dir=2)
                cell['outputs'].append(dict(name=product['name'],net=product['net']))
            # Capture the recycler's native drop target; other crafting machines
            # use an ordinary output inserter on their southern edge.
            drop=p.get('vector_to_place_result')
            if drop:
                start=(math.floor(machine['x']+drop[0]),math.floor(machine['y']+drop[1]))
            else:
                ix=next(x for x in range(left,left+w) if (x,top+h) not in L.occupied)
                L.add('bulk-inserter',ix,top+h,0,role='machine-output',cell=cell['id'])
                start=(ix,top+h+1)
            L.route(start,(sx-1,sy),net='sort-'+str(cell['id']),end_dir=1)

        # Each fluid is assigned to the matching native storage in recipe order.
        for role,i,ingredient,b,attachment,d in attachments:
                # Fluid terminals sit beside the body, keeping the item sorting
                # row and its lower logistics corridor unobstructed.
            px=cx-34 if role=='input' else cx+33
            py=cy-10+i*6
            core=self.port(ingredient['net'],ingredient['name'],'fluid',
                'consumers' if role=='input' else 'sources',px,py,cell['id'])
            cell['fluid_ports'].append(dict(name=ingredient['name'],net=ingredient['net'],storage=b['index'],role=role))
            self.pending.append((attachment,(px,py+1),'fluid',ingredient['net'],d,0))
        # Beacon footprints are reserved before global routing. Ordinary speed
        # modules preserve the output identities and existing quality rules.
        if machine['modules']:
            for bx,by in [(left-4,top-4),(left+w+1,top-5),(left-4,top+h+2),(left+w+3,top+h+2)]:
                if all((bx+i,by+j) not in L.occupied for i in range(3) for j in range(3)):
                    L.add('beacon',bx,by,width=3,height=3,modules=2,role='beacon',cell=cell['id'])
        return cell

    def build_cells(self):
        for i,name in enumerate(self.coverage['districts'],1):
            x=((i-1)%3)*800; y=((i-1)//3)*900
            self.districts.append(dict(id=i,name=name,x=x+20,y=y+15))
            self.layout.label(str(i)+' / '+name,x+10,y+5,i,2)
        for node in self.coverage['nodes']:
            for copy in range(node['count']):
                self.cell(node,copy)
        for a,b,kind,net,sd,ed in self.pending:
            self.layout.route(a,b,kind,net,sd,ed)

    def material_source(self, name, x, y):
        L=self.layout
        chest=L.add('infinity-chest',x,y,infinity_source=name,role='import' if name!='scrap' else 'scrap-source')
        L.add('ei-neo-loader',x+1,y,1,role='source-output',loader_type='output')
        self.port(name,name,'item','sources',x+5,y+5)
        L.route((x+2,y),(x+5,y+4),net=name,start_dir=1,end_dir=2)
        L.label(('INFINITY SCRAP' if name=='scrap' else 'IMPORT / '+name),x-4,y-3,scale=.9)
        return chest

    def build_sources(self):
        self.material_source('scrap',20,30)
        for i,name in enumerate(self.coverage['imports']):
            self.material_source(name,1630+i*12,1840)
        # Oil is pumped from an actual Fulgoran ocean tile patch. The native
        # engine validates its placement and resulting fluid during construction.
        pump=self.layout.add('offshore-pump',1680,1810,0,width=1,height=2,role='oil-source')
        self.port('heavy-oil','heavy-oil','fluid','sources',1700,1815)
        self.pending.append(((1680,1812),(1700,1816),'fluid','heavy-oil',2,0))
        self.layout.add('lightning-collector',2698,2148,width=4,height=4,role='lightning-demo')
        for dx in range(-12,13,4):
            for dy in [-10,10]:self.layout.add('accumulator',2700+dx,2150+dy,width=2,height=2,role='lightning-demo')
        self.layout.label('9 / POWER EXHIBITS: RECOVERED FUEL + LIGHTNING',2440,2120,9,1.1)

    def terminal(self, kind, net, index, position):
        L=self.layout;name=net.split('@')[0]
        x,y=position
        # Place after the final consumer, with local stock visibly preceding the
        # overflow export. Nothing is removed before it reaches this endpoint.
        while any((x+dx,y+dy) in L.occupied for dx in range(-3,6) for dy in range(-3,8)):
            x+=12
        if kind=='item':
            self.port(net,name,kind,'consumers',x,y)['endpoint']=True
            tap=L.add('bulk-inserter',x,y+1,0,filter=name,role='endpoint-input')
            stock=L.add('steel-chest',x,y+2,role='endpoint',net=net)
            arm=L.add('bulk-inserter',x,y+3,0,filter=name,role='export-arm')
            sink=L.add('infinity-chest',x,y+4,void=True,role='export',net=net)
            target=2*self.p['items'][name]['stack_size']
            if name=='holmium-ore':target=200
            protect=name.startswith('ei-holmium-') or any(n.get('recipe','')==name+'-recycling' for n in self.coverage['nodes'])
            self.buffers.append(dict(kind=kind,net=net,name=name,entity=stock['id'],export=arm['id'],target=target,protect=protect))
        else:
            tank=L.add('storage-tank',x,y,width=3,height=3,role='endpoint',net=net,transport='fluid')
            # Storage-tank has corner connections; the engine survey validates
            # these endpoints when the finished layout is loaded.
            self.port(net,name,kind,'consumers',x-2,y)['endpoint']=True
            pump=L.add('pump',x+3,y+2,1,width=2,height=1,role='fluid-export-pump',net=net)
            sink=L.add('infinity-pipe',x+5,y+2,void_fluid=name,role='export',net=net)
            self.buffers.append(dict(kind=kind,net=net,name=name,entity=tank['id'],export=pump['id'],target=15000))
        L.label('[%s=%s] %s / STOCK + EXPORT'%(kind,name,name),x-3,y-3,scale=.7)

    @staticmethod
    def chain(points, origin=None):
        pending=list(points); result=[]
        current=origin or min(pending,key=lambda p:(p['y'],p['x']))
        while pending:
            nxt=min(pending,key=lambda p:abs(p['x']-current['x'])+abs(p['y']-current['y']))
            result.append(nxt);pending.remove(nxt);current=nxt
        return result

    def networks(self):
        L=self.layout
        for index,((kind,net),group) in enumerate(list(self.ports.items())):
            if not group['sources']:
                raise ValueError(('No physical source',kind,net))
            consumers=self.chain(group['consumers']) if group['consumers'] else []
            near=consumers[-1] if consumers else group['sources'][-1]
            self.terminal(kind,net,index,(near['x']+8,near['y']+20))
        # Long shared routes first; short local branches subsequently cross them
        # with native underground belts/pipes.
        jobs=[]
        for (kind,net),group in self.ports.items():
            sources=self.chain(group['sources'])
            # The infinity feed joins immediately before reception. Excavator
            # byproduct scrap returns upstream into that same native trunk.
            if net=='scrap':sources.reverse()
            consumers=self.chain([p for p in group['consumers'] if not p.get('endpoint')],sources[-1])
            consumers += [p for p in group['consumers'] if p.get('endpoint')]
            points=sources+consumers
            for a,b in zip(points,points[1:]):
                jobs.append((abs(a['x']-b['x'])+abs(a['y']-b['y']),kind,net,a,b))
        jobs.sort(reverse=True,key=lambda r:r[0])
        for index,(_,kind,net,a,b) in enumerate(jobs):
            if index%50==0:print('Routing',index,'/',len(jobs),kind,net,flush=True)
            if kind=='item':
                start=(a['x']+1,a['y']);end=(b['x']-1,b['y'])
                L.route(start,end,kind,net,1,1)
            else:
                L.route((a['x']+1,a['y']),(b['x']-1,b['y']),kind,net,1,1,pumped=True)

    def data(self):
        return dict(**self.layout.data(),cells=self.cells,districts=self.districts,buffers=self.buffers,
                    coverage=self.coverage,build_version=1)


def main():
    p=json.loads((HERE/'prototypes.json').read_text())
    coverage=build(p)
    (HERE/'coverage.json').write_text(json.dumps(coverage,indent=2),encoding='utf-8')
    campus=Campus(p,coverage,json.loads((HERE/'fluid-groups.json').read_text()))
    campus.build_cells()
    campus.build_sources()
    # Source pipe stubs were added after machine routing.
    for row in campus.pending[-1:]:campus.layout.route(row[0],row[1],row[2],row[3],row[4],row[5])
    campus.networks()
    (HERE/'layout.json').write_text(json.dumps(campus.data(),separators=(',',':')),encoding='utf-8')
    print('Built',len(campus.layout.entities),'entities')


if __name__=='__main__':main()
