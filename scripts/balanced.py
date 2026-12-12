"""在项目根目录运行 python scripts/balanced.py，输出 4K 24 fps 均衡版。

--odd-only 先看 12 fps 奇数帧，不做时域处理。去掉参数会复用这些原帧。
--range 923 927 可只试指定区间，首尾均包含，音频同步截取。
依赖 Blender 5.3、OptiX、FFmpeg、FFprobe，以及系统 Python 的 NumPy 和 OpenCV。
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

import cv2

from export import BLENDER, OUT, ROOT
from temporal import blend, read

PROJECT = ROOT / 'Komsomolskaya_Balanced.blend'


def frame_folder():
    # 改过工程时生成独立序列，避免从旧镜头续渲。
    with PROJECT.open('rb') as f:
        key = hashlib.file_digest(f, 'sha256').hexdigest()[:16]
    return ROOT / 'renders' / 'Balanced' / key


def render(folder, frames):
    folder.mkdir(parents=True, exist_ok=True)
    cache = ROOT / 'work' / 'optixcache'
    cache.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, OPTIX_CACHE_PATH=str(cache), CUDA_CACHE_PATH=str(cache))
    subprocess.run([
        BLENDER, '-b', '--factory-startup', '--disable-autoexec', str(PROJECT),
        '--python-exit-code', '1', '-P', str(ROOT / 'scripts/render.py'), '--',
        '--width', '3840', '--depth', '8', '--samples', '6', '--threshold', '.043',
        '--motion', '.44', '--range', str(frames[0]), str(frames[-1]),
        '--step', str(frames.step), '--resume', '--output', str(folder),
    ], env=env, cwd=ROOT, check=True)


def pictures(folder, frames):
    # 仅使用原始邻帧，避免降噪结果递归累积。试片区间的两端保留原图。
    def load(index):
        return read(folder / f'{index:04d}.png')

    previous = None
    current = load(frames[0])
    for index in frames[1:]:
        following = load(index)
        if previous is None or frames.step == 2:
            yield current
        else:
            yield blend(previous, current, following)
        previous, current = current, following
    yield current


def encode(folder, frames, target):
    fps = 24 // frames.step
    duration = len(frames) / fps
    temporary = folder / (target.stem + '.writing.mp4')
    command = [
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-y',
        '-f', 'rawvideo', '-pixel_format', 'bgr24', '-video_size', '3840x2160',
        '-framerate', str(fps), '-i', 'pipe:0',
        '-ss', str((frames[0] - 1) / 24), '-i', str(OUT / 'Ambience_48k.wav'),
        '-map', '0:v:0', '-map', '1:a:0', '-t', str(duration),
        '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p',
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '14', '-g', str(fps * 2),
        '-color_range', 'tv', '-colorspace', 'bt709', '-color_trc', 'bt709',
        '-color_primaries', 'bt709', '-c:a', 'aac', '-b:a', '320k', '-ar', '48000',
        '-metadata', 'comment=Mosaic photography: Nikolai Bulykin (2023), CC BY-SA 4.0. See accompanying credits.',
        '-movflags', '+faststart', str(temporary),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as ffmpeg:
        for count, image in enumerate(pictures(folder, frames), 1):
            ffmpeg.stdin.write(memoryview(image))
            if count % 24 == 0:
                print('合成', count, '/', len(frames), flush=True)
    if ffmpeg.returncode:
        raise RuntimeError('FFmpeg 编码失败，原始帧已保留')
    info = subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(temporary)])
    streams = {s['codec_type']: s for s in json.loads(info)['streams']}
    video, audio = streams['video'], streams['audio']
    if ((video['width'], video['height']) != (3840, 2160)
            or video['avg_frame_rate'] != f'{fps}/1' or int(video['nb_frames']) != len(frames)
            or abs(float(video['duration']) - duration) > .001
            or int(audio['sample_rate']) != 48000 or abs(float(audio['duration']) - duration) > .023):
        raise RuntimeError('视频或音轨与所选帧段不符，原始帧已保留')
    os.replace(temporary, target)
    print('完成', target, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--odd-only', action='store_true')
    group.add_argument('--range', type=int, nargs=2, metavar=('START', 'END'))
    args = parser.parse_args()
    start, end = args.range or (1, 1440)
    if not 1 <= start <= end <= 1440:
        parser.error('起止帧须在 1 到 1440 之间，起帧不能大于末帧')
    frames = range(start, end + 1, 2 if args.odd_only else 1)
    folder = frame_folder()
    render(folder, frames)
    cv2.setNumThreads(6)
    name = 'Komsomolskaya_Balanced_4K_' + ('12fps' if args.odd_only else '24fps')
    if args.range:
        target = folder / f'{name}_{start:04d}-{end:04d}.mp4'
    else:
        target = OUT / f'{name}.mp4'
    encode(folder, frames, target)


if __name__ == '__main__':
    main()
