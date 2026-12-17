import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import imageio_ffmpeg
import numpy as np
from pack_final import native_pixels, png_info, read_frame, size_for_width, write_frame, write_prototypes, write_role
from native_clips import capture_layout, detail_capture_size
import promote


class UltraPackingTests(unittest.TestCase):
    def test_move_to_graphics_8_only_retires_receipted_arrival_media(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            old=root/"exotic-space-industries-remembrance-graphics-6"
            new=root/"exotic-space-industries-remembrance-graphics-8"
            paths=["graphics/arrival-effects/witness-engine/rear-00-00.png",
                   "sounds/arrival-effects/witness-engine.ogg"]
            rows,plan=[],[]
            for name in paths:
                src=old/name
                src.parent.mkdir(parents=True,exist_ok=True)
                src.write_bytes(name.encode())
                rows.append(dict(destination=src.relative_to(root).as_posix(),sha256=promote.sha(src)))
                packed=root/"packed"/name
                packed.parent.mkdir(parents=True,exist_ok=True)
                packed.write_bytes(src.read_bytes())
                plan.append((packed,new/name))
            unrelated=old/"sounds/other.ogg"
            unrelated.write_bytes(b"unrelated")
            with patch.object(promote,"REPO",root):
                (root/"promotion.json").write_text(json.dumps(dict(passed=True,files=rows)))
                promote.replace_files(root,root,plan)
            self.assertTrue(unrelated.is_file())
            for name in paths:
                self.assertFalse((old/name).exists())
                self.assertEqual((new/name).read_bytes(),name.encode())

    def test_twelve_tile_fit_finds_an_integer_canvas_skipped_by_proportional_steps(self):
        def width(directory,side=336):
            pixels = {336:200,645:390,635:378,640:384}.get(side,381)
            return {"peak_width_px":pixels,"canvas_px":side}
        with patch("pack_final.visible_width",side_effect=width):
            fit = size_for_width(Path("sparse-wing-tips"),12)
        self.assertEqual(fit["game_raster_estimate"],{"peak_width_px":384,"canvas_px":640})

    def test_replace_only_known_shipping_bytes_and_retire_previous_stripes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            graphics=root/"exotic-space-industries-remembrance-graphics-8/graphics/arrival-effects/palimpsest"
            graphics.mkdir(parents=True)
            old=graphics/"rear-01-00.png"
            current=graphics/"rear-00-00.png"
            old.write_bytes(b"retired atlas")
            current.write_bytes(b"old atlas")
            rows=[dict(destination=f.relative_to(root).as_posix(),sha256=hashlib.sha256(f.read_bytes()).hexdigest())
                  for f in (current,old)]
            (root/"promotion.json").write_text(json.dumps(dict(passed=True,files=rows)))
            new=root/"new.png"
            new.write_bytes(b"12 tile atlas")
            with patch.object(promote,"REPO",root):
                old.write_bytes(b"concurrent unrelated edit")
                with self.assertRaises(ValueError):
                    promote.replace_files(root,root,[(new,current)])
                self.assertEqual(current.read_bytes(),b"old atlas")
                old.write_bytes(b"retired atlas")
                retired=promote.replace_files(root,root,[(new,current)])
                self.assertEqual(retired,[old.relative_to(root).as_posix()])
                self.assertFalse(old.exists())
                self.assertEqual(current.read_bytes(),new.read_bytes())
                promote.replace_files(root,root,[(new,current)])

    def test_full_resolution_keeps_native_origin_and_low_bits(self):
        frame=np.zeros((672,672,4),dtype=">u2")
        frame[325:331,159:173]=[41937,24589,13629,32139]
        frame[326,163]=[41938,24588,13628,32140]
        bounds,pixels=native_pixels(frame,64)
        self.assertEqual(bounds,(159,325,173,331))
        np.testing.assert_array_equal(pixels,frame[325:331,159:173])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            layers=write_role(root,"test","rear",[(bounds,pixels)],[],64)
            self.assertEqual(layers[0]["scale"],.5)
            self.assertEqual(layers[0]["shift"],[(166-336)/64,(328-336)/64])
            stripe,depth,_=read_frame(root/layers[0]["stripes"][0]["file"])
            self.assertEqual(depth,16)
            np.testing.assert_array_equal(stripe[1:7,1:15],pixels.view(np.uint8).reshape(6,14,8))
            write_prototypes(root,{"variants":[{"name":"palimpsest","sound":"ei-arrival-palimpsest",
                             "light_color":[.2,.7,.7],"layers":layers}]})
            self.assertIn("scale = 0.5",(root/"arrival-effects-prototypes.lua").read_text())

    def test_enlarged_trim_keeps_every_source_pixel_registered_to_the_feet(self):
        frame=np.zeros((672,672,4),dtype=">u2")
        frame[289:306,457:470]=[34000,19001,28000,65535]
        record=native_pixels(frame,64)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            layer=write_role(root,"palimpsest","rear",[record],[],64,1.25)[0]
            self.assertEqual(layer["scale"],.625)
            for axis,(low,high) in enumerate(((457,470),(289,306))):
                for edge in (low,high):
                    crop_center=(low+high)/2
                    world=layer["shift"][axis]+(edge-crop_center)*layer["scale"]/32
                    self.assertAlmostEqual(world,(edge-336)*1.25/64)
            variant=dict(authored_pixels_per_tile=64,world_size_multiplier=1.25,layers=[layer])
            self.assertEqual(detail_capture_size(variant),840)
            self.assertEqual(detail_capture_size({"layers":[{"scale":.5}]}),672)
            self.assertEqual(detail_capture_size({"layers":[{"scale":1}]}),0)

    def test_twelve_tile_family_uses_equal_cameras_at_both_zooms(self):
        variants=[dict(visible_width={"target_width_tiles":12},layers=[{"scale":s}]) for s in (.81,.65,1.76)]
        self.assertEqual(capture_layout({"variants":variants}),(24,2304,672))
        self.assertEqual([detail_capture_size(v) for v in variants],[1344]*3)
        self.assertEqual(capture_layout(None),(12,1536,512))

    def test_coverage_and_low_bits(self):
        frame=np.zeros((672,672,4),dtype=">u2")
        frame[60:62,80:82]=[0,65535,0,0]
        frame[60,80]=[65535,0,0,65535]
        box,pixels=native_pixels(frame)
        self.assertEqual(box,(40,30,41,31))
        self.assertEqual(pixels[0,0].tolist(),[65535,0,0,16384])
        frame[60:62,80:82]=[42123,23987,19221,22222]
        box,pixels=native_pixels(frame)
        np.testing.assert_array_less(abs(pixels[0,0].astype(int)-[42123,23987,19221,22222]),5)

    def test_ffmpeg_and_stripes_preserve_16bit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=np.zeros((672,672,4),dtype=">u2")
            source[326:332,160:174]=[41237,24587,13622,32136]
            raw=source.view(np.uint8).reshape(672,672,8)
            path=root/"master.png"
            write_frame(path,raw,16)
            self.assertEqual(png_info(path.read_bytes()),[])
            decoded=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-loglevel","error","-i",
                str(path),"-frames:v","1","-f","rawvideo","-pix_fmt","rgba64be","pipe:1"],
                stdout=subprocess.PIPE,check=True).stdout
            self.assertEqual(decoded,raw.tobytes())
            empty=native_pixels(np.zeros_like(source))
            sample=native_pixels(source)
            records=[empty]+[sample]*286+[empty]
            layers=write_role(root,"test","rear",records,[])
            self.assertEqual([(l["offset"],l["frames"]) for l in layers],[(1,255),(256,31)])
            for layer in layers:
                for stripe in layer["stripes"]:
                    _,depth,_=read_frame(root/stripe["file"])
                    self.assertEqual(depth,16)


if __name__=="__main__":
    unittest.main()
