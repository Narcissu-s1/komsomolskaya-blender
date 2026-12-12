"""用已保存的相机及其场景参数直接渲染两套静帧。已有同版成图会自动跳过。
blender -b delivery/Komsomolskaya.blend --python-exit-code 1 -P scripts/albums.py
用 -- --proof 可以在隔离副本上以 20% 尺寸和 CPU 快查每本的首张图。
用 -- --release 复现交付图版的原生分辨率、16 位和 48/32 样本设置。
"""
from pathlib import Path
import os
import sys
import time
import bpy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from render import gpu

def complete(path):
    if not path.is_file() or path.stat().st_mtime < Path(bpy.data.filepath).stat().st_mtime:
        return False
    with path.open('rb') as img:
        if path.stat().st_size < 12:
            return False
        img.seek(-8,2)
        return img.read()==b'IEND\xaeB\x60\x82'

def photograph_album(code,folder,prefix,proof):
    album=next(sc for sc in bpy.data.scenes if sc.name.startswith(code))
    bpy.context.window.scene=album
    if proof:
        album.cycles.device='CPU'
        album.cycles.denoising_use_gpu=False
        album.render.compositor_device='CPU'
        album.cycles.samples=7
        album.render.resolution_percentage=20
    else:
        gpu(album)
        if '--release' in sys.argv:
            album.cycles.samples=48 if code=='02' else 32
            album.cycles.adaptive_threshold=.031 if code=='02' else .036
    dest=ROOT/('work/isolated' if proof else 'delivery')/folder
    dest.mkdir(exist_ok=True,parents=True)
    print('ALBUM',album.name,album.render.resolution_x,album.render.resolution_y,
          album.cycles.samples,album.cycles.adaptive_threshold,flush=True)
    for mark in sorted(album.timeline_markers,key=lambda mark:mark.frame):
        album.frame_set(mark.frame)
        assert album.camera==mark.camera
        file=dest/(prefix+mark.camera['取景编号']+'.png')
        if not complete(file):
            temp=file.with_name('.writing_'+file.name)
            start=time.monotonic()
            album.render.filepath=str(temp)
            bpy.ops.render.render(scene=album.name,write_still=True)
            os.replace(temp,file)
            print('RENDERED',file.name,round(time.monotonic()-start,3),'s',flush=True)
        if proof:
            break
    album.frame_set(1)

if __name__=='__main__':
    proof='--proof' in sys.argv
    photograph_album('02','Stills','K_',proof)
    photograph_album('03','Mosaics','',proof)
