"""重建石雕头部的辅助脚本。整站重建直接读取随包的 portrait.blend。

仅需重刻石像时，下载 Blender Studio 的 CC0 Human Base Meshes 1.4.1，
在 Blender 后台用 --python 本文件 -- 解压后的 human_base_meshes_bundle.blend 运行。
原始底模来源 https://www.blender.org/download/demo-files/#assets
"""
from pathlib import Path
from math import cos, exp, pi, sin, tau
import sys
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from kit import Batch, material


def import_head(source):
    with bpy.data.libraries.load(str(source), link=False) as (items, selected):
        selected.objects = ['GEO-head_sculpting_realistic']
    head = selected.objects[0]
    bpy.context.collection.objects.link(head)
    # 只保留形体，底模的材质、UV 和人的皮肤表面均不引入石雕。
    sub = head.modifiers.new('雕刻细分', 'SUBSURF')
    sub.levels = 1
    bpy.context.view_layer.update()
    evaluated = head.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.data
    eye_level = Vector((head.location.x, 0, .76586))
    vertices = [tuple(evaluated.matrix_world @ vertex.co - eye_level)
                for vertex in mesh.vertices]
    faces = [tuple(poly.vertices) for poly in mesh.polygons]
    bpy.data.objects.remove(head, do_unlink=True)
    return vertices, faces


def sculpt(point):
    """在眼中点坐标系内分别调整颅顶、颧骨、眉骨、鼻翼、下颌和嘴角。"""
    x, y, z = point
    w = abs(x)
    front = max(0., min(1., (-y - .073) / .041))
    def falloff(x0, z0, rx, rz):
        return exp(-((w - x0) / rx) ** 2 - ((z - z0) / rz) ** 2)

    forehead = falloff(.032, .055, .067, .059)
    eye = falloff(.031, 0, .022, .014)
    jaw = falloff(.048, -.078, .041, .034)
    cheekbone = falloff(.044, -.029, .027, .018)
    x1 = x * (1 + .093 * forehead + .067 * cheekbone - .052 * jaw)
    x1 += .032 * x * falloff(.016, -.036, .015, .019)
    brow_z = .010 + .006 * sin(min(1, w / .055) * pi) - .0047 * exp(-(w / .019) ** 2)
    brow = falloff(.028, brow_z, .029, .006)
    nose = falloff(.003, -.033, .011, .024)
    folds = falloff(.022 - (z + .048) * .48, -.057, .0037, .020)
    y1 = y + front * (
        -.0055 * forehead - .012 * brow + .003 * eye
        - .0062 * cheekbone - .0052 * jaw - .008 * nose
        - .003 * falloff(.015, -.043, .008, .006)
        - .003 * falloff(.006, -.011, .011, .031)
        + .0034 * folds - .0045 * falloff(.015, -.093, .027, .018)
        + .0023 * falloff(.006, .021, .0022, .010)
        + .0022 * falloff(.030, brow_z+.007, .029, .0028)
        + .0020 * falloff(.036, -.013 + .003*sin(91*w), .021, .0027)
        + .0015 * falloff(.053, -.001 - .28*(w-.047), .013, .0018)
        + .0011 * falloff(.022, .037+.002*sin(112*w), .030, .0018)
        + .00085 * falloff(.024, .047+.002*sin(91*w), .028, .0018))
    z1 = z + front * (
        -.0027 * brow - .003 * falloff(.003, -.035, .012, .025)
        - .005 * falloff(.023, -.073, .014, .010)
        + .003 * cheekbone - .002 * falloff(.022, -.021, .013, .010))
    z1 += .003 * exp(-((z - .10) / .05) ** 2)
    z1 -= z * .24 * eye * front
    # 两鬓的浅浮雕保留凿痕，发际从额角逐渐向耳后退去。
    if -.11 < y < .04 and w > .053:
        border = -.073 + .54 * max(0., z - .012)
        hair = min(1., max(0., (y - border) / .005)) * falloff(.076, .037, .017, .030)
        if z > .008:
            hair *= min(1., (z - .008) / .009)
            x1 += (.0035 + .0009 * sin(1042*z - 360*y + 1.3*sin(77*y))) * hair * (1 if x>0 else -1)
    # 裸颈下方削成水平切面，接入大理石衣领。
    z1 = max(-.199, z1)
    y1 -= max(0., min(1., (-z1 - .116) / .055)) * .023
    return (x1, y1, z1)


def moustache(batch, side):
    """按南端近照留出人中和嘴角，须束有独立的弧脊和下沿。"""
    def section(t, angle):
        k = sin(pi * t) ** .52
        u = .0001 + .032 * t
        y = -.154 + .0198 * t ** 1.6
        z = -.0565 - .0138 * t ** 1.66 + .0012 * sin(8.2*t)
        relief = 1 + .094 * sin(angle * 8 + 2.6 * t) + .074 * cos(angle * 13 - 3.3 * t)
        return (side * u, y + (.0052 * (1-t) + .0084 * k) * cos(angle) * relief,
                z + (.0042 * (1-t) + .0061 * k) * sin(angle) * relief)
    rows = [[section(j / 34, tau * i / 40) for i in range(40)] for j in range(35)]
    batch.grid(rows, '象牙白试样', closed=True, reverse=side < 0)
    batch.face(rows[0], '象牙白试样')
    batch.face(rows[-1], '象牙白试样')


def chin_beard(batch):
    sections = [
        (-.127, .004, -.139, .002), (-.124, .014, -.140, .007),
        (-.119, .021, -.141, .010), (-.112, .027, -.139, .014),
        (-.102, .028, -.139, .014), (-.094, .023, -.142, .011),
        (-.086, .018, -.145, .008), (-.080, .006, -.148, .004)]
    rows = []
    for j, (z, a, y, b) in enumerate(sections):
        row = []
        for i in range(64):
            t = i * tau / 64
            fur = 1 + .084 * cos(15 * t + 2.2 * j / 8) + .062 * sin(23 * t - .35 * j)
            row.append((a * cos(t), y + b * sin(t) * fur, z + .005 * cos(t) ** 2 + .0012*cos(12*t)))
        rows.append(row)
    batch.grid(rows, '象牙白试样', closed=True)
    batch.face(rows[0][::-1], '象牙白试样')
    batch.face(rows[-1], '象牙白试样')


def build(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    vertices, faces = import_head(source)
    material('象牙白试样', '#ded6c4', .48)
    batch = Batch()
    batch.mesh([sculpt(v) for v in vertices], faces, '象牙白试样', smooth=True)
    for side in (-1, 1):
        center = sculpt((side * .03214, -.12465, 0))
        batch.ball(center, (.0128, .0122, .01165), '象牙白试样', n=32, rings=20)
        # 眼仁仅靠浅刻环成形，保持石雕单色。
        x, y, z = center
        points = [(x + .0046 * cos(tau * i / 32), y - .01129,
                   z + .00045 + .0046 * sin(tau * i / 32)) for i in range(32)]
        batch.tube(points, .00044, '象牙白试样', closed=True)
        moustache(batch, side)
    chin_beard(batch)
    obj = batch.finish('列宁 • 南端白石半身像')
    mesh = obj.data
    # 分别给头部和颈部设置姿态权重，避免颈根与衣领脱开。
    for v in mesh.vertices:
        p = v.co + Vector((0, .048, 0))
        t = max(0., min(1., (p.z + .186) / .092))
        p = Matrix.Rotation(-.117 * t, 3, 'Z') @ Matrix.Rotation(-.056 * t, 3, 'X') @ p
        v.co = Vector((2.22 * p.x, 2.14 * p.y, 2.17 * p.z))
    mesh.update()
    mesh.materials.clear()
    mesh.name = '南端石雕 • 白大理石造像'
    mesh['说明'] = '据本站南墙正面及仰视照片调整，非现场扫描。解剖底网 Blender Studio，CC0。'
    bpy.data.libraries.write(str(HERE / 'portrait.blend'), {mesh}, fake_user=True, compress=True)
    print('石雕顶点、面', len(mesh.vertices), len(mesh.polygons))


if __name__ == '__main__':
    build(Path(sys.argv[sys.argv.index('--') + 1]))
