"""用 Blender 5.3 后台运行，重建可独立渲染的共青团站。
blender --background --factory-startup --python-exit-code 1 --python scripts/build.py
默认生成正式项目。传入 -- --draft 可仅构建已有模块供制作中检查。
"""
import sys, os, time, importlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit import *
import shell,surfaces,luminaires

def args():
    return sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []

def setup(scene):
    scene.render.engine='CYCLES'
    scene.render.resolution_x=3840
    scene.render.resolution_y=2160
    scene.render.resolution_percentage=100
    scene.render.fps=24
    scene.render.use_sequencer=False
    scene.render.use_persistent_data=True
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.color_depth='16'
    scene.render.image_settings.compression=24
    scene.render.filepath='//Frames/Komsomolskaya_'
    scene.render.use_file_extension=True
    scene.render.film_transparent=False
    scene.frame_start=1;scene.frame_end=1440
    scene.cycles.samples=48
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.035
    scene.cycles.max_bounces=5
    scene.cycles.diffuse_bounces=3
    scene.cycles.glossy_bounces=2
    scene.cycles.transmission_bounces=3
    scene.cycles.transparent_max_bounces=5
    scene.cycles.use_light_tree=True
    scene.cycles.sample_clamp_indirect=4.5
    scene.cycles.blur_glossy=1.0
    scene.cycles.caustics_reflective=False
    scene.cycles.caustics_refractive=False
    scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.denoising_use_gpu=True
    scene.cycles.use_animated_seed=False
    scene.cycles.device='GPU'
    scene.world=bpy.data.worlds.new('封闭地下空间')
    scene.world.color=(.0,.0,.0)
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - High Contrast'
    scene.view_settings.exposure=.09
    scene.view_settings.use_white_balance=True
    scene.view_settings.white_balance_temperature=4690
    scene.view_settings.white_balance_tint=7.5
    scene.unit_settings.system='METRIC'
    bpy.context.preferences.filepaths.save_version=0
    lens_response(scene)

def lens_response(scene):
    # 微弱的高光散射，只取超过漫反射白的发光部分。
    g=bpy.data.node_groups.new('镜头 • 灯筒高光响应','CompositorNodeTree')
    g.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    a=g.nodes.new('CompositorNodeRLayers');a.location=(-360,90)
    a.scene=scene
    n=g.nodes.new('CompositorNodeGlare');n.location=(0,90)
    n.inputs['Type'].default_value='Fog Glow'
    n.inputs['Quality'].default_value='High'
    n.inputs['Threshold'].default_value=1.8
    n.inputs['Smoothness'].default_value=.58
    n.inputs['Size'].default_value=.23
    n.inputs['Strength'].default_value=.13
    out=g.nodes.new('NodeGroupOutput');out.location=(270,90)
    g.links.new(a.outputs['Image'],n.inputs['Image'])
    g.links.new(n.outputs['Image'],out.inputs[0])
    scene.compositing_node_group=g
    scene.render.compositor_device='GPU'

def temporary_camera(scene):
    collection('摄影机')
    camera=bpy.data.cameras.new('定标')
    obj=link(bpy.data.objects.new('定标',camera))
    obj.location=(0,-48,1.56)
    obj.rotation_euler=Vector((0,1,.14)).to_track_quat('-Z','Y').to_euler()
    camera.lens=22;scene.camera=obj

def still_albums(main):
    """同一组建筑和灯具，独立的摄影机切点。竖幅无须手工交换宽高。"""
    from render import still_camera
    landscapes=[
        ('axis','中厅纵轴'),('reverse','从南向北'),('hero','换乘口上方'),
        ('rail','库尔斯克方向站台'),('profile','横看柱廊'),('capital','八角柱头'),
        ('lampclose','十六枝大吊灯'),('star','北侧红星前厅'),('lenin','南端弧墙'),
        ('escalator','站台换乘口'),('hallway','瓷砖通廊'),('bank','四带斜井')]
    titles=['涅夫斯基','顿斯科伊','米宁和波扎尔斯基','苏沃洛夫',
            '库图佐夫','列宁向赤卫队员演说','苏军在国会大厦前','祖国母亲']
    panels=[(f'artwork{index:02}',title) for index,title in enumerate(titles,1)]
    for portrait,shots in [(False,landscapes),(True,panels)]:
        album=bpy.data.scenes.new('03　镶嵌画 · 8 幅仰拍' if portrait else '02　摄影集 · 12 个机位')
        setup(album)
        for group in main.collection.children:
            if any(o.type!='CAMERA' for o in group.all_objects):
                album.collection.children.link(group)
        for ob in main.collection.objects:
            if ob.type!='CAMERA':
                album.collection.objects.link(ob)
        album.world=main.world
        album.frame_end=len(shots)
        album.render.use_motion_blur=False
        album.cycles.samples=44 if portrait else 68
        album.cycles.adaptive_threshold=.033 if portrait else .028
        album.render.filepath='//Frames/'+('Mosaics/Artwork_' if portrait else 'Stills/Station_')
        for index,(key,text) in enumerate(shots,1):
            album.render.resolution_x=3840
            album.render.resolution_y=2160
            ob=still_camera(album,key)
            ob.name=f'{index:02d} · {text}'
            ob.data.name=ob.name
            ob['取景编号']=key
            album.timeline_markers.new(ob.name,frame=index).camera=ob
        album.camera=min(album.timeline_markers,key=lambda m:m.frame).camera
        album.frame_set(1)
        assert {ob for ob in album.objects if ob.type!='CAMERA'}=={ob for ob in main.objects if ob.type!='CAMERA'}

def snapshot(scene,path,pack=False):
    scene.frame_set(1)
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                v=a.spaces.active
                v.clip_end=600
                v.overlay.show_overlays=False
                v.shading.color_type='MATERIAL'
                v.shading.show_cavity=True
                v.shading.cavity_type='WORLD'
                v.region_3d.view_perspective='CAMERA'
                v.region_3d.view_camera_zoom=4
    if pack:
        bpy.ops.file.pack_all()
        # Blender 保存时只自动重映射图像路径，内嵌副本还保留打包前的路径。
        for image in bpy.data.images:
            for packed in image.packed_files:
                packed.filepath=bpy.path.relpath(packed.filepath,start=str(path.parent))
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=True)

def main():
    t=time.monotonic()
    (ROOT/'work').mkdir(exist_ok=True)
    (ROOT/'delivery').mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='01　Комсомольская  ·  Кольцевая линия'
    setup(scene)
    flags=args(); draft='--draft' in flags
    todo=flags[flags.index('--modules')+1:] if '--modules' in flags else ['platforms','stucco','masterpieces','transfer','termini','camera']
    holes=[(-2.28,2.28,-26.65,-14.6),(-2.28,2.28,16.35,28.4)]
    if 'transfer' in todo:
        from transfer import HOLES
        holes=HOLES
    def show(stage):
        print('STAGE',stage,round(time.monotonic()-t,2),'s',len(bpy.data.objects),'objects',sum(len(m.polygons) for m in bpy.data.meshes),'faces',flush=True)
    surfaces.prepare();show('materials')
    shell.build(holes);show('frame')
    luminaires.build();show('chandeliers')
    for name in todo:
        collection(name)
        module=importlib.import_module(name)
        module.build()
        show(name)
    if not scene.camera: temporary_camera(scene)
    if not draft:
        still_albums(scene)
        audio=ROOT/'delivery'/'Ambience_48k.wav'
        if audio.is_file():
            editor=scene.sequence_editor_create()
            strip=editor.strips.new_sound('地下声场 • 60 秒',str(audio),channel=1,frame_start=1)
            if strip.sound.packed_file is None:
                strip.sound.pack()
        # 只嵌入公开的署名说明，避免将本地工作笔记一并打包。
        credits=bpy.data.texts.new('CREDITS.md')
        credits.write((ROOT/'CREDITS.md').read_text(encoding='utf-8'))
    name='draft.blend' if draft else 'Komsomolskaya.blend'
    if '--name' in flags:name=flags[flags.index('--name')+1]
    snapshot(scene,ROOT/('work' if draft else 'delivery')/name,not draft)
    show('saved')
if __name__=='__main__':main()
