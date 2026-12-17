"""Camera-registered body and light layers for the complete dusk-shot demos."""
from functools import lru_cache
from pathlib import Path
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from batch import HERE
from spectral_preview import frames
from stage import font

sys.path.append(str(HERE.parent/"bullet-lingering"))
from review import BASE, biter

L = Image.Resampling.LANCZOS
TARGETS = (
    ("lead biter", -9.2, 3.2, 2.1),
    ("tank", -4.8, -8.8, 2.2),
    ("second biter", 7.9, -6.5, 1.65),
    ("reinforced chest", 9.5, 5.5, .88),
)
assert all(x*x+y*y<13.5**2 for _,x,y,_ in TARGETS)


def night(sprite, factors=(.59,.68,.82)):
    table=[min(255,round(i*k)) for k in factors for i in range(256)]
    if sprite.mode=="RGBA":
        table+=list(range(256))
    return sprite.point(table)


def light_pixels(glow, strength):
    # The colored light map contributes its alpha-weighted radiance. A short
    # optical spread spills some light onto the terrain and receiving sprite.
    rgb=ImageChops.multiply(glow.convert("RGB"),glow.getchannel("A").convert("RGB"))
    pad=8
    field=Image.new("RGB",(rgb.width+2*pad,rgb.height+2*pad))
    field.paste(rgb,(pad,pad))
    small=field.resize((max(1,field.width//3),max(1,field.height//3)),Image.Resampling.BOX)
    halo=small.filter(ImageFilter.GaussianBlur(1.6)).resize(field.size,Image.Resampling.BILINEAR)
    return ImageChops.add(field,halo.point(lambda v:round(.74*v))).point(lambda v:min(255,round(strength*v)))


def element(role, body, glow, at, strength=1, ambient=(.46,.53,.65)):
    return role, (round(at[0]),round(at[1])), night(body,ambient) if body is not None else None, (
        light_pixels(glow,strength) if glow is not None else None)


def centered(role,body,glow,xy,**options):
    w,h=(body if body is not None else glow).size
    return element(role,body,glow,(xy[0]-w/2,xy[1]-h/2),**options)


def composite(base,layers,skip=""):
    out=base.copy()
    for role,(x,y),body,light in layers:
        if role==skip:continue
        if body is not None:
            out.paste(body,(x,y),body.getchannel("A"))
        if light is not None and skip!=role+" glow":
            x-=8;y-=8
            box=(x,y,x+light.width,y+light.height)
            out.paste(ImageChops.screen(out.crop(box),light),(x,y))
    return out


def tank(pitch):
    # Direction 8/64 is the northeast-facing body and gun in the base data.
    unit=Image.new("RGBA",(368,326))
    def part(name,w,h,column,row,shift,tint=False):
        with Image.open(BASE/"graphics/entity/tank"/(name+".png")) as sheet:
            sprite=sheet.crop((column*w,row*h,(column+1)*w,(row+1)*h)).convert("RGBA")
        if tint:
            sprite=night(sprite,(.53,.47,.36))
        x,y=shift
        unit.alpha_composite(sprite,(round(184+x*2-w/2),round(163+y*2-h/2)))
    part("tank-base-shadow-1",302,194,0,8,(22.5,7))
    part("tank-turret-shadow",193,134,0,1,(56.25,6.5))
    part("tank-base-1",270,212,0,8,(0,-10))
    part("tank-base-mask-1",208,166,0,8,(0,-21.5),True)
    part("tank-turret",179,132,0,1,(.25,-34.5))
    part("tank-turret-mask",72,66,0,1,(0,-35.5),True)
    return unit.resize((round(unit.width*pitch/64),round(unit.height*pitch/64)),L)


class Targets:
    def __init__(self,folder,record,pitch,center,impact):
        self.pitch,self.center,self.impact=pitch,center,impact
        self.sheets={r:frames(folder/v["file"],160,48,8) for r,v in record["layers"].items()}
        self.tank=tank(pitch)
        with Image.open(BASE/"graphics/entity/steel-chest/steel-chest.png") as source:
            self.chest=source.convert("RGBA").resize((round(64*pitch/64),round(80*pitch/64)),L)
        self.contact=lru_cache(maxsize=620)(self._contact)
        self.bug=lru_cache(maxsize=32)(self._bug)

    def _bug(self,pose,size):
        sprite=biter(pose)
        return sprite.resize((round(sprite.width*size*self.pitch/32),round(sprite.height*size*self.pitch/32)),L)

    def _contact(self,role,pose,scale):
        side=round(160*scale*self.pitch/64)
        def get(key):return self.sheets[key][pose].resize((side,side),L)
        return centered(role,get(role),get(role+"-glow"),(0,0),strength=1.26)

    def at(self,j,i):
        name,x,y,scale=TARGETS[j]
        t=min(48,max(-12,i-self.impact))
        drift=t*(.038 if j==0 else .029) if "biter" in name else 0
        return self.center[0]+x*self.pitch,self.center[1]+(y-drift)*self.pitch

    def anchor(self,j,i):
        x,y=self.at(j,i)
        lift=(.53,.62,.42,.18)[j]
        return x,y-lift*self.pitch

    def draw(self,i):
        hosts,hits=[],[]
        pose=i-self.impact
        for j,(name,_,_,scale) in enumerate(TARGETS):
            xy=self.at(j,i)
            if "biter" in name:
                phase=min(self.impact+48,max(self.impact-12,i))
                sprite=self.bug((phase//2+5*j)%16,1.62 if j==0 else 1.35)
            else:sprite=self.tank if name=="tank" else self.chest
            hosts.append(centered(name,sprite,None,xy,ambient=(.73,.78,.88)))
            if 0<=pose<48:
                for role,at in (("surface",self.anchor(j,i)),("sparks",self.anchor(j,self.impact))):
                    _,(x,y),body,light=self.contact(role,pose,scale)
                    hits.append((name+" "+role,(round(x+at[0]),round(y+at[1])),body,light))
        return hosts,hits


def native_window(atlas,cell,center,box_size,bounds):
    # Atlas.get loaded this page. Sample the original material at 64 px/tile
    # for the late ember, which can occupy only a few pixels in the wide view.
    slot=cell%8
    x=(slot%4)*atlas.w+center[0]-bounds[0]-box_size[0]//2
    y=(slot//4)*atlas.h+center[1]-bounds[1]-box_size[1]//2
    page=atlas.image
    assert atlas.page==cell//8
    return page.crop((x,y,x+box_size[0],y+box_size[1])).convert("RGBA")


def inset(canvas,patch,label,opacity):
    w,h=212,124
    tile=Image.new("RGB",(w+2,h+25),(23,28,33))
    tile.paste(patch.resize((w,h),L),(1,1))
    draw=ImageDraw.Draw(tile)
    draw.rectangle((0,0,w+1,h+24),outline=(103,116,121))
    draw.text((8,h+3),label,font=font(13),fill=(226,231,229))
    at=(20,canvas.height-tile.height-19)
    if opacity<1:
        box=(*at,at[0]+tile.width,at[1]+tile.height)
        tile=Image.blend(canvas.crop(box),tile,max(0,opacity))
    canvas.paste(tile,at)
