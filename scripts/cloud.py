"""云端 Cycles 批处理。在解压目录运行，默认只检查工程，加 --run 才会出图。"""
from pathlib import Path
import argparse
import os
import struct
import sys
import time

import bpy


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=('review', 'uhd', 'art08'), default='review')
    parser.add_argument('--start', type=int, default=1)
    parser.add_argument('--end', type=int, default=1440)
    parser.add_argument('--device', choices=('AUTO', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL', 'CPU'), default='AUTO')
    parser.add_argument('--run', action='store_true')
    return parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])


def device(scene, request):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    choices = ['OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'] if request == 'AUTO' else [request]
    for kind in choices:
        if kind == 'CPU':
            scene.cycles.device = 'CPU'
            scene.render.compositor_device = 'CPU'
            scene.cycles.denoising_use_gpu = False
            return ['CPU']
        try:
            prefs.compute_device_type = kind
            prefs.refresh_devices()
        except (TypeError, RuntimeError):
            continue
        cards = [entry for entry in prefs.devices if entry.type == kind]
        if cards:
            for entry in prefs.devices:
                entry.use = entry.type == kind
            scene.cycles.device = 'GPU'
            scene.render.compositor_device = 'GPU'
            scene.cycles.denoising_use_gpu = kind in ('OPTIX', 'CUDA')
            return [kind + ' / ' + entry.name for entry in cards]
    raise RuntimeError('未检测到可用的指定 GPU。检查实例的设备映射与驱动，或显式选 --device CPU。')


def complete(file, spec):
    if not file.exists() or file.stat().st_size < 256:
        return False
    with file.open('rb') as stream:
        header = stream.read(26)
        stream.seek(-12, 2)
        tail = stream.read()
    return (header.startswith(b'\x89PNG\r\n\x1a\n') and struct.unpack('>IIBB',header[16:26]) == spec
            and tail.endswith(b'IEND\xaeB\x60\x82'))


def main():
    args = options()
    root = Path(bpy.data.filepath).parent
    art = args.profile == 'art08'
    sc = next(s for s in bpy.data.scenes if s.name.startswith('03' if art else '01'))
    bpy.context.window.scene = sc
    frames = (8,) if art else range(args.start, args.end+1)
    if not art:
        assert 1 <= args.start <= args.end <= 1440
        assert len([x for x in sc.objects if x.type == 'CAMERA']) == 1
        assert len({m.camera.name for m in sc.timeline_markers}) == 1
        assert sc.frame_start == 1 and sc.frame_end == 1440 and sc.render.fps == 24
    assert not bpy.data.libraries
    assert all(i.packed_file for i in bpy.data.images if i.source == 'FILE' and i.users)
    assert all(s.packed_file for s in bpy.data.sounds if s.users)
    sc.render.engine = 'CYCLES'
    sc.render.resolution_percentage = 100
    if args.profile == 'review':
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
        sc.cycles.samples = 20
        sc.cycles.adaptive_threshold = .049
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.color_depth = '16'
    size = (sc.render.resolution_x, sc.render.resolution_y, 16, 2)
    folder = root / 'Frames' / args.profile
    devices = device(sc, args.device)
    for index in dict.fromkeys([frames[0],frames[-1]]):
        sc.frame_set(index)
        print('FRAME', index, 'CAMERA', sc.camera.name, tuple(round(v,4) for v in sc.camera.location), flush=True)
    print('CONFIG', bpy.app.version_string, sc.name, devices, size, sc.cycles.samples, folder, flush=True)
    if not args.run:
        print('PREFLIGHT OK | 仅检查，未启动渲染', flush=True)
        return
    folder.mkdir(parents=True, exist_ok=True)
    for frame in frames:
        target = folder / f'{frame:04d}.png'
        if complete(target, size):
            print('SKIP', target.name, flush=True)
            continue
        start = time.monotonic()
        temporary = folder / f'.{frame:04d}_{os.getpid()}.png'
        sc.frame_set(frame)
        sc.render.filepath = str(temporary)
        bpy.ops.render.render(scene=sc.name, write_still=True)
        if not complete(temporary, size):
            raise RuntimeError(f'出图未完成 {temporary}')
        os.replace(temporary, target)
        print('SAVED', target.name, round(time.monotonic()-start,2), 's', flush=True)


if __name__ == '__main__':
    main()
