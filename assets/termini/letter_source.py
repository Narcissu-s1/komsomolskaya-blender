"""把经照片确认的站内牌面文字烘焙为网格，仅需在改字时用 Blender 运行。"""
import json
from pathlib import Path
import bpy


def outlines():
    font_path = Path(bpy.utils.resource_path('LOCAL')) / 'datafiles/fonts/Inter.woff2'
    font = bpy.data.fonts.load(str(font_path), check_existing=True)
    words = {}
    for text in ['Полиция','Police','Комсомольская','Komsomolskaya']:
        curve = bpy.data.curves.new(text,'FONT')
        curve.body = text
        curve.font = font
        curve.align_x = 'CENTER'
        curve.align_y = 'CENTER'
        curve.resolution_u = 6
        label = bpy.data.objects.new(text,curve)
        bpy.context.collection.objects.link(label)
        graph = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(label.evaluated_get(graph))
        words[text] = [[[round(v.co.x,6),round(v.co.y,6)] for v in me.vertices],
                       [list(f.vertices) for f in me.polygons]]
        bpy.data.objects.remove(label,do_unlink=True)
        bpy.data.curves.remove(curve)
    Path(__file__).with_name('labels.json').write_text(
        json.dumps(words, ensure_ascii=False, separators=(',',':')),'utf-8')


if __name__ == '__main__':
    outlines()
