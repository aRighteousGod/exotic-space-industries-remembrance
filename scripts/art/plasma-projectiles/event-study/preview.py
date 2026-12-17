"""Pair identical camera crops from the engine-triggered comparison at their native cadence."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from build import WORK,OUT
from spectral_motion import TITLES,IMPACTS

fonts=Path("C:/Windows/Fonts")
regular=ImageFont.truetype(str(fonts/"segoeui.ttf"),16)
bold=ImageFont.truetype(str(fonts/"segoeuib.ttf"),18)
paths=[WORK/(v+"-optics-engine")/"write/script-output/study/full" for v in ("reference","candidate")]
files=sorted(p.name for p in paths[0].glob("*.png"))
assert len(files)==35 and files==sorted(p.name for p in paths[1].glob("*.png"))
images=[]
durations=[]
for i,key in enumerate(TITLES):
    y,x=divmod(i,3)
    box=(300*x,300*y,300*(x+1),300*(y+1))
    for j,name in enumerate(files):
        frame=Image.new("RGB",(604,365),(27,28,32))
        draw=ImageDraw.Draw(frame)
        draw.text((10,3),IMPACTS[key],font=bold,fill="white")
        draw.text((10,33),"Optimized 0.2.1",font=regular,fill="#e3e6ea")
        draw.text((314,33),"Event timers 0.2.2",font=regular,fill="#e3e6ea")
        for n,p in enumerate(paths):
            with Image.open(p/name) as shot:frame.paste(shot.crop(box),(304*n,60))
        images.append(frame);durations.append(320 if j==len(files)-1 else (67,66,67)[j%3])
out=OUT/"night-shockwave-comparison.webp"
images[0].save(out,"WEBP",lossless=True,method=2,save_all=True,append_images=images[1:],duration=durations,loop=0)
with Image.open(out) as film:
    # The encoder can merge consecutive identical frames on the last ticks.
    assert film.n_frames>150
    film.seek(10)
    assert film.convert("RGB").tobytes()==images[10].tobytes()
print(out,out.stat().st_size)
