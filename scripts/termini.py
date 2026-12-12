"""环线共青团站两端。+Y 为盲端，−Y 经楼梯到帆拱前厅，再沿 −X 转入通廊。"""
import json
from math import asin, ceil, cos, hypot, pi, sin, sqrt, tau
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from kit import Batch, ROOT, area, collection, instance, link, material
from shell import R, U, cubic, vault
from surfaces import bump, multiply, node, patina, stone, wire
from luminaires import main_lamp, rose
from transfer import north_exit
from masterpieces import Relief, acanthus, bezier, join, scroll, shell, spiral
from stucco import wings


ASSETS = ROOT / 'assets' / 'termini'
LABELS = json.loads((ASSETS/'labels.json').read_text('utf-8'))
HALF = 4.92
EDGE = 76.50
WALL = 80.60
EMBLEM = 79.90
STAIR = -83.60
NICHE = -80.04
STEP = .324
RISE = .155
FLIGHT = 12
LANDING = 1.44
LEVEL = 2 * FLIGHT * RISE
FOYER = -98.36
B = 3.28
SPHERE = sqrt(R * R + B * B)
RNG = Random(19520130)


def slab():
    i = RNG.choice([0, 0, 1, 1, 2, 2, 3, 4, 5, 5, 7, 8, 9, 11])
    return f'石材 {i:02}' if i else 'marble'


def paving():
    i = RNG.randrange(9)
    return f'铺地 {i:02}' if i else 'granite'


def linspace(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def floor(batch, y0, y1, z, half=HALF):
    # 中厅的 .76 × .75 米大板在台阶和墙边处裁断。
    xs = [-half] + [i * .76 for i in range(-6, 7) if abs(i * .76) < half-.01] + [half]
    ys = linspace(y0, y1, max(1, round((y1 - y0) / .75)))
    batch.box((0, (y0+y1)/2, z-.101), (2*half, y1-y0, .19), 'grout')
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(ys, ys[1:]):
            batch.box(((a+b)/2, (c+d)/2, z-.029),
                      (b-a-.0023, d-c-.0022, .058), paving(), .0014)


def walls(batch, y0, y1):
    """柱廊之外的两侧石墙及复合线脚，与 shell.arcade 的分层衔接。"""
    count = round((y1-y0)/.87)
    lengths = linspace(y0, y1, count)
    if y0 < NICHE < y1:
        lengths = sorted([q for q in lengths if abs(q-NICHE) > 1.12] +
                         [NICHE-1.01, NICHE, NICHE+1.01])
    for side in (-1, 1):
        # 把端墙贴面的板缝一直收到首末柱背面，避开檐口与柱身外包面。
        end = 1 if y0>0 else -1
        for k in range(2):
            center = end*(74.81+(k+.5)*.845)
            batch.box((side*4.939,center,.11),(.089,.845,.219),'black',.005)
            for i in range(10):
                batch.box((side*4.95,center,.22+(i+.5)*.45),(.06,.843,.4481),slab(),.0012)
        batch.box((side*4.971, (y0+y1)/2, 2.58), (.074, y1-y0, 5.17), 'grout')
        batch.box((side*4.942, (y0+y1)/2, .11), (.095, y1-y0, .22), 'black', .006)
        for a, c in zip(lengths, lengths[1:]):
            for z in range(10):
                if abs(.5*(a+c)-NICHE)<.90 and z<6:
                    continue
                batch.box((side*4.950, (a+c)/2, .22+(z+.5)*.45),
                          (.060, c-a-.002, .4481), slab(), .0012)
        cornice = [(4.935, 4.716, .09, .046, 'marble'), (4.912, 4.767, .11, .052, 'cream'),
                   (4.88, 4.81, .133, .032, '阴缝'), (4.878, 4.852, .151, .052, 'marble'),
                   (4.862, 4.966, .213, .187, '石材 01'), (4.829, 5.073, .234, .037, 'cream'),
                   (4.833, 5.116, .254, .05, '石材 02')]
        joints = linspace(y0, y1, max(1, round((y1-y0)/1.5)))
        for a, c in zip(joints, joints[1:]):
            for x, z, w, h, mat in cornice:
                batch.box((side*x, (a+c)/2, z), (w, c-a-.002, h), mat, .005)
            batch.cyl((side*4.815, a+.001, 4.919), (side*4.815, c-.001, 4.919), .088, 'marble', 18)
            if (a+c)/2 > -86.5:
                batch.box((side*4.798, (a+c)/2, 5.157), (.063, c-a-.012, .024), '沿口光', .005)
    batch.grid([[vault(u, y) for u in linspace(-U, U, 180)] for y in (y0, y1)],
               'yellow', reverse=True)


def red_marble(name,tint,rough,scale,offset):
    """铁红底色上的浅色矿脉沿石块切面延续。"""
    m = stone(name,'Marble007',tint,rough,scale,offset)
    tree = m.node_tree
    bs = tree.nodes['Principled BSDF']
    base = bs.inputs['Base Color'].links[0].from_socket
    tex = next(n for n in tree.nodes if n.type=='TEX_IMAGE' and 'Color' in n.image.name)
    ramp = node(m,'ValToRGB',(-536,811))
    ramp.color_ramp.elements[0].position = .063
    ramp.color_ramp.elements[0].color = (.39,.335,.252,1)
    ramp.color_ramp.elements[1].position = .117
    ramp.color_ramp.elements[1].color = (0,0,0,1)
    wire(m,tex.outputs[0],ramp.inputs[0])
    add = node(m,'VectorMath',(-265,617))
    add.operation = 'ADD'
    wire(m,base,add.inputs[0])
    wire(m,ramp.outputs[0],add.inputs[1])
    wire(m,add.outputs[0],bs.inputs['Base Color'])


def end_materials():
    patina('雕刻白石', '#e5dfd2', .35, .49, 4.8, .034, displace=.0004)
    red_marble('绛褐基座', (.675,.338,.393), .153, (.52,.61,.69), (.34,.51,.12))
    red_marble('萨列季红色石板', (.653,.231,.175), .174, (.48,.54,.43), (.29,.52,.47))
    stone('暖色壁龛', 'Marble018', (1.12,.85,.60), .244, (.59,.68,.58), (.34,.52,.81))
    patina('橄榄铜叶底', '#74602e', .27, .47, 7.5, .25, .46)
    material('前厅壁柜', '#817d71', .38, .32)
    material('前厅窗', '#393b38', .138, .68)
    material('设备红漆', '#943533', .30, .23)
    material('镶嵌灰泥', '#4b302a', .62)
    material('格栅内衬', '#78552a', .59, .13)
    material('通廊槽灯', '#f6eee0', .37, 0, 3)
    material('珐琅白', '#dad8cc', .37, .15)
    material('门牌靛蓝', '#304861', .38, .13)
    plaque = material('建站铭牌', '#382f28', .38, .29)
    tex = node(plaque, 'TexImage', (-760, 370))
    tex.image = bpy.data.images.load(str(ASSETS / 'Antares610_2012_plaque_CC0.jpg'), check_existing=True)
    wire(plaque, tex.outputs[0], plaque.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    m = material('金红珐琅 • 南端拱门', '#a0703b', .293, .381)
    bs = m.node_tree.nodes['Principled BSDF']
    tex = node(m, 'TexImage', (-1110, 410))
    tex.image = bpy.data.images.load(str(ASSETS / 'Antares610_2012_CC0.jpg'), check_existing=True)
    tex.extension = 'EXTEND'
    gamma = node(m, 'Gamma', (-770, 420))
    wire(m, tex.outputs[0], gamma.inputs[0])
    gamma.inputs[1].default_value = .688
    albedo = multiply(m, gamma.outputs[0], (1.21, 1.10, .885), (-505, 420))
    wire(m, albedo, bs.inputs['Base Color'])
    bump(m, tex.outputs[0], .00058, .27)
    for i, color in enumerate(['#c8aa48', '#b19e41', '#d3bc5c', '#deca6b', '#efd16b',
                               '#76522e', '#463228', '#302625', '#54402d', '#795932',
                               '#8b151c', '#63121d', '#b4252e', '#451a1b', '#f5d382']):
        metal = i < 10 or i == 14
        material(f'星芒嵌片 {i:02}', color, .195+.039*(i % 4) if metal else .391,
                 .67 if metal else .19)


def emblem_arch():
    """以国徽实际轮廓建立拱墙，每片玻璃有独立的坡度和灰缝。"""
    b = Batch()
    span, spring = 3.73, 2.685
    radius = (span*span + 2.92**2) / (2*2.92)
    def inside(x):
        return spring + 2.92-radius+sqrt(max(0, radius*radius-x*x)) if abs(x) < span else spring
    def outside(x):
        return 9 - R + sqrt(max(0, R*R-x*x)) if abs(x) <= 4.75 else 5.15

    # 背墙下部为大理石，上部黄色弧形涂饰面后退 70 厘米。
    b.box((0, WALL+.041, 1.35), (9.84, .09, 2.70), 'grout')
    for a in range(12):
        for j in range(5):
            b.box((-4.51+a*.82, WALL-.025, .21+(j+.5)*.457),
                  (.818, .062, .455), slab(), .002)
    b.box((0, WALL-.054, .105), (9.84, .091, .21), 'black', .005)
    for s in (-1, 1):
        x = s*(HALF+span)/2
        b.box((x, (WALL+EMBLEM)/2, 1.348), (HALF-span, WALL-EMBLEM, 2.704), 'marble', .004)
        for j in range(5):
            b.box((x, EMBLEM-.023, .21+(j+.5)*.457), (HALF-span-.002, .055, .455), slab(), .002)
        b.box((x, EMBLEM-.057, .105), (HALF-span, .11, .21), 'black', .005)
        b.box((x, EMBLEM-.034, 2.589), (HALF-span+.03, .118, .181), 'cream', .006)
        b.box((s*(span-.013), (WALL+EMBLEM)/2, 2.588), (.053, .7, .181), 'cream', .008)
    b.box((0, WALL-.068, 2.588), (span*2, .111, .181), 'cream', .008)
    arc = [(x, inside(x)) for x in linspace(-span, span, 116)]
    b.grid([[(x, y, z) for x, z in arc] for y in (EMBLEM, WALL)], 'yellow', reverse=True)
    b.grid([[(x, WALL, 2.65) for x, z in arc], [(x, WALL, z) for x, z in arc]], 'yellow')
    # 背衬与上缘的弧顶相交，封住侧视可见的轮廓。
    edges = linspace(-HALF,-span,25)[:-1]+[x for x,z in arc]+linspace(span,HALF,25)[1:]
    b.grid([[(x, EMBLEM+.001, inside(x)-.003) for x in edges],
            [(x, EMBLEM+.001, outside(x)+.055) for x in edges]], '镶嵌灰泥')
    for sign in (-1,1):
        b.box((sign*(HALF+span)/2,EMBLEM+.106,2.699),(HALF-span+.006,.188,.19),'grout')
    b.finish('南端 • 内凹拱门与石墙')

    def uv(x, t, mirror):
        # 在实物照片中实测的上、下弧边。只补左侧被旧脚手架遮挡的卷草。
        offset = x * 106.9
        px = 970.0 + (abs(offset) if mirror else offset)
        top = 181.5+546-sqrt(max(100, 546**2-offset**2))
        bottom = min(792, 912-sqrt(max(0, 422**2-offset**2)))
        return (px/1920, 1-(top*t+bottom*(1-t))/1280)

    b = Batch()
    for x0, x1 in zip(edges, edges[1:]):
        n = max(2, round((outside((x0+x1)/2)-inside((x0+x1)/2))/.031))
        times = [0] + [(j+RNG.uniform(-.15,.15))/n for j in range(1,n)] + [1]
        for a, c in zip(times, times[1:]):
            points, coords = [], []
            relief = RNG.uniform(.0020, .0036)
            dx, dz = RNG.uniform(-.00082,.00082), RNG.uniform(-.0007,.0007)
            for i, j in [(0,0), (1,0), (1,1), (0,1)]:
                x = x1-.00046 if i else x0+.00046
                t = c-.015/n if j else a+.015/n
                z = inside(x)*(1-t) + outside(x)*t
                points.append((x, EMBLEM-relief+dx*i+dz*j, z))
                coords.append(uv(x, t, x0 < -3.42))
            b.face(points, '金红珐琅 • 南端拱门', coords)
    b.finish('南端 • 贴金玻璃嵌片与国徽')


def stone_bust():
    y = 77.82
    b = Batch()
    for z0, z1, w, d, mat in [
            (0, .33, 1.006, .851, 'black'), (.33, 2.284, .974, .823, '绛褐基座'),
            (2.284, 2.32, 1.025, .851, 'cream'), (2.32, 2.503, 1.049, .876, '雕刻白石'),
            (2.503, 2.965, .967, .805, '绛褐基座')]:
        b.box((0, y, (z0+z1)/2), (w, d, z1-z0), mat, .006)
    # 依正面实拍分出 Л Е Н И Н 五个独立的宽笔画凿字。
    strokes = {
        'Л': [(0, 0, .47, 1), (.47, 1, 1, 0)],
        'Е': [(0, 0, 0, 1), (0, 0, 1, 0), (0, .5, .89, .5), (0, 1, 1, 1)],
        'Н': [(0, 0, 0, 1), (1, 0, 1, 1), (0, .5, 1, .5)],
        'И': [(0, 0, 0, 1), (1, 0, 1, 1), (0, 0, 1, 1)]}
    for index, char in enumerate('ЛЕНИН'):
        for x0, z0, x1, z1 in strokes[char]:
            x, z = (index-2)*.139-.032, 2.378
            a = Vector((x+x0*.064, z+z0*.075))
            c = Vector((x+x1*.064, z+z1*.075))
            v = (c-a).normalized()*.010
            w = Vector((-v.y, v.x))
            corners = [a-v-w, c+v-w, c+v+w, a-v+w]
            b.face([(p.x, y-.4395, p.y) for p in corners], 'brass')
    # 石料自然劈开成斜肩，衣领、领结与胸部共用同一白石。
    def shoulder(x):
        return 3.472 - .089*x + .083*max(0, 1-(x/.37)**2)
    xs = linspace(-.461, .461, 70)
    front = [(x, y-.326, shoulder(x)) for x in xs]
    back = [(x, y+.311, shoulder(x)+.024) for x in xs]
    b.grid([[(x,y-.326,2.965) for x in xs], front], '雕刻白石', smooth=False)
    b.grid([back, [(x,y+.311,2.965) for x in xs]], '雕刻白石', smooth=False)
    rows = []
    for j in range(31):
        v = j/30
        rows.append([(x, y-.326+.637*v, shoulder(x)+v*.024+sin(v*pi)*(
                      .062-.032*abs(x)+RNG.uniform(-.009,.009))) for x in xs])
    b.grid(rows, '雕刻白石')
    for i in (0,-1):
        b.face([rows[j][i] for j in range(31)]+[(xs[i],y+.311,2.965),(xs[i],y-.326,2.965)], '雕刻白石')
    b.lathe((0, y-.003, 3.488), [(.225,0),(.222,.043),(.177,.139),(.148,.154)],
            '雕刻白石', n=36)
    for s in (-1,1):
        b.face([(s*.016,y-.249,3.604),(s*.161,y-.155,3.646),(s*.20,y-.135,3.551),
                (s*.103,y-.262,3.498)], '雕刻白石')
        b.tube([(s*.011,y-.253,3.608),(s*.099,y-.266,3.494),
                (s*.206,y-.144,3.546)], .006, '雕刻白石')
    b.ball((0,y-.254,3.558),(.039,.018,.051),'雕刻白石',14)
    b.finish('列宁 • 斜肩、领口与勒名花岗石基座')
    with bpy.data.libraries.load(str(ASSETS/'portrait.blend'), link=False) as (src, dst):
        dst.meshes = src.meshes
    mesh = dst.meshes[0]
    mesh.materials.append(bpy.data.materials['雕刻白石'])
    head = link(bpy.data.objects.new('列宁 • 白大理石雕像', mesh))
    head.location = (0, y-.021, 3.94)


def south_equipment():
    b = Batch()
    b.box((2.43, WALL-.083, 1.96), (.54, .052, .361), '门牌靛蓝', .005)
    b.box((2.31, WALL-.115, 1.975), (.219, .008, .221), '珐琅白', .002)
    # 收进下沉拱内的小型通风格板和壁面设备。
    b.box((3.33, WALL-.039, 2.93), (.42, .063, .441), 'iron', .01)
    for k in range(15):
        b.box((3.33, WALL-.079, 2.732+k*.027), (.40,.023,.011), 'bronze', .002)
    b.cyl((1.21, WALL-.016, 3.99), (1.21, WALL-.19, 3.99), .034, 'iron')
    b.tube([(1.21,WALL-.15,3.98),(1.28,WALL-.16,3.90),(1.39,WALL-.09,3.93),
            (1.41,WALL-.03,4.016)],.012,'rubber')
    b.box((1.21,WALL-.185,4.048),(.126,.166,.10),'steel',.012)
    b.cyl((1.21,WALL-.26,4.05),(1.21,WALL-.29,4.045),.034,'rubber')
    # 大厅右侧朱红箱和窄配电柜见 2023 年步行录像 05:52。
    b.box((4.665, 77.87, 1.112), (.491, 1.063, 2.224), '设备红漆', .017)
    for s in (-1,1):
        b.box((4.411, 77.87+s*.257, 1.125), (.025,.508,2.133), '设备红漆', .006)
        b.box((4.39, 77.87+s*.072, 1.12), (.012,.02,.114), 'iron', .003)
    b.box((4.82, 77.008, .723), (.183, .514, 1.117), '前厅壁柜', .007)
    b.box((4.724, 77.008, 1.03), (.004, .096, .086), '设备红漆')
    b.cyl((-4.61,78.64,.425),(-4.61,79.16,.425),.392,'iron',36)
    for y in (78.62,79.18):
        b.cyl((-4.57,y-.024,.43),(-4.57,y+.024,.43),.418,'前厅壁柜',48)
        b.cyl((-4.57,y-.03,.43),(-4.57,y+.03,.43),.047,'steel',16)
    b.finish('盲端 • 设备柜与墙面小件')


def south():
    collection('南端 • 金红拱壁与石雕')
    b = Batch()
    floor(b, EDGE, WALL, 0)
    walls(b, EDGE, EMBLEM+.039)
    b.finish('南端 • 石材与筒拱')
    emblem_arch()
    stone_bust()
    south_equipment()
    for s in (-1,1):
        # 端部没有下一盏主灯。模拟最后两段槽灯越过檐唇、落向端壁的宽角分量。
        area('南端 • 檐槽漫射',(s*4.666,74.485,5.209),(s*.277,78.719,3.874),56,3.571,
             (.87,.929,1),'RECTANGLE',.099).visible_glossy=False


def ceiling_grille(y, size):
    """方形进风格栅。八个半菱形为一边，拱面上的铸条、交叉花栓、石膏框各自投影。"""
    relief = Relief()
    w = size/2
    step = w/4
    mat = '橄榄铜叶底'
    samples = np.linspace(-w, w, 97)
    relief.batch.grid([[(x,v,.011) for x in samples] for v in [-w,w]], '格栅内衬')
    for sign in [-1,1]:
        for j in range(-3,4):
            origin = 2*j*step
            a, c = max(-w, origin-w), min(w, origin+w)
            x = np.linspace(a, c, 1+ceil((c-a)/.047))
            line = np.column_stack((x, sign*(x-origin)))
            relief.sweep(line, [(-.037,.009),(-.033,.039),(-.022,.052),(.022,.052),
                                (.033,.039),(.037,.009)], mat='bronze')
            relief.rod(line,.009,.053,mat)
    for j in range(-4,5):
        for k in range(-4,5):
            if (j+k)%2:
                continue
            x, v = j*step, k*step
            for a in np.arange(4)*pi/2:
                relief.bead((x+.042*cos(a),v+.042*sin(a),.066),(.032,.032,.021),'bronze',8)
            relief.bead((x,v,.078),(.047,.047,.036),mat,10)

    # 2012 年正仰照可见两端为窄叶、珠饰卷涡，侧边为展开的贝壳。
    for k in range(4):
        a = k*pi/2
        def q(u, v):
            return np.array((u*cos(a)-(v+w)*sin(a),u*sin(a)+(v+w)*cos(a)))
        profile = [(-.008,.002),(-.003,.043),(.009,.077),(.028,.081),(.039,.065),
                   (.056,.051),(.083,.048),(.096,.062),(.198,.062),(.219,.082),
                   (.237,.113),(.263,.117),(.280,.087),(.284,-.002)]
        relief.sweep(np.linspace(q(-w-.277,0),q(w+.277,0),71),profile)
        if k%2:
            shell(relief,q(0,.359),a+pi/2,.514,1.06,.084,.103,13)
        else:
            acanthus(relief,bezier(q(0,.014),q(0,.29),q(.01,.47),q(0,.891),28),.84,.088)
        for s in (-1,1):
            points = np.array([q(s*(.294+r*cos(t)),.34+r*sin(t))
                               for r,t in zip(np.linspace(.268,.024,52),np.linspace(0,2.38*pi,52))])
            path = join(bezier(q(s*.039,.146),q(s*.27,-.049),q(s*.533,.012),points[0]),points)
            scroll(relief,path,np.linspace(.145,.047,len(path)),.118,.50)
            if k%2:
                acanthus(relief,bezier(q(s*.304,.104),q(s*.653,.024),q(s*.67,.283),
                                      q(s*1.231,.092),31),.65,.062)
            else:
                for m in range(4,36,4):
                    p = points[m]
                    relief.bead((*p,.154),(.026,.026,.022),count=7)
    b = Batch()
    relief.assemble(b, [(1,1)])
    ob = b.finish('镶铜菱格 • 拱顶风口')
    ob.location.y = y


def plaque_niches(b):
    for s in (-1,1):
        for j in range(2):
            for k in range(6):
                b.box((s*4.949, NICHE+(j-.5)*1.01, .22+(k+.5)*.45),
                      (.042,1.008,.448),'暖色壁龛',.001)
        b.box((s*4.884,NICHE,2.914),(.138,2.12,.057),'cream',.007)
        for d in (-1,1):
            y = NICHE+d*1.237
            for h,w,depth,z in [
                    (.065,.543,.159,2.346),(.219,.513,.092,2.488),(.055,.528,.119,2.625),
                    (.067,.551,.134,2.701),(.134,.58,.188,2.810),(.056,.618,.228,2.904)]:
                b.box((s*(4.934-depth/2),y,z),(depth,w,h),slab(),.005)
            b.cyl((s*4.822,y-.28,2.351),(s*4.822,y+.28,2.351),.044,'cream')
    y = NICHE
    b.box((4.902,y,1.851),(.053,.699,.506),'bronze',.006)
    uv = [(x/3840,1-z/2560) for x,z in [(1637,1243),(2146,1243),(2146,882),(1637,885)]]
    b.face([(4.874,y+.346,1.602),(4.874,y-.346,1.602),
            (4.874,y-.346,2.10),(4.874,y+.346,2.10)],'建站铭牌',uv)


def stair_flights():
    b = Batch()
    floor(b, STAIR, -EDGE, 0)
    walls(b, FOYER+B, -EDGE)
    plaque_niches(b)
    run = STEP*FLIGHT
    rise = RISE*FLIGHT
    for flight in range(2):
        start = STAIR-flight*(run+LANDING)
        base = flight*rise
        end = start-run
        # 踏面前缘有约 15 毫米唇口。接缝错开，使接缝和踏步的明暗在斜视时都可辨。
        for i in range(FLIGHT):
            y = start-i*STEP
            z = base+(i+1)*RISE
            b.box((0,y-STEP/2,z/2-.058), (2*HALF,STEP+.001,z+.037),'grout')
            xs = [-HALF]+[j*1.55+.395*(-1)**i for j in range(-3,4)
                          if abs(j*1.55+.395*(-1)**i)<4.78]+[HALF]
            for a,c in zip(xs,xs[1:]):
                x = (a+c)/2
                b.box((x,y-STEP/2+.005,z-.031),(c-a-.002,STEP+.018,.062),paving(),.004)
                b.box((x,y-.012,z-.107),(c-a-.002,.039,.093),'月台红石',.003)
            if i in (0,FLIGHT-1):
                for k in (.048,.083):
                    b.box((0,y-k,z+.0007),(9.72,.016,.002),'brass',.0005)
        floor(b, end-LANDING if flight==0 else FOYER+B,end,base+rise)
        for s in (-1,1):
            x = s*4.767
            b.tube([(x,start+.12,base+.976),(x,start,base+.976),
                    (x,end,base+rise+.976),(x,end-.12,base+rise+.976)],.044,'wood',16)
            for t in (.045,.35,.65,.955):
                y = start-t*run
                z = base+t*rise+.976
                b.tube([(x,y,z),(x,y,z-.098),(s*4.89,y,z-.098)],.016,'bronze',10)
                b.cyl((s*4.888,y,z-.098),(s*4.927,y,z-.098),.05,'bronze')
            # 随坡上升的黑色大理石勒脚。
            b.grid([[(s*4.903, start-t*run, base+t*rise+dz) for t in [0,1]]
                    for dz in [0,.322]],'black',smooth=False)
            b.box((s*4.912,end-.5*LANDING,base+rise+.116),(.021,LANDING,.232),'black',.003)
    b.finish('北端 • 石阶、两侧扶手及建站铭牌')
    ceiling_grille(-89.58, 2.37)
    wings(-89.58)
    for s in (-1,1):
        for y,size,watts in [(-83.25,4.49,64),(78.2,3.387,41)]:
            area('沿檐上洗 • 端部',(s*4.714,y,5.198),(s*4.317,y,6.92),watts,size,
                 (.834,.915,1),'RECTANGLE',.077)


def dome_height(x, v):
    return 9-R+sqrt(max(.001, SPHERE**2-x*x-v*v))


def star_dome():
    """四个拱口同切球面。沿大圆弧分行铺设玻璃，红星和金、褐色光芒嵌在球面上。"""
    b = Batch()
    b.grid([[(x,FOYER+v,dome_height(x,v)+.0015) for x in linspace(-4.75,4.75,140)]
            for v in linspace(-B,B,105)], '镶嵌灰泥', reverse=True)
    angular = pi/5
    outer, inner = .963, .417
    count = 173
    beams = [RNG.uniform(-.20,.17) for _ in range(count)]

    def pigment(r,a):
        # 每瓣有两种红色，红星的暗边与镀金细线相邻。
        turn = (a-pi/2+angular) % (2*angular) - angular
        delta = abs(turn)
        edge = inner*outer*sin(angular)/(inner*sin(angular-delta)+outer*sin(delta))
        if r < edge-.035:
            return RNG.choice([10,10,11] if turn>0 else [10,12,12])
        if r < edge+.012:
            return 13
        if r < edge+.060:
            return 14
        if r < edge+.100:
            return 7
        # 深色放射纹分两层，一层止于星芒，一层以细弧线延长至檐口。
        j = round(count*a/tau) % count
        overlap = .089*cos(17*a)+.235*cos(23*a)+beams[j]
        if r < 1.365 + overlap:
            return RNG.choice([2,3,4,4,14]) if j%5!=1 else RNG.choice([5,6])
        if r < 1.99+overlap*.68+beams[(j+5)%count]*.36:
            return RNG.choice([5,6,6,7,7,8,9])
        if abs((angle_step := a*20/tau)-round(angle_step))*r < .031:
            return RNG.choice([5,7,8])
        return RNG.choice([0,0,1,1,2,2,3,3,4])

    def edge_of_dome(a):
        return min(4.75/max(.0001,abs(cos(a))), B/max(.0001,abs(sin(a))))

    def point(r,a,d):
        x, v = r*cos(a), r*sin(a)
        return (x, FOYER+v, dome_height(x,v)-d)

    n = 254
    arc_length = SPHERE*asin(hypot(4.75,B)/SPHERE)
    for j in range(n):
        r0 = SPHERE*sin((j+.013)*arc_length/(SPHERE*n))
        r1 = SPHERE*sin((j+.987)*arc_length/(SPHERE*n))
        mid = .5*(r0+r1)
        cells = max(8,round(tau*mid/(.019 if mid < 2.3 else .030)))
        phase = RNG.random()
        for k in range(cells):
            a = tau*(k+phase)/cells
            if r0 > edge_of_dome(a)+.024:
                continue
            a0, a1 = a-.485*tau/cells, a+.485*tau/cells
            u, v = edge_of_dome(a0), edge_of_dome(a1)
            if r0 > min(u,v):
                continue
            d = RNG.uniform(.0032,.0067)
            tilt = RNG.uniform(-.0014,.0014)
            b.face([point(r0,a0,d), point(r0,a1,d+tilt), point(min(r1,v),a1,d),
                    point(min(r1,u),a0,d-tilt)], f'星芒嵌片 {pigment(mid,a):02}')
    for k in range(20):
        a = tau*k/20
        for side in [-1,1]:
            ray = [point(r,a+side*.014/r,.009) for r in linspace(1.47,edge_of_dome(a),120)]
            b.tube(ray,.0064,'橄榄铜叶底',5)
    # 在嵌片上加埋边铜丝，防止角尖随格距呈阶梯。
    for delta, r, mat in [(0,.013,'bronze'),(.041,.012,'brass'),(.062,.011,'bronze')]:
        corners = [Vector((((outer if k%2==0 else inner)+delta)*cos(k*angular+pi/2),
                           ((outer if k%2==0 else inner)+delta)*sin(k*angular+pi/2))) for k in range(10)]
        line = [a.lerp(c,j/15) for a,c in zip(corners,corners[1:]+corners[:1]) for j in range(15)]
        b.tube([(x,FOYER+v,dome_height(x,v)-.012) for x,v in line],r,mat,7,True)
    b.finish('胜利星芒 • 贴金玻璃与红星镶嵌')
    main_lamp(0,FOYER,dome_height(0,0)-.014,scale=.91,foyer=True)


def vault_foliage():
    """按四角实体灰塑分出主脉、羽叶、折卷和攀上券边的小枝。"""
    relief = Relief()
    for a,b,c,d,size in [
            ((.08,.074),(.37,.345),(.796,.772),(1.46,1.47),1.28),
            ((.145,.15),(.301,.478),(.358,1.023),(.96,1.24),1.03),
            ((.109,.08),(.58,.245),(.765,.456),(1.462,.394),.96),
            ((.475,.478),(.932,.697),(1.035,.469),(1.723,.695),.78),
            ((.388,.37),(.592,.994),(.382,1.072),(.395,1.67),.78),
            ((1.659,.174),(1.971,.379),(2.193,.186),(2.419,.729),.74),
            ((1.694,.208),(1.982,.196),(2.363,.132),(2.659,.144),.61)]:
        acanthus(relief,bezier(a,b,c,d,32),size,.071)
    for a,b,c,center,r0,angle in [
            ((.026,.035),(.169,.548),(.394,.491),(.276,.808),.183,pi),
            ((.036,.05),(.602,.205),(.578,.421),(.917,.255),.182,-pi/2),
            ((1.421,.072),(1.524,.165),(1.698,.083),(1.777,.34),.216,-pi/2)]:
        swirl = spiral(center,r0,.018,angle,2.32*pi,40)
        path = join(bezier(a,b,c,swirl[0]),swirl)
        scroll(relief,path,np.linspace(.143,.04,len(path)),.132,.55)
    src = relief.batch
    u,v,d = np.array(src.v).T
    x = np.minimum(4.75-u,4.749)
    y = np.minimum(B-v,B-.001)
    z = np.sqrt(np.maximum(.0005,SPHERE**2-x*x-y*y))
    # 所有凸起都沿球面法向向内偏移，低拱脚处不会被斜面吞掉。
    f = 1-d/SPHERE
    src.v = np.column_stack((f*x,f*y,9-R+f*z)).tolist()
    src.f = [q[::-1] for q in src.f]
    proto = src.finish('帆拱 • 转角羽叶')
    proto.location.y = FOYER
    for sx,sy in [(-1,1),(1,-1),(-1,-1)]:
        ob = instance(proto,proto.name,(0,FOYER,0))
        ob.scale = (sx,sy,1)


SIDE_RADIUS = sqrt(SPHERE**2-4.75**2)
SIDE_ANGLE = asin(B/SIDE_RADIUS)


def foyer_archways():
    b = Batch()
    floor(b,FOYER-B,FOYER+B,LEVEL,4.75)
    for sy in [-1,1]:
        y = FOYER+sy*B
        end = .991 if sy>0 else .157
        profile = [(-.09,-.023),(-.084,.051),(-.068,.065),(-.043,.068),
                   (-.029,.114),(-.015,.143),(.01,.162),(end,.162),(end+.001,-.024)]
        b.grid([[vault(u,y+sy*v,d) for u in linspace(-U,U,160)] for v,d in profile],
               '粉饰',smooth=False,reverse=sy>0)
        for sx in [-1,1]:
            for k in range(3):
                b.box((sx*4.78,y,LEVEL+.212+.351*(k+.5)),(.547,.683,.35),slab(),.003)
            for z,w,depth,h,mat in [(.102,.57,.70,.212,'black'),(1.274,.628,.726,.05,'cream'),
                    (1.333,.69,.754,.069,'marble'),(1.397,.745,.801,.062,'cream')]:
                b.box((sx*4.78,y,LEVEL+z),(w,depth,h),mat,.005)
    # 短拱洞的外侧为赭黄色，浅灰色内拱带有九朵白色花结。
    rb = Batch()
    rose(rb,.190,0,12,.081,'粉饰')
    rb.torus((0,0,-.011),.154,.013,'plaster',32,6)
    proto = rb.finish('券腹 • 十二瓣石膏花')
    for sx in [-1,1]:
        def arc(x,t,d=0):
            return (sx*x,FOYER+(SIDE_RADIUS-d)*sin(t),9-R+(SIDE_RADIUS-d)*cos(t))
        for p,mat in [
                ([(4.75,.001),(6.655,.001)],'yellow'),
                ([(4.67,-.02),(4.677,.072),(4.703,.106),(4.735,.119),(4.781,.093),
                  (4.795,.113),(4.829,.096),(4.85,-.005)],'粉饰'),
                ([(5.613,.006),(5.614,.187),(5.657,.192),(5.687,.173),
                  (5.722,.172),(5.732,.195),(6.386,.195),(6.399,.177),
                  (6.433,.177),(6.444,.199),(6.491,.198),(6.493,.001)],'plaster')]:
            b.grid([[arc(x,t,d) for t in linspace(-SIDE_ANGLE,SIDE_ANGLE,112)] for x,d in p],
                   mat,reverse=sx<0,smooth=mat=='yellow')
        for j in range(9):
            t = (j-4)*.263
            ob = proto if j==0 and sx==-1 else instance(proto,proto.name,(0,0,0))
            ob.location = arc(6.054,t,.197)
            ob.rotation_euler.x = -t
        for sy in [-1,1]:
            y = FOYER+sy*(B+.015)
            b.box((sx*5.635,y,LEVEL+.71),(2.05,.187,1.43),'marble',.003)
            for z,h,w,mat in [(.099,.19,.24,'black'),(1.195,.052,.236,'cream'),
                            (1.282,.111,.283,'石材 01'),(1.377,.071,.337,'cream')]:
                b.box((sx*5.627,y,LEVEL+z),(2.085,w,h),mat,.005)
        b.box((sx*5.70,FOYER,LEVEL-.057),(1.901,2*B,.113),paving(),.002)
    b.finish('北前厅 • 帆拱四券及台座')
    north_exit((0,-94.60,6.914),8.818)


def rear_marble():
    b = Batch()
    y = FOYER-B
    def arch(x):
        return dome_height(x, -B)
    def panel(x0,x1,z0,z1,y0,mat):
        xs = linspace(x0,x1,14)
        b.grid([[(x,y0,min(z,arch(x)+.017)) for x in xs] for z in (z0,z1)],
               mat,reverse=True,smooth=False)
    panel(-4.75,4.75,LEVEL,9.03,y-.03,'阴缝')
    b.box((0,y-.009,LEVEL+.091),(9.5,.085,.182),'black',.004)
    for i in range(12):
        start = LEVEL+.182+.46*i
        for j in range(11):
            x = (j-5)*.867
            if start < arch(max(abs(x)-.434,0)):
                panel(max(-4.75,x-.4323),min(4.75,x+.4323),start,start+.458,
                      y+RNG.uniform(.0003,.0013),slab())
    # 双扇浅灰设备门，石边框在过梁上转为相背的两道涡卷。
    b.box((0,y+.022,LEVEL+1.094),(1.546,.086,2.183),'iron',.005)
    for s in [-1,1]:
        b.box((s*.371,y+.059,LEVEL+1.094),(.732,.045,2.112),'前厅壁柜',.004)
        b.box((s*.369,y+.086,LEVEL+.095),(.733,.015,.164),'iron',.002)
        b.box((s*.833,y+.046,LEVEL+1.152),(.157,.138,2.302),slab(),.006)
        b.box((s*.887,y+.108,LEVEL+1.144),(.045,.058,2.286),'cream',.004)
        b.box((s*.854,y+.089,LEVEL+2.191),(.227,.137,.092),'cream',.005)
        for z in [.31,1.89]:
            b.cyl((s*.731,y+.093,LEVEL+z-.067),(s*.731,y+.093,LEVEL+z+.067),.012,'iron',10)
        b.tube([(s*.036,y+.068,LEVEL+1.157),(s*.036,y+.147,LEVEL+1.157),
                (s*.036,y+.147,LEVEL+1.01),(s*.036,y+.068,LEVEL+1.01)],.013,'iron',10)
        arc = spiral((.486,2.859),.369,.027,0,2.32*pi,64)
        path = join(bezier((.855,2.298),(.864,2.587),(.865,2.77),arc[0]),arc)
        profile = [(-.51,-.01),(-.496,.072),(-.431,.106),(-.314,.124),
                   (.311,.124),(.376,.138),(.453,.126),(.49,.075),(.512,-.007)]
        widths = np.linspace(.176,.095,len(path))
        for j in range(len(path)-1):
            p,q = path[j:j+2]
            delta = q-p
            norm = delta[::-1]*np.array((-1,1))/np.linalg.norm(delta)
            rows = [[(s*(x+norm[0]*u*w),y+d,LEVEL+z+norm[1]*u*w) for u,d in profile]
                    for (x,z),w in zip((p,q),widths[j:j+2])]
            b.grid(rows,'cream',smooth=False)
        b.ball((s*path[-1,0],y+.126,LEVEL+path[-1,1]),(.071,.031,.071),'cream')
        line = cubic([(s*.858,y+.048,LEVEL+2.295),(s*.858,y+.048,LEVEL+2.81),
                      (s*.61,y+.051,LEVEL+3.087),(s*.216,y+.051,LEVEL+3.524)],25)
        b.tube(line,.045,'cream')
    for w,depth,height,z in [(1.79,.16,.122,2.219),(1.867,.191,.036,2.299),(1.926,.207,.037,2.347)]:
        b.box((0,y+.008,LEVEL+z),(w,depth,height),'cream',.004)
    b.box((-.456,y+.082,LEVEL+2.002),(.367,.012,.091),'设备红漆',.004)
    # 八角风口的铜质花瓣、金属网和石套框。
    z = LEVEL+3.744
    b.cyl((0,y+.001,z),(0,y+.043,z),.493,'绝缘黑',8)
    def octagon(r):
        return [(r*cos((k+.5)*pi/4),r*sin((k+.5)*pi/4)) for k in range(8)]
    profile = [(.519,.01),(.522,.064),(.548,.095),(.561,.144),
               (.588,.143),(.603,.105),(.657,.101),(.683,.049),(.681,.003)]
    b.grid([[(x,y+depth,z+dz) for x,dz in octagon(r)] for r,depth in profile],
           'cream',closed=True,smooth=False)
    for r,d in [(.519,.026),(.46,.015),(.429,.013),(.129,.014),(.093,.011)]:
        b.tube([(x,y+.072,z+dz) for x,dz in octagon(r)],d,'brass',9,True)
    for i in range(8):
        t = i*pi/4
        pattern = []
        for a in np.arange(24)*tau/24:
            r,offset = .259+.138*cos(a),.099*sin(a)
            pattern.append((r*cos(t)-offset*sin(t),y+.082,z+r*sin(t)+offset*cos(t)))
        b.tube(pattern,.014,'brass',8,True)
        b.ball((.393*cos(t),y+.096,z+.393*sin(t)),.023,'bronze',9,6)
    # 简化的换乘示意图，环线和一号线交汇于共青团站。
    x,z = -2.01,LEVEL+1.224
    b.cyl((x,y,z),(x,y+.059,z),.532,'iron',96)
    b.cyl((x,y+.056,z),(x,y+.062,z),.524,'瓷白',96)
    m = material('导览盘 • 底色','#e6e4d7',.52)
    ring = material('导览盘 • 环线','#865334',.45)
    angles = np.arange(96)*tau/96
    b.face([(x-.406*cos(t),y+.063,z-.032+.406*sin(t)) for t in angles],m)
    b.tube([(x-.245*cos(t),y+.065,z-.032+.245*sin(t)) for t in angles],.008,ring,8,True)
    b.tube([(x-d,y+.066,z-.032+d) for d in (-.26,.26)],.008,'设备红漆',8)
    for t in np.arange(12)*tau/12+pi/4:
        px,pz = x-.245*cos(t),z-.032+.245*sin(t)
        radius = .023 if cos(t)>.7 and sin(t)>.7 else .013
        b.cyl((px,y+.070,pz),(px,y+.075,pz),radius,'门牌靛蓝',20)
        b.cyl((px,y+.075,pz),(px,y+.076,pz),radius*.67,'瓷白',20)
    b.cyl((x,y+.061,z+.429),(x,y+.068,z+.429),.024,'门牌靛蓝',20)
    for title,size,offset in [('Комсомольская',.037,.399),('Komsomolskaya',.020,.373)]:
        verts,faces = LABELS[title]
        b.mesh([(x-size*u,y+.064,z+offset+size*v) for u,v in verts],faces,'门牌靛蓝')
    b.finish('北前厅 • 浅色石墙、双扇门与八角风口')


def police_booth():
    b = Batch()
    def point(t,z):
        return (6.63,FOYER+SIDE_RADIUS*sin(t),min(z,9-R+SIDE_RADIUS*cos(t)))
    b.grid([[point(t,z) for t in linspace(-SIDE_ANGLE,SIDE_ANGLE,140)] for z in [LEVEL,8]],
           'yellow',reverse=True)
    b.box((6.607,FOYER+2.43,LEVEL+1.07),(.071,.853,2.14),'iron',.005)
    b.box((6.549,FOYER+2.43,LEVEL+1.063),(.047,.798,2.084),'前厅壁柜',.006)
    b.box((6.517,FOYER+2.114,LEVEL+1.047),(.052,.13,.039),'iron',.004)
    y = FOYER-.44
    b.box((5.653,y,LEVEL+1.185),(1.927,3.687,2.37),'前厅壁柜',.017)
    for k in range(3):
        v = y+(k-1)*1.203
        b.box((4.681,v,LEVEL+1.616),(.043,1.157,1.09),'前厅窗',.006)
        for z,h in [(.181,.298),(.68,.647)]:
            b.box((4.664,v,LEVEL+z),(.081,1.16,h),'珐琅白',.008)
    for j in range(4):
        b.box((4.637,y+(j-1.5)*1.203,LEVEL+1.107),(.093,.044,2.208),'steel',.005)
    for z in (1.031,2.186):
        b.box((4.628,y,LEVEL+z),(.107,3.651,.061),'steel',.004)
    for s in (-1,1):
        b.box((5.59,y+s*1.848,LEVEL+1.611),(1.794,.037,1.089),'前厅窗',.003)
    b.box((5.542,y,LEVEL+2.36),(2.216,3.824,.374),'珐琅白',.012)
    b.box((4.626,y,LEVEL+1.976),(.073,1.149,.336),'瓷白',.005)
    # 浅色岗亭上的红色警帽图符。只在导视图案中保留人物。
    x,v = 4.586,y+.398
    b.cyl((x+.004,v,LEVEL+1.998),(x-.004,v,LEVEL+1.998),.066,'设备红漆')
    b.box((x,v,LEVEL+2.058),(.011,.184,.037),'设备红漆',.004)
    b.face([(x,v-.103,LEVEL+1.859),(x,v+.103,LEVEL+1.859),(x,v+.076,LEVEL+1.945),
            (x,v-.076,LEVEL+1.945)],'设备红漆')
    # 屋顶空调外机保留百叶及冷凝器，参考文保图 76-1。
    for dy in (-.49,.49):
        z = LEVEL+2.791
        b.box((5.882,y+dy,z),(.362,.752,.488),'珐琅白',.018)
        b.cyl((5.712,y+dy+.07,z),(5.687,y+dy+.07,z),.191,'iron',36)
        for r in (.039,.078,.108,.137,.164,.19):
            b.tube([(5.673,y+dy+.07+r*cos(t),z+r*sin(t)) for t in np.arange(28)*tau/28],
                   .004,'steel',5,True)
        for j in range(3):
            t = pi*j/3
            b.cyl((5.671,y+dy+.07+.194*cos(t),z+.194*sin(t)),
                  (5.671,y+dy+.07-.194*cos(t),z-.194*sin(t)),.005,'steel',6)
    for title,size,z in [('Полиция',.141,2.004),('Police',.078,1.903)]:
        verts,faces = LABELS[title]
        b.mesh([(4.585,y-.071-u*size,LEVEL+z+size*v) for u,v in verts],faces,'设备红漆')
    b.finish('北前厅 • 岗亭、浅色板窗与通风机')


def passage():
    """红石长廊在市文保图 5.2 中有两处转弯。里程沿中心线量，沿弯道法线切石板。"""
    lengths = [8.7,7.65,32.4,11.25,4.8]
    end = sum(lengths)
    def path(u):
        x,y,a = -6.65,FOYER,0
        for length,turn in zip(lengths,[0,.617,0,.733,0]):
            d = min(length,u)
            if turn:
                r = length/turn
                h = a+d/r
                x -= r*(sin(h)-sin(a))
                y += r*(cos(h)-cos(a))
                a = h
            else:
                x -= d*cos(a)
                y -= d*sin(a)
            u -= d
            if u<1e-7:
                break
        return x,y,a

    def pos(u,v,z):
        x,y,a = path(u)
        return (x-v*sin(a),y+v*cos(a),LEVEL+z)

    def spring(u):
        return 1.43+.611*min(1,u/1.07)

    def roof(u,v):
        mix = max(0,1-u/1.07)
        crown = 3.914
        h = crown-spring(1.07)
        r = (B*B+h*h)/(2*h)
        return mix*(dome_height(4.75,v)-LEVEL)+(1-mix)*(crown-r+sqrt(r*r-v*v))
    b = Batch()
    stations = linspace(0,end,216)
    b.grid([[pos(u,v,roof(u,v)) for v in linspace(-B,B,88)] for u in stations],
           'plaster',reverse=True)
    b.grid([[pos(u,v,-.011) for v in [-B,B]] for u in stations],'grout')
    # 存在弯道时，按同一条中线放样砖面长短边，避免外轮廓的楔形缺口。
    paving_u = linspace(0,end,88)
    for a,c in zip(paving_u,paving_u[1:]):
        for k in range(9):
            p,q = -B+2*B*k/9,-B+2*B*(k+1)/9
            b.grid([[pos(u,v,0) for v in [p+.001,q-.001]]
                    for u in [a+.001,.5*(a+c),c-.001]],paving(),smooth=False)
    for s in [-1,1]:
        b.grid([[pos(u,s*B,z) for z in [-.02,spring(u)+.033]] for u in stations],
               '阴缝',reverse=s<0)
        us=linspace(0,end,78)
        for a,c in zip(us,us[1:]):
            for j in range(5):
                z0,z1 = ((.004,.207) if j==0 else (.208+.454*(j-1), .66+.454*(j-1)))
                b.grid([[pos(u,s*(B-.011),min(z,spring(u))) for z in [z0,z1]]
                        for u in [a+.0011,.5*(a+c),c-.0011]],'black' if j==0 else '萨列季红色石板',
                       smooth=False,reverse=s<0)
        # 石檐以外的灯槽向上照白拱，灯体从正常视线中藏在卷边后。
        section = [(0,-.111),(.021,-.119),(.065,-.108),(.066,-.085),(.081,-.081),
                   (.086,-.043),(.13,-.043),(.159,-.019),(.171,.021),(.16,.034),
                   (.186,.042),(.188,.097),(.195,.102),(.205,.127),(.185,.146),
                   (.119,.122),(.091,.067),(.032,.042),(0,-.002)]
        b.grid([[pos(u,s*(B-d),spring(u)+z) for d,z in section] for u in stations],
               'marble',smooth=False,reverse=s<0)
        b.grid([[pos(u,s*(B-d),spring(u)+.119) for d in [.103,.138]] for u in stations],
               '沿口光',reverse=s>0)
        for u in np.arange(1.32,end,2.67):
            area('通廊 • 沿檐灯槽',pos(u,s*(B-.162),spring(u)+.174),
                 pos(u,s*(B-.62),spring(u)+1.14),43,2.57,(.925,.919,1),'RECTANGLE',.066)
    # 与画面相关的两道弯后结束站台体量。尽端在第二个弯背面。
    cuts = linspace(-B,B,64)
    b.grid([[pos(end,v,z) for v in cuts] for z in [-.01,0]]+
           [[pos(end,v,roof(end,v)) for v in cuts]],'阴缝')
    b.finish('北通廊 • 萨列季红石墙、地面和双曲线转角')

    rib = Batch()
    profile = [(-.191,.002),(-.145,.051),(-.124,.068),(-.111,.096),
               (-.091,.095),(-.081,.116),(.081,.116),(.091,.095),
               (.111,.096),(.124,.068),(.145,.051),(.191,.002)]
    rib.grid([[(x,v,roof(2,v)-d) for v in linspace(-B,B,91)] for x,d in profile],
             '粉饰',smooth=False)
    for s in [-1,1]:
        for z,width,delta,h in [(1.974,.442,.361,.077),(1.875,.405,.305,.125),
                                 (1.743,.356,.239,.14),(1.616,.312,.172,.134)]:
            rib.box((0,s*(B-delta/2),z),(width,delta,h),'cream',.008)
        points = [(0,s*(B-.103-.182*sin(t)),1.598+.213*(1-cos(t))) for t in linspace(0,pi,24)]
        rib.tube(points,.081,'marble',9)
        rib.ball((0,s*(B-.168),1.575),(.123,.098,.112),'marble')
        for j in range(7):
            d = .182+.069*j
            v = s*(B-d)
            rib.ball((0,v,roof(2,v)-.126),(.107,.072,.095),'粉饰',10,7)
    proto = rib.finish('北通廊 • 横向肋券与卷饰托座')
    for i,u in enumerate(np.arange(3.34,end-1,4.74)):
        x,y,a = path(u)
        ob = proto if i==0 else instance(proto,proto.name,(0,0,0))
        ob.location = (x,y,LEVEL)
        ob.rotation_euler.z = a


def build():
    end_materials()
    south()
    ceiling_grille(73.5,2.147)
    collection('北端 • 楼梯及通廊')
    stair_flights()
    foyer_archways()
    star_dome()
    vault_foliage()
    rear_marble()
    police_booth()
    passage()
