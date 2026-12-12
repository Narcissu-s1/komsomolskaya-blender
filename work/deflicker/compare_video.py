"""从两条成片取同位置、同大小的原像素，生成左右对比并量化局部明暗波动。"""
import csv
from pathlib import Path
import subprocess

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'delivery'

SHOTS = [
    ('北梯石墙', 37, 64, 880),
    ('柱廊阴影', 373, 400, 760),
    ('近柱遮挡', 733, 1408, 654),
    ('站台墙面', 865, 2192, 704),
    ('拱顶灰塑', 1153, 364, 452),
]
W, H, N = 960, 1008, 72
GRID = np.dstack(np.meshgrid(np.arange(W), np.arange(H))).astype('f')


def decode(name, start, x, y):
    return subprocess.Popen([
        'ffmpeg', '-loglevel', 'error', '-nostdin', '-threads', '4', '-ss', str((start - 1) / 24),
        '-i', str(OUT / f'Komsomolskaya_{name}_4K_24fps.mp4'),
        '-vf', f'crop={W}:{H}:{x}:{y}', '-frames:v', str(N), '-pix_fmt', 'yuv420p',
        '-f', 'rawvideo', 'pipe:1'], stdout=subprocess.PIPE)


def read(decoder):
    return np.frombuffer(decoder.stdout.read(W * H * 3 // 2), np.uint8)


def measure(prev, now, engine):
    # 两版使用相同的光流和同一片平坦区，避免靠抹掉纹理改变统计范围。
    first = cv.addWeighted(prev[0], .5, prev[1], .5, 0)
    second = cv.addWeighted(now[0], .5, now[1], .5, 0)
    coords = GRID + engine.calc(second, first, None)
    valid = cv.inRange(coords, (3, 3), (W - 4, H - 4))
    mask = (cv.morphologyEx(now[0], cv.MORPH_GRADIENT, None) < 10) & (valid > 0)
    mask &= (now[0] > 28) & (now[0] < 224)
    mask = cv.erode(mask.astype('uint8'), None)
    values = []
    for p, q in zip(prev, now):
        delta = cv.absdiff(q, cv.remap(p, coords, None, cv.INTER_LINEAR))
        values.append(cv.mean(delta, mask)[0])
    return values


def main():
    cv.setNumThreads(4)
    target = OUT / 'Komsomolskaya_Stability_AB.mp4'
    font = "drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':fontsize=30:fontcolor=white:y=20"
    filters = ['pad=1920:1080:0:72:color=0x182029', font + ":text='原审片':x=30",
               font + ":text='防闪版':x=990", 'drawbox=x=959:y=0:w=2:h=1080:c=white@0.7:t=fill']
    for i, (label, start, _, _) in enumerate(SHOTS):
        timecode = f'{(start - 1) / 24:g} s'
        for end in (930, 1890):
            filters.append(font + f":text='{label}   {timecode}':x={end}-text_w"
                           + f":enable='between(n,{N * i},{N * (i + 1) - 1})'")
    args = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-y',
            '-f', 'rawvideo', '-pixel_format', 'yuv420p', '-s', f'{W * 2}x{H}', '-framerate', '24',
            '-i', 'pipe:0', '-vf', ','.join(filters), '-c:v', 'libx264', '-preset', 'fast',
            '-crf', '12', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
            '-metadata', 'comment=Mosaic photography: Nikolai Bulykin (2023), CC BY-SA 4.0. See accompanying credits.',
            '-movflags', '+faststart', str(target)]
    engine = cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc, (HERE / 'patches.csv').open(
            'w', encoding='utf-8-sig', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['位置', '帧', '原片平坦区亮度绝对差', '防闪版平坦区亮度绝对差'])
        for label, start, x, y in SHOTS:
            with decode('Balanced', start, x, y) as before, decode('Stable', start, x, y) as after:
                previous = None
                pairs = []
                for n in range(N):
                    frames = [read(before), read(after)]
                    current = [frame[:W * H].reshape(H, W) for frame in frames]
                    if previous is not None:
                        values = measure(previous, current, engine)
                        writer.writerow([label, start + n, *values])
                        pairs.append(values)
                    previous = current
                    # 直接并排 Y、U 和 V 平面，避免额外色彩转换与缩放。
                    for plane, width in ((0, W), (1, W // 2), (2, W // 2)):
                        a = [0, W * H, W * H * 5 // 4][plane]
                        size = width * (H if plane == 0 else H // 2)
                        proc.stdin.write(np.hstack([f[a:a + size].reshape(-1, width) for f in frames]))
            if before.returncode or after.returncode:
                raise RuntimeError(label)
            print(label, np.mean(pairs, axis=0), flush=True)
    if proc.returncode:
        raise RuntimeError('对比片编码失败')


if __name__ == '__main__':
    main()
