"""Tile-exact native belt/pipe routing with bounded underground crossings.

Coordinates refer to tile centres before the final +0.5 translation. Routes
never share transport tiles across commodities. Underground reservations include
their hidden span, preventing accidental same-family pairing across crossings.
"""
from __future__ import annotations
import heapq
import itertools
import math

VECTORS = [(0, -1), (1, 0), (0, 1), (-1, 0)]


class Layout:
    def __init__(self):
        self.entities = []
        self.occupied = {}
        self.tunnels = {}
        self.reserved = {}
        self.port_guards = {}
        self.labels = []
        self.connections = []
        self.next_id = 1

    def add(self, name, x, y, direction=0, width=1, height=1, **props):
        ident = self.next_id
        self.next_id += 1
        tiles = [(x+i, y+j) for i in range(width) for j in range(height)]
        for p in tiles:
            if p in self.occupied:
                raise ValueError(('Overlap', name, p, self.occupied[p]))
        row = dict(id=ident, name=name, x=x+width/2, y=y+height/2, direction=direction*4, **props)
        self.entities.append(row)
        for p in tiles:
            self.occupied[p] = row
        return row

    def label(self, text, x, y, district=None, scale=.8, color=None):
        self.labels.append(dict(text=text, x=x, y=y, district=district, scale=scale, color=color))

    def free(self, x, y, kind, net=None):
        if (x,y) in getattr(self,'current_bans',set()):return False
        owner=self.reserved.get((x,y))
        if owner is not None and (owner[:2]!=(kind,net) or owner not in getattr(self,'active_reservations',set())):
            return False
        if owner is not None and owner==getattr(self,'branch_reservation',None) and (x!=owner[2] or y<owner[3]+1):
            return False
        limit=getattr(self,'item_limits',{}).get(owner)
        if limit=='exit' and x<owner[2]+1:return False
        if limit=='entry' and x>owner[2]-1:return False
        if limit=='branch' and (x!=owner[2] or y>=owner[3]):return False
        if (x, y) in self.occupied:
            return False
        if kind == 'fluid':
            for dx,dy in VECTORS:
                p = self.occupied.get((x+dx, y+dy))
                if p and p.get('transport') == 'fluid' and (x+dx,y+dy) not in getattr(self,'fluid_junctions',set()):
                    neighbor_owner=self.reserved.get((x+dx,y+dy))
                    if not (p.get('net')==net and neighbor_owner is not None and neighbor_owner in self.active_reservations):return False
        return True

    def path(self, start, end, kind, net, start_dir=None, end_dir=None, margin=64, bans=None):
        """Return cardinal steps and straight underground spans, with directions."""
        sx,sy = start; ex,ey = end
        self.current_bans=bans or set()
        self.fluid_junctions={start,end}
        self.active_reservations={self.reserved.get(start),self.reserved.get(end)}
        owner=self.reserved.get(end)
        self.branch_reservation=owner if kind=='fluid' and owner and end==(owner[2],owner[3]+1) else None
        self.item_limits={}
        for point,mode in [(start,'exit'),(end,'entry')]:
            owner=self.reserved.get(point)
            if owner:
                if kind=='fluid' and point==(owner[2],owner[3]+1):continue
                if kind=='item' and point==(owner[2],owner[3]-1):mode='branch'
                self.item_limits[owner]=mode
        bounds = (min(sx,ex)-margin, min(sy,ey)-margin, max(sx,ex)+margin, max(sy,ey)+margin)
        counter = itertools.count()
        initial_direction=start_dir
        if initial_direction is None and self.occupied.get(start,{}).get('name')==('pipe' if kind=='fluid' else 'ei-neo-belt'):
            initial_direction=self.occupied[start]['direction']//4
        initial = (sx, sy, initial_direction if initial_direction is not None else 4, False)
        queue = [(1.35*(abs(ex-sx)+abs(ey-sy)), next(counter), 0, initial)]
        costs = {initial: 0}
        parents = {}
        goal = None
        maximum = 10 if kind == 'fluid' else 16
        while queue:
            _,_,cost,state = heapq.heappop(queue)
            if cost != costs[state]:
                continue
            x,y,d,after_tunnel = state
            if (x,y) == end and (end_dir is None or d == end_dir):
                goal = state
                break
            directions = [start_dir] if state == initial and start_dir is not None else ([d] if after_tunnel else range(4))
            for nd in directions:
                if d != 4 and nd == (d+2)%4:
                    continue
                dx,dy = VECTORS[nd]
                # A span starts on the current tile. Only straight crossings are
                # eligible, so a belt cannot bend while entering underground.
                distances = [1]
                replace_stub = self.occupied.get((x,y),{}).get('name')==('pipe' if kind=='fluid' else 'ei-neo-belt')
                blocked_ahead = (x+dx,y+dy)!=end and not self.free(x+dx,y+dy,kind,net)
                if blocked_ahead and d in (nd,4) and (state != initial or (x,y) not in self.occupied or replace_stub) and not after_tunnel:
                    distances += range(2, maximum+1)
                for distance in distances:
                    xx,yy = x+dx*distance, y+dy*distance
                    if (x,y,xx,yy,nd,distance) in self.current_bans:continue
                    if (xx,yy)==end and end_dir is not None and nd!=end_dir:continue
                    if not (bounds[0] <= xx <= bounds[2] and bounds[1] <= yy <= bounds[3]):
                        continue
                    if (xx,yy) != end and not self.free(xx,yy,kind,net):
                        continue
                    if distance > 1:
                        replace_end = (xx,yy)==end and end_dir is not None and self.occupied.get(end,{}).get('name')==('pipe' if kind=='fluid' else 'ei-neo-belt')
                        if replace_end and kind=='item' and self.occupied[end]['direction']!=end_dir*4:replace_end=False
                        if ((xx,yy) in self.occupied or (xx,yy)==end) and not replace_end:
                            continue
                        span = [(x+dx*i,y+dy*i,nd%2,kind) for i in range(distance+1)]
                        if any(p in self.tunnels for p in span):
                            continue
                        if any(p in self.port_guards and self.port_guards[p]!=net for p in span):
                            continue
                        if kind=='fluid' and any((owner:=self.reserved.get((px,py))) and owner not in self.active_reservations and ((nd%2==0 and px==owner[2]) or (nd%2==1 and py==owner[3])) for px,py,_,_ in span):
                            continue
                        # Ordinary steps are cheaper; tunnels exist to cross a
                        # blocked region, not to hide long, readable connections.
                        if all(self.free(x+dx*i,y+dy*i,kind,net) for i in range(1,distance)):
                            continue
                    nc = cost + distance + (0 if nd == d else .6) + (5 if distance > 1 else 0)
                    ns = (xx,yy,nd,distance>1)
                    if nc < costs.get(ns, math.inf):
                        costs[ns] = nc
                        parents[ns] = (state,distance)
                        heapq.heappush(queue,(nc+1.35*(abs(ex-xx)+abs(ey-yy)),next(counter),nc,ns))
            if len(costs) > 500000:
                break
        if goal is None:
            if margin < 256:
                return self.path(start,end,kind,net,start_dir,end_dir,margin*2,bans)
            print('Routing endpoint surroundings:',[(x,y,self.occupied.get((x,y),{}).get('name'),self.occupied.get((x,y),{}).get('net')) for y in range(ey-2,ey+3) for x in range(ex-4,ex+3) if (x,y) in self.occupied],flush=True)
            print('End approach:',[(x,self.free(x,ey,kind,net),self.tunnels.get((x,ey,1,kind)),self.reserved.get((x,ey))) for x in range(ex-16,ex+2)],flush=True)
            print('Start approach:',[(x,self.free(x,sy,kind,net),self.occupied.get((x,sy),{}).get('name'),self.occupied.get((x,sy),{}).get('net'),self.tunnels.get((x,sy,1,kind)),self.reserved.get((x,sy))) for x in range(sx,sx+18)],flush=True)
            raise ValueError(('Unroutable',kind,net,start,end,len(costs)))
        result = []
        while goal != initial:
            previous,distance = parents[goal]
            result.append((previous[:2],goal[:2],goal[2],distance))
            goal = previous
        result.reverse()
        seen={start:None};spans=set()
        for a,b,d,distance in result:
            overlap=b in seen
            if distance>1:
                dx,dy=VECTORS[d]
                span={(a[0]+dx*i,a[1]+dy*i,d%2) for i in range(distance+1)}
                overlap=overlap or bool(span & spans)
                spans.update(span)
            if overlap and (kind=='fluid' or b in seen):
                retry=set(bans or set())
                if kind=='fluid':retry.add(b if b not in (start,end) else a)
                else:
                    bad=seen.get(b) or (a,b,d,distance)
                    if bad[0]==start:bad=(a,b,d,distance)
                    ba,bb,bd,bn=bad
                    retry.add((*ba,*bb,bd,bn))
                assert len(retry)<100,('Route repeatedly intersects itself',net,start,end)
                return self.path(start,end,kind,net,start_dir,end_dir,margin,retry)
            seen[b]=(a,b,d,distance)
        self.current_bans=set()
        return result

    def route(self, start, end, kind='item', net='', start_dir=None, end_dir=None, pumped=False):
        self.active_reservations={self.reserved.get(start),self.reserved.get(end)}
        distance=abs(end[0]-start[0])+abs(end[1]-start[1])
        if distance>100 and kind=='item':
            # Bound search to local corridors. A single multi-kilometre A* search
            # explores a huge equivalent-cost rectangle around populated bays.
            count=math.ceil(distance/65)
            points=[start]
            for i in range(1,count):
                ideal=(round(start[0]+(end[0]-start[0])*i/count),round(start[1]+(end[1]-start[1])*i/count))
                found=None
                for radius in range(25):
                    candidates=[(ideal[0]+dx,ideal[1]+dy) for dx in range(-radius,radius+1) for dy in range(-radius,radius+1) if abs(dx)==radius or abs(dy)==radius]
                    for point in candidates:
                        if self.free(*point,kind,net) and all(self.free(point[0]+dx,point[1]+dy,kind,net) for dx,dy in VECTORS):found=point;break
                    if found:break
                if not found:raise ValueError(('No route waypoint',net,ideal))
                points.append(found)
            points.append(end)
            all_steps=[]
            for i in range(len(points)-1):
                a,b=points[i],points[i+1]
                if i<len(points)-2 and (not self.free(*b,kind,net) or not all(self.free(b[0]+dx,b[1]+dy,kind,net) for dx,dy in VECTORS)):
                    found=None
                    for r in range(1,25):
                        for dx in range(-r,r+1):
                            for dy in range(-r,r+1):
                                candidate=(b[0]+dx,b[1]+dy)
                                if self.free(*candidate,kind,net) and all(self.free(candidate[0]+vx,candidate[1]+vy,kind,net) for vx,vy in VECTORS):
                                    found=candidate;break
                            if found:break
                        if found:break
                    if not found:raise ValueError(('Waypoint became occupied',net,b))
                    b=found;points[i+1]=b
                sd=start_dir if i==0 else None
                ed=end_dir if i==len(points)-2 else None
                all_steps.extend(self.route(a,b,kind,net,sd,ed,pumped))
            return all_steps
        steps = self.path(start,end,kind,net,start_dir,end_dir)
        tiles = {}
        for a,b,d,distance in steps:
            if distance == 1:
                tiles.setdefault(a,dict(direction=d))
                tiles.setdefault(b,dict(direction=d))
                # Ordinary corners take their outgoing direction.
                if 'underground_type' not in tiles[a]:
                    tiles[a]['direction'] = d
            else:
                dx,dy = VECTORS[d]
                for i in range(distance+1):
                    self.tunnels[(a[0]+dx*i,a[1]+dy*i,d%2,kind)] = net
                tiles[a] = dict(direction=d,underground_type='input')
                tiles[b] = dict(direction=d,underground_type='output')
        for (x,y), props in tiles.items():
            if (x,y) in self.occupied:
                replace_end=(x,y)==end and end_dir is not None
                if ((x,y)==start or replace_end) and props.get('underground_type') and self.occupied[(x,y)]['name']==('pipe' if kind=='fluid' else 'ei-neo-belt'):
                    self.occupied.pop((x,y))['deleted']=True
                else:
                    if kind=='item' and (x,y)==start and self.occupied[(x,y)]['name']=='ei-neo-belt':
                        self.occupied[(x,y)]['direction']=props['direction']*4
                    continue
            underground = props.pop('underground_type',None)
            d = props.pop('direction')
            if kind == 'item':
                name = 'ei-neo-underground-belt' if underground else 'ei-neo-belt'
                self.add(name,x,y,d,transport=kind,net=net,**({'belt_to_ground_type':underground} if underground else {}))
            else:
                name = 'pipe-to-ground' if underground else 'pipe'
                # A pipe-to-ground's facing is its surface connection.
                facing = (d+2)%4 if underground == 'input' else d
                self.add(name,x,y,facing,transport=kind,net=net)
        if kind == 'fluid' and pumped:
            straight=[]
            for index in range(1,len(steps)-1):
                previous,current,following=steps[index-1:index+2]
                a,b,d,distance=current
                if distance==1 and previous[2]==d and following[2]==d and previous[3]==following[3]==1:
                    pa,pb=self.occupied.get(a),self.occupied.get(b)
                    if pa and pb and pa['name']==pb['name']=='pipe' and a not in (start,end) and b not in (start,end):
                        straight.append((index,a,b,d))
            last=-80
            for index,a,b,d in straight:
                if index-last<70 and index<len(steps)-8:
                    continue
                if self.occupied[a]['name']!='pipe' or self.occupied[b]['name']!='pipe':continue
                for point in (a,b):
                    old=self.occupied.pop(point);old['deleted']=True
                self.add('pump',min(a[0],b[0]),min(a[1],b[1]),d,
                         width=2 if d%2 else 1,height=1 if d%2 else 2,
                         transport=kind,net=net,role='pipeline-pump')
                last=index
        self.connections.append(dict(kind=kind,net=net,start=start,end=end))
        return steps

    def wire(self, a, b, color='red'):
        a.setdefault('wires',[]).append(dict(target=b['id'],color=color))

    def data(self):
        return dict(entities=[e for e in self.entities if not e.get('deleted')],labels=self.labels,connections=self.connections)
