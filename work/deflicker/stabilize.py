"""用静态站体和相机轨迹对齐原始 4K PNG。运行说明见 docs/RENDERING.md。"""
import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import moderngl as gl
from balanced import frame_folder
from temporal import read

SIZE = (3840, 2160)
RADIUS = 9
WINDOW = 2 * RADIUS + 1
SOURCE = ROOT / 'delivery/Komsomolskaya_Balanced_4K_24fps.mp4'
MOVIE = ROOT / 'delivery/Komsomolskaya_Stable_4K_24fps.mp4'

PACK = """
#version 430
layout(local_size_x=16, local_size_y=16) in;
layout(binding=0) uniform sampler2D frame;
layout(binding=1) uniform sampler2D depth;
layout(rgba16f, binding=0) writeonly uniform image2DArray history;
uniform int layer;
void main() {
    ivec2 p = ivec2(gl_GlobalInvocationID.xy);
    imageStore(history, ivec3(p, layer),
               vec4(texelFetch(frame, p, 0).rgb, texelFetch(depth, p, 0).r));
}
"""


class Reprojection:
    def __init__(self):
        ctx = self.ctx = gl.create_standalone_context(require=430)
        print('设备', ctx.info['GL_RENDERER'], flush=True)
        with np.load(HERE / 'geometry.npz') as geom:
            projection = geom['projection']
            self.poses = geom['poses']
            self.view = projection @ np.linalg.inv(self.poses)
            self.unproject = np.diag([1 / projection[0, 0], 1 / projection[1, 1], -1, 1])
            bounds = geom['bounds']
            self.centers = bounds.mean(axis=1)
            self.extents = (bounds[:, 1] - bounds[:, 0]) / 2
            self.draws = geom['draws']
            self.commands = ctx.buffer(reserve=self.draws.nbytes)
            vertices = ctx.buffer(geom['positions'])
            indices = ctx.buffer(geom['indices'])
        self.program = ctx.program(
            vertex_shader="""#version 430
                uniform mat4 vp;
                in vec3 pos;
                void main() { gl_Position = vp * vec4(pos, 1.); }
            """,
            fragment_shader="""#version 430
                out float distanceZ;
                void main() { distanceZ = 1. / gl_FragCoord.w; }
            """)
        self.mesh = ctx.vertex_array(self.program, [(vertices, '3f', 'pos')], indices)
        self.z = ctx.texture(SIZE, 1, dtype='f4')
        self.fb = ctx.framebuffer([self.z], ctx.depth_renderbuffer(SIZE))
        self.fb.use()
        ctx.enable(gl.DEPTH_TEST)
        self.frame = ctx.texture(SIZE, 3)
        self.history = ctx.texture_array((*SIZE, WINDOW), 4, dtype='f2')
        self.history.filter = (gl.LINEAR, gl.LINEAR)
        self.output = ctx.texture(SIZE, 4)
        self.pack = ctx.compute_shader(PACK)
        shader = (HERE / 'accumulate.glsl').read_text('utf8')
        self.filter = ctx.compute_shader(shader.replace('WINDOW', str(WINDOW)))
        self.filter['count'] = len(self.poses)
        self.folder = frame_folder()

    def load_frame(self, i, image):
        # 对包围盒做视锥裁剪，再用全分辨率深度测试决定可见表面。
        vp = self.view[i]
        planes = np.vstack([vp[3] + vp[:3], vp[3] - vp[:3]])
        distance = self.centers @ planes[:, :3].T + planes[:, 3]
        radius = self.extents @ np.abs(planes[:, :3]).T
        draws = self.draws[np.all(distance + radius >= -1e-4, axis=1)]
        self.commands.write(draws)
        self.program['vp'].write(vp.T.astype('f4').tobytes())
        self.fb.clear()
        self.mesh.render_indirect(self.commands, count=len(draws))
        self.frame.write(image)
        self.frame.use(0)
        self.z.use(1)
        self.history.bind_to_image(0, read=False)
        self.pack['layer'] = i % WINDOW
        self.pack.run(SIZE[0] // 16, SIZE[1] // 16)
        self.ctx.memory_barrier()

    def resolve(self, i):
        neighbors = np.clip(np.arange(i - RADIUS, i + RADIUS + 1), 0, len(self.poses) - 1)
        matrices = self.view[neighbors] @ (self.poses[i] @ self.unproject)
        self.filter['camera'].write(matrices.transpose(0, 2, 1).astype('f4').tobytes())
        self.filter['center'] = i
        self.history.use(0)
        self.output.bind_to_image(0, read=False)
        self.filter.run(SIZE[0] // 16, SIZE[1] // 16)
        self.ctx.memory_barrier()
        return self.output.read()

    def frames(self, start, end):
        # 输入为从 1 起算的闭区间。短片也读取前后窗口，保证与整片处理相同。
        first = max(0, start - 1 - RADIUS)
        stop = min(len(self.poses), end + RADIUS)
        pending = deque()
        with ThreadPoolExecutor(max_workers=5) as pool:
            for i in range(first, stop):
                pending.append((i, pool.submit(read, self.folder / f'{i + 1:04}.png')))
                if len(pending) < 7 and i + 1 < stop:
                    continue
                while pending:
                    n, job = pending.popleft()
                    self.load_frame(n, job.result())
                    center = n - RADIUS
                    if start - 1 <= center < end:
                        yield center + 1, self.resolve(center)
                    if i + 1 < stop:
                        break
            for center in range(max(start - 1, stop - RADIUS), end):
                yield center + 1, self.resolve(center)


def encode(renderer, start, end, path):
    temp = HERE / (path.stem + '.writing.mp4')
    args = ['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-f', 'rawvideo',
            '-pixel_format', 'bgra', '-video_size', '3840x2160', '-framerate', '24', '-i', 'pipe:0']
    full = (start, end) == (1, 1440)
    if full:
        args += ['-i', str(SOURCE), '-map', '0:v:0', '-map', '1:a:0', '-c:a', 'copy']
    else:
        args += ['-an']
    args += ['-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p',
             '-color_range', 'tv', '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709',
             '-c:v', 'h264_nvenc', '-preset', 'p6', '-tune', 'hq', '-rc', 'vbr', '-cq', '13',
             '-b:v', '0', '-g', '48', '-movflags', '+faststart',
             '-metadata', 'comment=Mosaic photography: Nikolai Bulykin (2023), CC BY-SA 4.0. See accompanying credits.',
             str(temp)]
    t0 = time.perf_counter()
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for expected, (frame, image) in enumerate(renderer.frames(start, end), start):
            if frame != expected:
                raise RuntimeError(f'帧序错误 {frame} / {expected}')
            proc.stdin.write(image)
            if (frame - start) % 120 == 0 or frame == end:
                print('已完成', frame, '耗时', round(time.perf_counter() - t0, 2), flush=True)
    if proc.returncode:
        raise RuntimeError('视频编码未完成')
    streams = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(temp)]))['streams']
    video = next(s for s in streams if s['codec_type'] == 'video')
    if (int(video['nb_frames']) != end - start + 1 or video['avg_frame_rate'] != '24/1'
            or (video['width'], video['height']) != SIZE):
        raise RuntimeError('帧数或视频规格错误')
    if full and not any(s['codec_type'] == 'audio' for s in streams):
        raise RuntimeError('缺少音轨')
    os.replace(temp, path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--range', type=int, nargs=2, default=(1, 1440))
    start, end = parser.parse_args().range
    if not 1 <= start <= end <= 1440:
        parser.error('无效帧号')
    cv2.setNumThreads(1)
    target = MOVIE if (start, end) == (1, 1440) else HERE / f'preview_{start}_{end}.mp4'
    encode(Reprojection(), start, end, target)
