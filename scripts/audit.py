"""从重新打开的项目核对打包资产及所有机位到实体网格的最短距离。"""
import bpy
import csv
import json
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[1]
(root/'work').mkdir(exist_ok=True)
sc=bpy.context.scene
deps=bpy.context.evaluated_depsgraph_get()
markers=sorted(sc.timeline_markers,key=lambda m:m.frame)
files=[img for img in bpy.data.images if img.source=='FILE' and img.users]
external=[img.name for img in files if img.packed_file is None]
fonts=[f.name for f in bpy.data.fonts if f.users and f.filepath!='<builtin>' and not f.packed_file]
sounds=[x.name for x in bpy.data.sounds if x.users and not x.packed_file]
camera_frames=[]
rotations=[]
assert len({m.camera.name for m in markers})==1
assert len([o for o in sc.objects if o.type=='CAMERA'])==1
assert [m.frame for m in markers]==[1,217,601,817,985,1273]
for i,mark in enumerate(markers):
    end=markers[i+1].frame if i+1<len(markers) else sc.frame_end+1
    ob=mark.camera
    for f in range(mark.frame,end):
        sc.frame_set(f)
        assert sc.camera==ob,(sc.camera.name,mark.name,f)
        camera_frames.append((f,i+1,tuple(ob.matrix_world.translation)))
        rotations.append(tuple(ob.rotation_euler))
assert len(camera_frames)==1440
sc.frame_set(1)
# 用世界坐标包围盒排除不可能更近的物体。同一网格实例共享局部加速结构。
records=[]
boxes=[]
for ob in sc.objects:
    if ob.type not in {'MESH','CURVE','FONT'} or ob.hide_render: continue
    evaluated=ob.evaluated_get(deps)
    M=evaluated.matrix_world.copy()
    bound=np.array([M@Vector(p) for p in evaluated.bound_box])
    low,high=bound.min(0),bound.max(0)
    boxes.append((low,high))
    scale=np.array(M.to_scale())
    single=np.ptp(scale)<.00001 and np.min(scale)>1e-7
    records.append((ob,M.inverted_safe(),float(scale[0]) if single else None))
low,high=np.array(boxes).transpose(1,0,2)
trees={}
closest=[]
for frame,index,point in camera_frames:
    distances=np.linalg.norm(np.maximum(np.maximum(low-point,np.array(point)-high),0),axis=1)
    best=3.
    nearest=''
    candidates=np.flatnonzero(distances<best)
    for k in candidates[np.argsort(distances[candidates])]:
        if distances[k]>=best:break
        ob,inv,scale=records[k]
        key=ob.data.as_pointer() if scale else ob.as_pointer()
        if key not in trees:
            if scale:
                trees[key]=BVHTree.FromObject(ob,deps)
            else:
                ev=ob.evaluated_get(deps)
                mesh=ev.to_mesh()
                trees[key]=BVHTree.FromPolygons([ev.matrix_world@v.co for v in mesh.vertices],[tuple(face.vertices) for face in mesh.polygons])
                ev.to_mesh_clear()
        pt=inv@Vector(point) if scale else Vector(point)
        hit,_,_,dist=trees[key].find_nearest(pt,best/(scale or 1))
        if hit is not None and dist*(scale or 1)<best:
            best=dist*(scale or 1)
            nearest=ob.name
    closest.append((frame,index,round(best,5),nearest))
assert min(row[2] for row in closest)>.25, min(closest,key=lambda x:x[2])
with (root/'work/网格净距.csv').open('w',encoding='utf-8-sig',newline='') as file:
    writer=csv.writer(file)
    writer.writerow(['帧','镜头','到最近实体的距离 m','对象'])
    writer.writerows(closest)
# 同一个镜头的全部相邻帧均参与统计，包含所有章节交界。
positions=np.array([r[2] for r in camera_frames])
lengths=np.linalg.norm(np.diff(positions,axis=0),axis=1)
turns=np.linalg.norm(np.degrees(np.diff(np.array(rotations),axis=0)),axis=1)
assert lengths.max()<.080 and turns.max()<.7
continuous_camera=dict(camera=sc.camera.name,unique_cameras=1,lens=sc.camera.data.lens,
    transitions=len(lengths),length_m=float(lengths.sum()),max_speed_m_s=float(lengths.max()*24),
    max_angle_deg_s=float(turns.max()*24),max_step_m=float(lengths.max()),max_turn_deg=float(turns.max()),
    chapter_steps_m=[float(lengths[m.frame-2]) for m in markers[1:]])
table={
    'continuous_camera':continuous_camera,
    'version':bpy.app.version_string,
    'res':[sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage],
    'samples':sc.cycles.samples,'fps':sc.render.fps,'frames':len(closest),
    'camera_markers':[[mark.name,mark.frame] for mark in markers],
    'nearest_by_shot':[min([a for a in closest if a[1]==i],key=lambda row:row[2]) for i in range(1,7)],
    'scene_objects':len(sc.objects),'mesh_data':len(bpy.data.meshes),
    'polygons_unique':sum(len(mesh.polygons) for mesh in bpy.data.meshes),
    'polygons_with_instances':sum(len(ob.data.polygons) for ob in sc.objects if ob.type=='MESH'),
    'materials':len(bpy.data.materials),'lights':len([o for o in sc.objects if o.type=='LIGHT']),
    'image_count':len(files),'unpacked_images':external,'external_fonts':fonts,
    'sound_count':len(bpy.data.sounds),'external_sounds':sounds,
    'linked_libraries':[library.filepath for library in bpy.data.libraries],
}
if len(bpy.data.scenes)>1:
    # 两本取景册沿用主场景的同一批物体，仅摄影机、帧数和出图设置不同。
    shared={ob for ob in sc.objects if ob.type!='CAMERA'}
    books=[]
    for name,size,n in [('02',(3840,2160),12),('03',(2560,3840),8)]:
        album=next(item for item in bpy.data.scenes if item.name.startswith(name))
        assert {o for o in album.objects if o.type!='CAMERA'}==shared
        assert (album.render.resolution_x,album.render.resolution_y)==size
        assert len(album.timeline_markers)==album.frame_end==n
        assert album.frame_start==1 and not album.render.use_motion_blur
        assert all(node.scene==album for node in album.compositing_node_group.nodes if node.type=='R_LAYERS')
        items=[]
        for mark in sorted(album.timeline_markers,key=lambda m:m.frame):
            album.frame_set(mark.frame)
            assert album.camera==mark.camera
            items.append(dict(frame=mark.frame,name=mark.name,view=mark.camera['取景编号'],
                              location=list(mark.camera.location),lens_mm=mark.camera.data.lens))
        album.frame_set(1)
        books.append(dict(name=album.name,size=size,views=items,shared_objects=len(shared)))
    table['albums']=books
    sc.frame_set(1)
(root/'work/audit.json').write_text(json.dumps(table,ensure_ascii=False,indent=2),encoding='utf8')
print('AUDIT',json.dumps(table,ensure_ascii=False))
if Path(bpy.data.filepath).name=='Komsomolskaya.blend':
    assert not (external or fonts or sounds or bpy.data.libraries)
    assert all(p.filepath.startswith('//') for image in files for p in image.packed_files)
    assert 'CREDITS.md' in bpy.data.texts
