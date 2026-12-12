"""从精修工程直接拍摄巡检用的球面全景，在项目根目录执行。
blender -b delivery/Komsomolskaya.blend --python-exit-code 1 -P scripts/panoramas.py
追加 -- --test 可在 CPU 上快速检查各机位的遮挡与封闭情况，可再加 --gpu 选择 OptiX。
"""
from pathlib import Path
from math import pi
import time
import os
import sys
import json

ROOT=Path(__file__).resolve().parents[1]
# 所有全景中心方向均为 +Y。初看方向和仰角仅控制离线浏览器。
VIEWS=[
    ('vestibule','红星前厅','北楼梯上方','抬头看红星与帆拱，回身就是通往北侧出口的红色通廊。',
     [-.68,-97.89,5.32],124,77),
    ('hall','中厅纵轴','站台层 · 北段','以主吊灯为中心，比较两侧拱券与台阶的衔接。',
     [-.22,-54.61,1.61],1,13),
    ('kurskaya','库尔斯克方向','侧厅与轨道','转向轨旁铜字，再从两根柱子之间回望中厅。',
     [7.05,-38.17,1.59],11,6),
    ('landing','双带扶梯','站台换乘口','沿双带扶梯看向下厅，留意酒红机壳、铜花栏板和机口导向。',
     [2.42,-30.91,1.58],-13,3),
    ('mira','和平大街方向','反向站台','从另一侧站台反向看北端，比较柱间距与小吊灯的位置。',
     [-7.07,38.17,1.59],189,6),
    ('mosaics','涅夫斯基','中厅南段 · 仰视','从白马和旗帜转向两盏相邻的吊灯，再向下看南端立面。',
     [.06,53.24,1.59],0,84),
    ('end','列宁胸像','南端弧墙','仰看国徽拱门与石雕，转过半圈能看到灯环贯穿中厅。',
     [-.10,70.16,1.59],0,18),
    ('passage','换乘下厅','站台层下方','在步行廊入口观察三个拱口和通往站台的两组短扶梯。',
     [15.93,1.371,-4.76],-90,3),
    ('gallery','花砖通廊','地下步行廊','朝转弯方向看，沿途是带贝壳托饰的小拱与黄釉花砖。',
     [25.30,.95,-4.77],90,6),
    ('medallion','纪念章厅','长扶梯下方','先看纪念章墙，再回望四带斜井、岗亭和转入步行廊的侧口。',
     [54.85,-14.202,-4.78],89,14),
    ('incline','四带斜井','梯级上 · 回望下厅','沿三列乳白灯向下看纪念章与岗亭，向上看斜井的收口。',
     [40.588,-21.88,.10],72.54,-22),
    ('upper','四柱换乘厅','上梳板外 · 1 号线方向','在上层平台看红白釉砖、陶质柱头和分流墙。这里是本次复原的外缘。',
     [-18.534,-40.473,33.12],-107.46,1)]

def main():
    import bpy
    from mathutils import Euler
    sys.path.insert(0,str(ROOT/'scripts'))
    from render import gpu
    check='--check' in sys.argv
    quick='--test' in sys.argv or check
    folder=ROOT/('work/pano-check' if check else 'work/pano-test' if quick else 'renders/Panoramas')
    folder.mkdir(exist_ok=True,parents=True)
    sc=bpy.context.scene
    sc.timeline_markers.clear()
    sc.frame_set(1)
    sc.render.use_motion_blur=False
    sc.render.film_transparent=True
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_depth='8'
    sc.render.image_settings.color_mode='RGBA'
    sc.render.resolution_x=3072 if check else 1536 if quick else 5120
    sc.render.resolution_y=sc.render.resolution_x//2
    sc.render.resolution_percentage=100
    sc.cycles.samples=8 if quick else 18
    sc.cycles.adaptive_threshold=.054 if quick else .045
    if check:
        # 第二遍只分析覆盖率，跳过所有间接光、降噪和后期光晕。
        sc.cycles.max_bounces=0
        sc.cycles.use_denoising=False
        sc.render.use_compositing=False
    if quick and '--gpu' not in sys.argv:
        sc.cycles.device='CPU'
        sc.cycles.denoising_use_gpu=False
        sc.render.compositor_device='CPU'
    else:
        gpu(sc)
    cam=bpy.data.cameras.new('巡检 • 等距柱状')
    cam.type='PANO'
    cam.panorama_type='EQUIRECTANGULAR'
    cam.clip_start=.025
    cam.clip_end=570
    ob=bpy.data.objects.new('全景球心',cam)
    sc.collection.objects.link(ob)
    sc.camera=ob
    ob.rotation_euler=Euler((pi/2,0,0))
    for key,title,place,caption,loc,yaw,pitch in VIEWS:
        file=folder/(key+'.png')
        if file.exists() and file.stat().st_mtime>Path(bpy.data.filepath).stat().st_mtime:
            continue
        ob.location=loc
        sc.view_layers[0].update()
        temp=file.with_name('.writing_'+file.name)
        sc.render.filepath=str(temp)
        t=time.monotonic()
        bpy.ops.render.render(write_still=True)
        os.replace(temp,file)
        print('RENDERED',file.name,round(time.monotonic()-t,2),'s',flush=True)
    (folder/'views.json').write_text(json.dumps(VIEWS,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':
    main()
