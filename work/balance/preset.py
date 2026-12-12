"""用 Blender 打开交付工程并运行本脚本，单独保存均衡版。"""
from pathlib import Path

import bpy

root = Path(__file__).resolve().parents[2]
project = root / 'Komsomolskaya_Balanced.blend'
if project.exists():
    raise FileExistsError(project)
scene = bpy.context.scene
assert scene.name.startswith('01') and scene.render.engine == 'CYCLES'
scene.cycles.samples = 6
scene.cycles.adaptive_threshold = .043
scene.render.image_settings.color_depth = '8'
scene.render.filepath = '//renders/Balanced/manual/'
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(project), compress=True, copy=True)
