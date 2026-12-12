"""一台全画幅 23.5 mm 摄影机。六个导航标记沿同一条连续轨迹布置。"""
from math import sin, radians, degrees, pi, tau
from bisect import bisect_right
import csv
from kit import ROOT, collection, link
import bpy

FPS = 24
CHAPTERS = [
    (0, 'I   北梯入厅'), (9, 'II  中轴与灯环'), (25, 'III 转向柱廊'),
    (34, 'IV  站台与站名'), (41, 'V   回厅仰看镶嵌画'), (53, 'VI  落回中轴')]
# 秒、到达的位置、该点速度。横穿时从 y=-49.5 进入侧厅，由 -40.5 穿回。
X = [(0,-.43,0), (9,.02,.012), (20,.02,0), (25,.30,.163),
     (29,2.08,.69), (33,5.50,1.18), (34.65,6.91,.418), (36.1,7.12,.012), (38.5,7.02,-.121),
     (41,5.5,-.969), (44,2.40,-.905), (47,.35,-.307), (50,.02,0),
     (55,-.06,0), (60,0,0)]
Y = [(0,-92.80,.61), (2,-90.97,1.07), (7.9,-84.73,1.07), (9,-83.45,1.27),
     (12,-79.33,1.42), (24,-62.15,1.415), (29,-54.68,1.405),
     (33,-49.50,.842), (34.65,-47.96,1.175), (36.1,-46.09,1.318), (38.5,-42.96,1.24),
     (41,-40.50,.565), (44,-39.56,.19), (47,-39.17,.102), (51,-38.81,.106),
     (54,-38.25,.32), (58,-36.43,.37), (60,-36.10,0)]
# 回厅时，让视线先穿过柱间看向梯口，再抬至第六幅画。姿态不使用追踪约束以免翻滚。
PAN = [(0,1.3,0), (9,.05,0), (17,-2.45,0), (23,.3,.64),
       (27,7.5,3.14), (31,21.6,3.32), (34.5,29.5,1.65),
       (36.4,31.8,0), (38.6,18.25,-10.7), (41.7,-17.2,-8.22), (44,-27.5,0),
       (46,-20.6,6.26), (49.5,-.50,1.14), (51.4,0,0), (55,.25,0), (60,0,0)]
TILT = [(0,-6.9,0), (4.8,-3.45,1.0), (10.5,9.5,1.43),
        (15,13.2,0), (20.7,8.65,-.64), (24.8,9.4,.65), (30,6.65,-1.28),
        (35,2.39,-.26), (36.7,2.1,0), (40.6,6.8,1.4), (43,10.65,2.65),
        (46,32.5,10.7), (49.5,64,4.25), (51.1,67.5,0), (52.7,64.1,-4.25),
        (56.1,30.35,-11.32), (58.65,11.66,-2.35), (60,10.65,0)]


def curve(points, t):
    i = max(0,min(len(points)-2,bisect_right(points,(t,float('inf')))-1))
    a, start, speed = points[i]
    b, end, exit_speed = points[i+1]
    u = (t-a)/(b-a)
    return (start+(end-start)*u*u*(3-2*u)
            +(b-a)*u*(1-u)*((1-u)*speed-u*exit_speed))


def ramp(t, span=.36):
    if t <= -span:
        return 0
    if t >= span:
        return t
    return (t+span)**2/(4*span)


def state(t):
    t = max(0,min(60,t))
    x = curve(X,t)
    y = curve(Y,t)
    distance = -83.6-y
    stair = sum(ramp(distance-a)-ramp(distance-a-3.888) for a in (0,5.328))*.155/.324
    z = 1.59+stair+.028*sin(.203*t)
    yaw = curve(PAN,t)
    pitch = curve(TILT,t)
    # 稳定器残余位移以毫米计，停步时逐渐消失。
    drift = min(1,(60-t)*.4) * (.4+.6*min(1,abs(t-51)*.16))
    phase = t*tau*.744
    x += drift*(.0042*sin(phase)+.0057*sin(phase*.312))
    z += drift*(.0022*sin(phase*2+.54)+.0039*sin(phase*.457))
    yaw += drift*.018*sin(phase*.49)
    pitch += drift*.016*sin(phase*.64)
    roll = drift*.026*sin(phase*.38)
    return (x,y,z),(radians(90+pitch),radians(roll),-radians(yaw))


def build():
    sc = bpy.context.scene
    collection('10 摄影 • 一镜到底')
    sc.timeline_markers.clear()
    data = bpy.data.cameras.new('全画幅 • 23.5 mm')
    data.sensor_fit = 'HORIZONTAL'
    data.sensor_width = 36
    data.lens = 23.5
    data.clip_start = .045
    data.clip_end = 440
    data.dof.use_dof = True
    data.dof.aperture_fstop = 6.3
    data.dof.focus_distance = 8
    data.dof.aperture_blades = 9
    data.display_size = .276
    ob = link(bpy.data.objects.new('一镜到底 • 由北梯经站台回望穹顶',data))
    sc.camera = ob
    for second,name in CHAPTERS:
        sc.timeline_markers.new(name,frame=1+second*FPS).camera = ob
    rows = []
    for f in range(0,1442):
        t = (f-1)/FPS
        pos,angles = state(t)
        ob.location = pos
        ob.rotation_euler = angles
        ob.keyframe_insert('location',frame=f)
        ob.keyframe_insert('rotation_euler',frame=f)
        if 1 <= f <= 1440:
            name = next(n for s,n in reversed(CHAPTERS) if s<=t)
            rows.append((f,name,*pos,*map(degrees,angles),data.lens,data.dof.focus_distance))
    sc.frame_set(1)
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = .44
    with (ROOT/'work'/'camera.csv').open('w',newline='',encoding='utf-8-sig') as file:
        writer = csv.writer(file)
        writer.writerow(['帧','镜头','X m','Y m','Z m','X°','Y°','Z°','焦距 mm','焦点 m'])
        writer.writerows(rows)
