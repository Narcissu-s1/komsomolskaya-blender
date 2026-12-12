"""在均衡版工程中后台执行，仅提取静态几何和 1,440 帧相机矩阵，不重算光照。"""
from pathlib import Path

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
scene = bpy.context.scene
assert scene.name.startswith('01') and scene.frame_end == 1440
scene.frame_set(1)
deps = bpy.context.evaluated_depsgraph_get()
camera = scene.camera
projection = np.array(camera.calc_matrix_camera(deps, x=3840, y=2160))
# 纹理第一行对应 PNG 的上沿，渲染目标不再上下翻转。
projection[1] *= -1
assert np.allclose(projection[:2, 2], 0)
poses = []
for frame in range(1, scene.frame_end + 1):
    scene.frame_set(frame)
    assert scene.camera == camera
    poses.append(np.array(camera.matrix_world))
scene.frame_set(1)

vertices, triangles, bounds, draws = [], [], [], []
base_vertex = base_index = 0
for obj in scene.objects:
    if obj.type not in {'MESH', 'CURVE', 'FONT'} or obj.hide_render or not obj.visible_camera:
        continue
    evaluated = obj.evaluated_get(deps)
    mesh = evaluated.data if obj.type == 'MESH' else evaluated.to_mesh()
    xyz = np.empty((len(mesh.vertices), 3), dtype='f4')
    ids = np.empty((len(mesh.loop_triangles), 3), dtype='i4')
    mesh.vertices.foreach_get('co', xyz.ravel())
    mesh.loop_triangles.foreach_get('vertices', ids.ravel())
    if obj.type != 'MESH':
        evaluated.to_mesh_clear()
    if not len(ids):
        continue
    matrix = np.array(evaluated.matrix_world, dtype='f4')
    points = xyz @ matrix[:3, :3].T + matrix[:3, 3]
    vertices.append(points)
    triangles.append(ids)
    bounds.append([points.min(axis=0), points.max(axis=0)])
    draws.append([ids.size, 1, base_index, base_vertex, 0])
    base_index += ids.size
    base_vertex += len(points)

print('相机、物体、三角面', len(poses), len(draws), base_index // 3, projection)
np.savez(HERE / 'geometry.npz', projection=projection, poses=poses,
         positions=np.concatenate(vertices), indices=np.concatenate(triangles),
         bounds=np.array(bounds), draws=np.array(draws, dtype='u4'))
