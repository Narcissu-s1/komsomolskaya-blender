"""轨旁墙、列车运行空间、站名字模、木椅及站台末端。"""
from kit import *
from shell import WALL,COLUMNS,vein,cubic,side_z
from random import Random
from math import sqrt
from surfaces import image_node,wire,patina
rng=Random(19520130)

def outlines():
    # 由 2022-08-23 正摄站名逐字描绘。下面以字高 32 为单位。
    def oval(cx,cy,rx,ry):
        return [(cx+rx*x,cy+ry*y) for x,y in circle(44)]
    glyphs={
        'К': [[(0,0),(8,0),(8,13.6),(11.3,16.6),(20.4,0),(29,0),(16.5,21.6),(29,32),(20.7,32),(8,20.5),(8,32),(0,32)]],
        'О': [oval(15,16,15,16.2),oval(15,16,7.35,11.15)[::-1]],
        'М': [[(0,0),(6.4,0),(6.4,22),(16,9.8),(25.4,22),(25.4,0),(32,0),(32,32),(24.5,32),(16,20.2),(7.3,32),(0,32)]],
        'С': [[(14.6+15.3*cos(.37+i*(tau-.74)/40),16+16*sin(.37+i*(tau-.74)/40)) for i in range(41)]+[(15.2+8.2*cos(-.407-i*(tau-.814)/38),16+11.2*sin(-.407-i*(tau-.814)/38)) for i in range(39)]],
        'Л': [[(-1,0),(6.2,0),(14.9,24.4),(22.6,0),(31.2,0),(20,32),(10.1,32)]],
        'Ь': [[(0,0),(15.1,0)]+cubic([(15.1,0),(31,0),(30.5,19.1),(15.1,19.1)],18)[1:]+[(7.3,19.1),(7.3,32),(0,32)],
              [(7.3,5.1),(7.3,14.4)]+cubic([(13.4,14.4),(21,14.4),(21.7,5.1),(13.3,5.1)],14)],
        'А': [[(0,0),(7.7,0),(10.2,7.6),(20.8,7.6),(23.2,0),(31.6,0),(20.2,32),(11.4,32)],[(11.7,12.3),(15.5,24.1),(19.1,12.3)]],
        'Я': [[(0,0),(8.8,0),(16.9,10.8),(22,10.8),(22,0),(30,0),(30,32),(12.5,32)]+cubic([(12.5,32),(-2,32),(-3.1,14),(9.2,11.6)],15)[1:],
              [(21.8,15.6),(14.9,15.6)]+cubic([(14.9,15.6),(5.6,15.6),(5.7,27),(14.8,27)],14)[1:]+[(21.8,27)]]}
    return glyphs

def nameplate():
    cv=bpy.data.curves.new('КОМСОМОЛЬСКАЯ • по фотографии 23.08.2022','CURVE')
    cv.dimensions='2D';cv.resolution_u=2;cv.fill_mode='BOTH'
    cv.extrude=.0105;cv.bevel_depth=.00195;cv.bevel_resolution=3
    glyphs=outlines()
    width=.00563
    for ch,x in zip('КОМСОМОЛЬСКАЯ',[0,42,91,142,188,235,287,334,381,425,474,516,563]):
        for stroke in glyphs[ch]:
            sp=cv.splines.new('POLY');sp.points.add(len(stroke)-1)
            for p,(u,v) in zip(sp.points,stroke):
                p.co=((x+u-296.5)*width,(v-16)*width,0,1)
            sp.use_cyclic_u=True
    cv.materials.append(patina('铸铜站名','#907947',.183,.395,18,.34,.775))
    return cv

def facing_course(b,s,k):
    # 2022-08-23 站名正摄照片。按铜字 593 像素的总宽换算局部石板缝线。
    joints=[
        [0,119,247,304,419,536,625,699,814,900],
        [0,45,97,241,428,497,570,735,830,900],
        [0,78,150,200,304,383,544,679,865,900],
        [0,116,290,360,484,561,671,784,900],
        [0,125,338,549,707,900],
        [0,166,244,364,457,590,711,824,900]]
    palette=[
        [8,10,11,4,5,8,6,3,11],
        [4,6,5,8,3,6,0,5,6],
        [5,7,8,6,3,11,5,1,4],
        [7,2,3,8,0,5,7,4],
        [1,0,5,7,3],
        [7,8,4,0,11,3,1,4]]
    def tile(a,c,mat):
        if c-a<.015:return
        b.box((s*(WALL+.025),s*(a+c)*.5,.275+(k+.5)*.454),(.05,c-a-.0027,.4518),mat,.0014)
    def fill(a,c):
        while a<c-.005:
            width=min(c-a,rng.choice([.45,.625,.75,.9,1.05,1.22]))
            if c-a-width<.23:width=c-a
            tile(a,a+width,vein())
            a+=width
    prev=-76.5
    for center in range(-72,73,18):
        cuts=[center+(x-446)*.00563 for x in joints[k]]
        fill(prev,cuts[0])
        for l,r,idx in zip(cuts,cuts[1:],palette[k]):
            tile(l,r,vein(idx))
        prev=cuts[-1]
    fill(prev,76.5)

def wall_panels():
    collection('05 轨道壁 • 手描古铜站名与线路图')
    letters=nameplate()
    for s in (-1,1):
        b=Batch()
        b.box((s*(WALL+.09),0,1.594),(.16,154,3.03),'阴缝')
        b.box((s*(WALL+.088),0,-.631),(.15,154,1.50),'阴缝')
        for k in range(6): facing_course(b,s,k)
        for k in range(102):
            y=-75.75+k*1.5
            b.box((s*(WALL-.012),y,3.02),(.099,1.498,.129),'marble',.007)
            b.box((s*(WALL-.024),y,2.944),(.056,1.497,.031),'cream',.004)
            b.box((s*(WALL-.04),y,.169),(.135,1.498,.213),'black',.009)
            b.box((s*(WALL-.056),y,.076),(.168,1.497,.034),'black',.004)
            b.box((s*(WALL-.071),y,-.14),(.211,1.497,.404),'black',.008)
            b.box((s*(WALL-.147),y,-.641),(.36,1.496,.626),'black',.009)
            b.box((s*(WALL-.195),y,-1.108),(.43,1.496,.336),'混凝土',.006)
        for i in range(13):
            x=s*(WALL-.355);y=-72+i*12
            b.box((x,y,-.84),(.069,.112,.225),'iron',.01)
        for y in range(-72,73,18):
            ob=link(bpy.data.objects.new('КОМСОМОЛЬСКАЯ',letters))
            ob.location=(s*(WALL-.023),y,1.728)
            ob.rotation_euler=(pi/2,0,-s*pi/2)
        b.finish('月台轨旁墙 • 浅米石板与深色勒脚')
        b=Batch()
        key='Kurskaya' if s>0 else 'Mira'
        m=material('线路图 • '+key,'#f7f7f7',.48)
        tex=image_node(m,ROOT/'assets'/'wayfinding'/(key+'.png'),None,box=False)
        wire(m,tex,m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
        for y in (-45,-9,9,45):
            b.box((s*(WALL-.035),y,1.702),(.065,5.67,.46),'iron',.011)
            b.face([(s*(WALL-.069),y-s*w,z) for w,z in [(-2.828,1.484),(2.828,1.484),(2.828,1.92),(-2.828,1.92)]],m,[(0,0),(1,0),(1,1),(0,1)])
        for y in (-58.5,-22.5,22.5,58.5):
            # 实景中矩形检修门的铜菱格。
            b.box((s*(WALL-.026),y,1.62),(.045,1.168,2.155),'bronze',.009)
            b.box((s*(WALL-.064),y,1.62),(.04,1.012,2.005),'绝缘黑',.008)
            for side in (-1,1):
                b.box((s*(WALL-.095),y+side*.504,1.62),(.044,.036,2.035),'brass',.006)
                b.box((s*(WALL-.093),y,1.62+side*.997),(.045,1.04,.048),'brass',.007)
                for j in range(-5,6):
                    v=j*.325
                    q1=max(-.49,(-.983-v)/1.53);q2=min(.49,(.983-v)/1.53)
                    if q1<q2:
                        b.cyl((s*(WALL-.109),y+side*q1,1.62+v+1.53*q1),(s*(WALL-.109),y+side*q2,1.62+v+1.53*q2),.013,'brass',8)
            b.box((s*(WALL-.115),y,1.62),(.054,.028,2.02),'bronze',.004)
        b.finish('门扇铜格 • 横向导览')

def track():
    collection('05B 行车区 • 钢轨、枕木、洞口与时钟')
    for s in [-1,1]:
        b=Batch();center=s*9.75
        b.box((center,0,-1.384),(4.41,197,.284),'混凝土')
        b.box((center,0,-1.24),(.403,197,.036),'绝缘黑')
        for dx in [-.798,.798]:
            for z,width,h,key in [(-1.005,.147,.02,'iron'),(-.943,.024,.104,'iron'),(-.885,.071,.042,'iron'),(-.858,.065,.022,'steel')]:
                b.box((center+dx,0,z),(width,197,h),key,.005)
        b.box((s*8.435,0,-.68),(.154,155,.144),'iron',.006)
        b.box((s*8.435,0,-.597),(.18,155,.038),'grout',.013)
        for k in range(-160,161):
            y=k*.575
            b.box((center,y,-1.118),(2.674,.218,.187),'旧枕木',.008)
            for d in (-1,1):
                x=center+d*.798
                b.box((x,y,-1.024),(.298,.16,.022),'iron',.004)
                for q in (-1,1):
                    b.cyl((x+q*.109,y,-1.017),(x+q*.109,y,-.974),.025,'iron',6)
            if k%6==0:
                b.box((s*8.3,y,-.68),(.344,.079,.06),'iron')
        for z in (-.896,-.96):
            b.cyl((s*11.543,-77,z),(s*11.543,77,z),.014,'rubber',10)
        b.finish('钢轨 • 1,520 mm 内距')
        for end in (-1,1):
            b=Batch()
            y=end*76.45
            # 站台端墙保留真实的轨道开口。
            b.box((s*7.03,y,1.48),(2.13,.45,3.84),'marble',.014)
            b.box((s*7.032,y,.09),(2.156,.5,.187),'black',.01)
            b.box((s*11.695,y,1.05),(.658,.445,4.57),'混凝土',.01)
            rows,throat=[],[]
            for x in [6.03+(WALL-6.03)*i/84 for i in range(85)]:
                az=3.22+.49*sqrt(max(0,1-((x-9.75)/1.688)**2))
                rows.append([(s*x,y-end*.21,min(az,side_z(x))), (s*x,y-end*.21,side_z(x)+.09)])
                if 7.86 < x < 11.59:
                    # 在混凝土口与第一环衬砌之间起拱，略插入两侧支座。
                    back=.853+2.804*sqrt(max(0,1-((x-9.75)/2.49)**2))
                    throat.append([(s*x,y-end*.21,min(az,side_z(x))+.024),
                                   (s*x,y+end*.215,back-.03)])
            b.grid(rows,'plaster',smooth=False)
            b.grid(throat,'混凝土',smooth=False)
            b.box((center,end*86.39,-1.38),(5.125,21.85,.262),'混凝土')
            b.box((s*5.51,end*84.5,1.81),(1.069,16,5.3),'grout')
            for step in range(39):
                y1=y+end*step*.55
                b.grid([[(center+2.49*cos(pi*j/44),yy,.853+2.804*sin(pi*j/44)) for j in range(45)] for yy in [y1,y1+end*.55]],'混凝土')
                for q in (-1,1):
                    b.box((center+q*2.49,y1,.03),(.16,1.08,2.58),'混凝土')
            b.box((center,end*97,.8),(6,.15,6),'绝缘黑')
            b.box((s*7.22,y-end*.256,1.29),(1,.091,2.4),'iron',.014)
            b.box((s*7.22,y-end*.314,1.29),(.899,.031,2.31),'steel',.005)
            for q in (-1,1):
                b.box((s*(7.22+.394*q),y-end*.338,1.37),(.033,.042,.211),'rubber',.005)
            b.finish('隧道上缘与站台尽端')
            clock_board(s,end)

def clock_board(s,end):
    # 停运时保留时钟，暗色区间计时器不模拟到发。
    led=material('点阵琥珀','#ff8c26',.37,0,3)
    b=Batch(); x=s*9.28;y=end*76.095;z=4.025
    b.box((x,y,z),(2.21,.221,.408),'rubber',.019)
    for d in [-1,1]:
        b.cyl((x+d*.74,y,z+.15),(x+d*.74,y,4.83),.015,'iron',10)
    for i,ch in enumerate('02:17'):
        xx=x+end*(i-2)*.18
        seg={'0':'abcdef','1':'bc','2':'abdeg','7':'abc'}
        if ch==':':
            for h in [-.045,.045]:
                b.ball((xx,y-end*.118,z+h),(.012,.009,.012),led,8,5)
            continue
        for j,(u,v,w,h) in enumerate([(0,.111,.091,.016),(.054,.055,.016,.096),(.054,-.055,.016,.096),(0,-.111,.091,.016),(-.054,-.055,.016,.096),(-.054,.055,.016,.096),(0,0,.091,.016)]):
            b.box((xx+u*end,y-end*.118,z+v),(w,.012,h),led if 'abcdefg'[j] in seg[ch] else 'grout',.003)
    b.finish('静态电子时钟 • 停运时段')

def benches():
    collection('05C 站台家具 • 长椅')
    b=Batch()
    for i in range(7):
        b.box(((i-3)*.078,0,.489),(.074,2.84,.048),'wood',.006)
    for y in [-1.198,0,1.198]:
        b.box((0,y,.451),(.56,.05,.04),'iron',.006)
        for t in (-1,1):
            pts=cubic([(.153*t,.451),(.159*t,.261),(.145*t,.105),(.198*t,.065),(.254*t,.014),(.279*t,.124),(.226*t,.107)],9)
            b.tube([(x,y,z) for x,z in pts],.021,'iron',10)
            b.box((t*.179,y,.019),(.136,.069,.038),'iron',.007)
        b.tube([(-.189,y,.064),(0,y,.046),(.189,y,.064)],.018,'iron',10)
        for i in [-2,2]:
            b.cyl((i*.078,y,.511),(i*.078,y,.515),.007,'brass',10)
    ob=b.finish('木板长凳')
    array(ob,[(s*5.46,y,0) for s in (-1,1) for y in (-63,-36,-9,9,36,63)])

def build():
    wall_panels()
    track()
    benches()
