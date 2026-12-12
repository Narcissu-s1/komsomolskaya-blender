"""环线共青团站的八幅拱顶镶嵌画及卷草灰塑。坐标单位为米。"""
import json
import math
from math import pi, sin, cos, tau
from pathlib import Path

import bpy
import numpy as np
import kit

ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'mosaics'
RADIUS = (4.75 ** 2 + 3.85 ** 2) / (2 * 3.85)
CENTERS = (54, 36, 18, 0, -18, -36, -54, -72)
TITLES = ('Александр Невский', 'Дмитрий Донской', 'Минин и Пожарский',
          'Александр Суворов', 'Михаил Кутузов', 'Ленин перед красногвардейцами',
          'У Рейхстага', 'Родина-мать')
IVORY = 'plaster'
INSET = 'Картуш · углубления'
MIRROR = ((1, 1), (-1, 1), (1, -1), (-1, -1))


def on_vault(points):
    """u 指向 +X，图像上沿 v 指向北楼梯，向胸像行进并抬镜时正立。"""
    u, v, d = np.array(points, dtype=float).T
    angle = u / RADIUS
    return np.column_stack(((RADIUS - d) * np.sin(angle), -v,
                            9 - RADIUS + (RADIUS - d) * np.cos(angle)))


def bezier(a, b, c, d, count=16):
    t = np.linspace(0, 1, count + 1)[:, None]
    return (1-t)**3*a + 3*t*(1-t)**2*b + 3*t**2*(1-t)*c + t**3*d


def join(*paths):
    return np.vstack([part[:-1] for part in paths] + [paths[-1][-1:]])


def tangent_frame(points):
    delta = np.diff(points, axis=0)
    delta /= np.maximum(np.linalg.norm(delta, axis=1)[:, None], 1e-8)
    tangent = np.vstack((delta[0], delta[1:] + delta[:-1], delta[-1]))
    tangent /= np.maximum(np.linalg.norm(tangent, axis=1)[:, None], 1e-8)
    normal = tangent[:, ::-1] * (-1, 1)
    return tangent, normal


def sample_path(points, distances):
    length = np.r_[0, np.linalg.norm(np.diff(points, axis=0), axis=1).cumsum()]
    return np.column_stack([np.interp(distances, length, axis) for axis in points.T])


def path_length(points):
    return np.linalg.norm(np.diff(points, axis=0), axis=1).sum()


def spiral(center, r0, r1, angle, sweep, steps):
    t = np.linspace(0, 1, steps + 1)
    a = angle + t * sweep
    r = r0 * (1-t) + r1 * t
    return center + np.column_stack((r * np.cos(a), r * np.sin(a)))


class Relief:
    """在柱面的展开平面内放样，装配时把每个顶点卷回拱顶。"""
    def __init__(self):
        self.batch = kit.Batch()

    def surface(self, xyz, mat=IVORY, smooth=True, attach=False):
        xyz = np.asarray(xyz)
        ab = xyz[:-1, 1:, :2] - xyz[:-1, :-1, :2]
        ac = xyz[1:, :-1, :2] - xyz[:-1, :-1, :2]
        backward = np.sum(ab[:, :, 0]*ac[:, :, 1] - ab[:, :, 1]*ac[:, :, 0]) < 0
        self.batch.grid(xyz, mat, smooth=smooth, reverse=backward)
        if attach:
            # 灰塑从凸起的唇边向内倒收，灰泥背衬伸入拱顶。
            edge = np.vstack((xyz[0],xyz[1:,-1],xyz[-1,-2::-1],xyz[-2:0:-1,0]))
            lower = edge.copy()
            lower[:,:2] += .046 * (edge[:,:2].mean(axis=0) - edge[:,:2])
            lower[:,2] = -.004
            neck = .90 * edge + .10 * lower
            self.batch.grid([edge,neck,lower],mat,closed=True,reverse=not backward)

    def bead(self, center, radii, mat=IVORY, count=12):
        self.batch.ball(center, radii, mat, n=count, rings=8)

    def pad(self, center, axes, depth, mat=IVORY, count=40):
        # 涡眼和叶托下方的实心灰泥，沿墙面作椭圆形倒角。
        unit=np.array(kit.circle(count))*axes
        rows=[]
        for r,level in ((1,-.005),(.998,.36),(.98,.75),(.93,.92),(.79,.995),(.50,1),(.13,1)):
            ring=center+r*unit
            z=level if level<0 else level*depth
            rows.append(np.column_stack((ring,np.full(count,z))))
        self.batch.grid(rows,mat,closed=True)
        self.batch.face(rows[-1],mat)

    def sweep(self, path, profile, width=1., depth=0., mat=IVORY, attach=False):
        _, outward = tangent_frame(path)
        sides, height = np.asarray(profile).T
        width = np.broadcast_to(width, len(path))[:, None]
        depth = np.broadcast_to(depth, len(path))[:, None]
        xy = path[:, None, :] + outward[:, None, :] * (width * sides)[:, :, None]
        z = depth + np.ones_like(width) * height
        self.surface(np.dstack((xy, z)), mat, attach=attach)

    def rod(self, path, width, depth, mat=IVORY, steps=7):
        n = len(path)
        z = np.broadcast_to(depth, n)
        r = np.broadcast_to(width, n)
        self.batch.tube(np.column_stack((path, z)), r.tolist(), mat, n=steps)

    def assemble(self, combined, symmetries):
        src = self.batch
        coords = np.array(src.v, dtype=float)
        if len(coords) == 0:
            return
        slots = [combined.slot(mat) for mat in src.slots]
        indices = [slots[i] for i in src.mat]
        for sx, sy in symmetries:
            pos = on_vault(coords * (sx, sy, 1))
            shift = len(combined.v)
            combined.v.extend(pos.tolist())
            if sx * sy < 0:
                combined.f.extend(tuple(shift+i for i in face[::-1]) for face in src.f)
            else:
                combined.f.extend(tuple(shift+i for i in face) for face in src.f)
            combined.mat.extend(indices)
            combined.sm.extend(src.sm)


def leaf(relief, path, width, base, height, lobes=0, tip=.0, vein=True):
    # 卷叶截面有中央脊、两道凹沟和翻起的薄唇。
    t = np.linspace(0, 1, len(path))
    _, normal = tangent_frame(path)
    w = np.maximum(.012, np.sin(pi*t)**.66 * (1.20-.42*t))
    if lobes:
        w *= 1.0-.17*np.cos(tau*t*lobes)
    section = np.array([-1, -.96, -.81, -.55, -.25, -.09, 0, .09, .25, .55, .81, .96, 1])
    profile = np.array([-.40, .09, .43, .14, .33, .72, .88, .72, .33, .14, .43, .09, -.40])
    xy = path[:, None, :] + normal[:, None, :]*(w[:, None]*width*section)[:, :, None]
    floor = np.broadcast_to(base, len(path)) + tip*t**2.7
    ridge = np.sin(pi*t)**.57
    z = floor[:, None] + height * (ridge[:, None]*(profile+.34)-.24)
    relief.surface(np.dstack((xy, z)),attach=True)
    if vein:
        relief.rod(path, np.maximum(.001, np.sin(pi*t)**.6*min(.013, width*.16)),
                   floor + height * (ridge*1.19-.24), steps=6)


def shell(relief, origin, angle, length, span, base, height, ribs):
    # 蛤贝状叶冠，分瓣外缘与肋条的弧度随半径展开。
    ang = np.linspace(-1, 1, 8*ribs+1)
    t = np.array([.025, .12, .24, .38, .53, .67, .79, .88, .935, .966, .99, 1., 1.006])
    ridges = .5+.5*np.cos(pi*ribs*ang)
    radial = length*(1-.12*ang**2)*(.957+.043*np.sqrt(ridges))
    theta = angle + ang*span
    unit = np.column_stack((np.cos(theta), np.sin(theta)))
    xy = origin+unit[None, :, :]*(t[:, None]*radial)[:, :, None]
    roll = np.interp(t, [0,.13,.42,.77,.94,.97,1,1.006], [.22,.43,.75,.61,.39,.48,.31,-.68])
    z = base + height*(roll[:, None]+ridges[None, :]**1.45*(.09+.33*np.sqrt(t[:, None])))
    relief.surface(np.dstack((xy,z)),attach=True)
    rim = xy[-4]
    relief.rod(rim, min(.018, .027*length), z[-4]+.003, steps=7)


def acanthus(relief, path, size, base):
    """沿弯曲主脉交错布置两列侧裂片。"""
    length = path_length(path)
    t = np.linspace(0, 1, len(path))
    root = base + .017*np.sin(pi*t)
    leaf(relief, path, .118*size, root, .082*size, 5, tip=.035*size)
    for k, along in enumerate((.09, .235, .38, .51, .64, .76)):
        for sign in (-1,1):
            a = along + (.03 if sign > 0 else 0)
            q0, q1, q2 = sample_path(path, length*np.array([a, a+.07, min(.999,a+.29)]))
            f = q1-q0
            f /= np.linalg.norm(f)
            side = f[::-1]*np.array([-1, 1])*sign
            reach = (.178+.074*math.sin(pi*a))*size*(1.06-.27*a)
            end = q2 + side*reach - .077*size*f
            p = bezier(q0, q0+.12*size*f+.10*size*side,
                       end-.136*size*f+side*.038*size, end, 11)
            leaf(relief,p,(.082-.015*a)*size,base+.026,.072*size,2,
                 tip=(.020+.012*(k%2))*size,vein=False)


def moulding_path(w):
    # 直接求各条线脚在两个折角处的交点，避免在凹角处重复扫掠。
    top=bezier((.204+.76*w,4.211+.35*w),(.52+.72*w,3.417+.58*w),
               (1.226+.53*w,2.951+.94*w),(2.036+w,2.841+.89*w),38)
    side=bezier((2.036+w,2.228+.46*w),(2.502+.95*w,1.849+.32*w),
                (2.696+w,1.41+.13*w),(2.659+w,.785),32)
    cap=np.array([[0,4.185+w],top[0]])
    neck=bezier(side[-1],(2.65+w,.57),(2.494+w,.27),(2.469+w,0),14)
    return join(cap,top,np.linspace(top[-1],side[0],10),side,neck)


def edge_moulding(relief):
    # 两道直角折肩、拱肩内曲及中央收口的真实断面。
    section = [(-.022,.012),(-.020,.038),(-.014,.052),(-.003,.059),(.009,.061),
               (.019,.063),(.024,.068),(.028,.088),(.036,.095),(.047,.097),
               (.132,.097),(.142,.095),(.151,.087),(.154,.067),(.163,.062),
               (.178,.061),(.252,.061),(.267,.065),(.271,.072),(.273,.080),
               (.284,.086),(.294,.087),(.321,.087),(.330,.084),(.337,.076),
               (.34,.055),(.349,.049),(.371,.046),(.38,.041),(.387,.033),(.39,-.006)]
    shadow=[(-.043,.015),(-.035,.021),(-.024,.031),(-.012,.032),(.012,.03)]
    for profile,material in ((section,IVORY),(shadow,INSET)):
        rows=[]
        for w,d in profile:
            outline=moulding_path(w)
            rows.append(np.column_stack((outline,np.full(len(outline),d))))
        relief.surface(rows,material)
    # 两侧的卵珠纹沿弧长分度，直角和卷草相接处不重复。
    side=bezier((2.036,2.228),(2.502,1.849),(2.696,1.41),(2.659,.785),32)
    leg = join(side,bezier(side[-1],(2.658,.71),(2.63,.67),(2.62,.61),5))
    _, n = tangent_frame(leg)
    guide = leg + .027*n
    relief.rod(guide,.044,.083,steps=9)
    separation = path_length(guide)/14
    for i in range(14):
        arc = sample_path(guide,(i+np.linspace(.02,.98,8))*separation)
        xy = arc[3]
        leaf(relief,arc,.061,.091,.048,vein=False)
        relief.bead((*xy,.121),(.025,.025,.020),count=8)


def scroll(relief, line, widths, bottom, crest):
    # 卷涡的平底槽、圆角凸缘与内凹槽底。
    profile=[(-.50,-.048),(-.496,.000),(-.472,.014),(-.40,.018),(-.362,.012),
             (-.35,-.006),(-.31,-.014),(.31,-.014),(.35,-.006),(.362,.012),
             (.40,.018),(.472,.014),(.496,.000),(.5,-.048)]
    relief.sweep(line,profile,widths,depth=bottom,attach=True)
    _, n = tangent_frame(line)
    t=np.linspace(0,1,len(line))
    for s in (-1,1):
        relief.rod(line+s*n*widths[:,None]*.427,np.minimum(.018,widths*.086),
                   bottom+.016-.004*t,steps=7)
    relief.bead((*line[-1],bottom+.022),(.105*crest,.105*crest,.05*crest),count=16)


def terminal_scroll(relief):
    relief.pad((.983,5.094),(.538,.489),.094,count=52)
    loop = spiral((1.072,5.026),.6,.059,pi+.369,-tau*1.285,73)
    line = join(bezier((2.274,3.115),(1.48,3.15),(.818,3.85),loop[0],26),loop)
    s = np.r_[0,np.linalg.norm(np.diff(line,axis=0),axis=1).cumsum()]
    widths=np.interp(s/s[-1],[0,.14,.38,.67,.92,1],[.20,.322,.426,.349,.165,.105])
    scroll(relief,line,widths,.132,1)
    # 一圈由小到大的卵珠衔接卷涡内环与涡眼。
    for i,t in enumerate(np.linspace(-.65*pi,.90*pi,11)):
        r=.182+.064*i/10
        size=.032+.022*i/10
        relief.bead((1.052+r*cos(t),5.051+r*sin(t),.105),(size,size,.028),count=9)
    relief.pad((2.242,3.115),(.138,.097),.121,count=20)
    relief.bead((2.266,3.126,.135),(.051,.040,.025))
    # 前段绞绳，后段为空心卷珠。每个卷珠均有弧形的独立阴影。
    length=s[-1]
    d=.085
    while d < length-.18:
        width = np.interp(d,s,widths)
        a,b=sample_path(line,[d-.021,d+.021])
        direction=b-a
        direction/=np.linalg.norm(direction)
        n=direction[::-1]*(-1,1)
        center=(a+b)*.5
        if d<1.27:
            p=bezier(center-.27*width*n-.32*width*direction,
                     center-.27*width*n+.08*width*direction,
                     center+.27*width*n-.08*width*direction,
                     center+.27*width*n+.32*width*direction,8)
            leaf(relief,p,.185*width,.129,.048,vein=False)
            d+=width*.50
        else:
            angle=np.linspace(-.22*pi,1.26*pi,12)
            r=.247*width
            ring=center+r*np.cos(angle[:,None])*direction+r*np.sin(angle[:,None])*n
            relief.rod(ring,np.linspace(r*.16,r*.47,len(ring)),.145,steps=7)
            relief.bead((*center,.146),(r*.64,r*.64,.032),count=8)
            d+=width*.58


def side_cluster(relief):
    relief.pad((2.642,.457),(.215,.236),.143,count=28)
    loop = spiral((2.652,.454),.248,.022,.12,-tau*1.28,42)
    line = join(bezier((2.687,.113),(2.763,.084),(2.991,.178),loop[0],10),loop)
    widths=np.interp(np.linspace(0,1,len(line)),[0,.23,.75,1],[.192,.145,.10,.064])
    scroll(relief,line,widths,.186,.50)
    # 外缘长叶和折肩处的小叶簇。
    stem=bezier((2.755,.205),(2.97,.668),(3.195,1.058),(2.906,1.809),32)
    acanthus(relief,stem,1.0,.105)
    leaf(relief,bezier((2.68,.235),(2.84,.352),(2.768,.706),(2.931,.958),17),
         .086,.153,.083,3,tip=.020)
    for i in range(5):
        tip=(2.605+.132*i,2.280-.056*abs(i-2))
        line=bezier((2.725,1.588),(2.739,1.808),(tip[0]-.078,tip[1]-.126),tip,13)
        leaf(relief,line,.091,.108+.004*i,.064,2,tip=.021,vein=i%2==0)
    leaf(relief,bezier((2.476,1.778),(2.641,1.805),(2.713,1.945),(2.649,2.153),13),
         .126,.115,.071,2)


def side_shell(relief):
    relief.pad((2.763,0),(.326,.537),.126)
    shell(relief,(2.60,0),0,.824,.86,.067,.121,11)
    shell(relief,(2.686,0),0,.510,.74,.144,.106,11)
    shell(relief,(2.827,0),pi,.427,.527,.180,.079,5)
    belt = bezier((2.733,-.243),(2.676,-.11),(2.676,.11),(2.733,.243),16)
    relief.sweep(belt,[(-.061,-.036),(-.060,.006),(-.050,.021),(-.037,.023),
                       (.037,.023),(.050,.021),(.060,.006),(.061,-.036)],depth=.246,attach=True)


def center_shell(relief):
    relief.pad((0,4.783),(.552,.630),.090)
    shell(relief,(0,4.587),pi/2,1.520,.592,.067,.113,9)
    shell(relief,(0,4.816),-pi/2,.691,.58,.133,.079,7)
    for j in range(-2,3):
        p=bezier((j*.021,4.738),(j*.054,5.007),(j*.127,5.387),(j*.192,5.613-.088*abs(j)),15)
        leaf(relief,p,.073,.14,.059,3,tip=.010,vein=True)
    for j in range(-2,3):
        p=bezier((j*.015,4.775),(j*.046,4.678),(j*.082,4.549),(j*.115,4.274+.033*abs(j)),13)
        leaf(relief,p,.062,.204,.046,2,tip=.011,vein=False)
    relief.bead((0,4.779,.221),(.092,.074,.041))
    # 由大叶冠向吊灯过渡的窄颈、花托与末端花蕾。
    for center,radius in [(6.236,.181),(8.334,.100)]:
        for i in range(8):
            angle=tau*i/8
            vec=np.array((cos(angle),sin(angle)))
            mid=np.array([0,center])
            leaf(relief,mid+np.linspace(.02,radius,9)[:,None]*vec,
                 radius*.265,.102,.055,vein=False)
        relief.bead((0,center,.155),(.053,.053,.035))
    leaf(relief,np.linspace((0,6.20),(0,7.823),25),.128,.056,.064,6,tip=.013)


def connector(relief):
    # 照片中的横展棕榈叶与末端涡卷。末端向内收窄以让开 X 形拱肋。
    path=bezier((.012,6.275),(.373,6.267),(.805,6.636),(1.042,6.235),26)
    acanthus(relief,path,.64,.052)
    loop=spiral((.168,6.709),.17,.017,-pi*.485,-tau*1.281,32)
    line=join(bezier((.015,6.424),(.047,6.505),(.125,6.546),loop[0],9),loop)
    w=np.interp(np.linspace(0,1,len(line)),[0,.42,1],[.121,.115,.048])
    scroll(relief,line,w,.106,.33)
    path=bezier((.02,6.819),(.086,7.096),(.307,7.233),(.599,7.592),22)
    acanthus(relief,path,.61,.062)
    leaf(relief,bezier((.01,6.878),(.061,7.252),(.255,7.445),(.220,7.853),17),
         .136,.081,.068,3,tip=.025)
    inner=bezier((.019,7.569),(.130,7.887),(.421,8.186),(.048,8.188),24)
    relief.sweep(inner,[(-1,-.043),(-.88,.002),(.88,.002),(1,-.043)],
                 width=np.linspace(.052,.031,len(inner)),depth=.078,attach=True)
    relief.rod(inner,np.linspace(.054,.032,len(inner)),.091,steps=8)
    relief.bead((.072,8.203,.094),(.079,.073,.054))


def make_cartouche():
    kit.material(INSET, '#d9cdb8', .68)
    body = kit.Batch()
    quarter = Relief()
    edge_moulding(quarter)
    terminal_scroll(quarter)
    side_cluster(quarter)
    connector(quarter)
    quarter.assemble(body, MIRROR)
    cheeks = Relief()
    side_shell(cheeks)
    cheeks.assemble(body, ((1,1),(-1,1)))
    ends = Relief()
    center_shell(ends)
    ends.assemble(body, ((1,1),(1,-1)))
    return body.finish('Картуш · волюты, раковины и акант')


def smalt_material(index, title):
    mat=kit.material('Смальта %02d · %s' % (index,title),'#996a38',.44)
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links.new
    bsdf=nodes.get('Principled BSDF')
    bsdf.location=(340,90)
    nodes.get('Material Output').location=(670,90)
    def image_texture(filename, label, y, scalar=False):
        tex=nodes.new('ShaderNodeTexImage')
        tex.location=(-500,y)
        tex.image=bpy.data.images.load(str(ASSETS/filename),check_existing=True)
        tex.label=label
        tex.extension='EXTEND'
        if scalar:
            tex.image.colorspace_settings.name='Non-Color'
        return tex.outputs['Color']
    color=image_texture(f'{index:02}.png','П. Д. Корин · 2023-12-08',430)
    gold=image_texture(f'{index:02}_gold.png','Золотая смальта',110,True)
    normal=image_texture('smalt_normal.png','Модуль 10,25 мм',-220,True)
    # 原照片含现场阴影。校准中间调，并限制非金色玻璃的宽白反射。
    pigment=nodes.new('ShaderNodeGamma')
    pigment.location=(-112,390)
    pigment.label='Коррекция полутонов'
    pigment.inputs['Gamma'].default_value=.855 if index==1 else .925
    link(color,pigment.inputs['Color'])
    link(pigment.outputs['Color'],bsdf.inputs['Base Color'])
    link(gold,bsdf.inputs['Metallic'])
    gloss=nodes.new('ShaderNodeMath')
    gloss.operation='MULTIPLY_ADD'
    gloss.location=(-107,0)
    gloss.label='Стекло и золото'
    link(gold,gloss.inputs[0])
    gloss.inputs[1].default_value=-.32
    gloss.inputs[2].default_value=.54
    link(gloss.outputs[0],bsdf.inputs['Roughness'])
    n=nodes.new('ShaderNodeNormalMap')
    n.location=(-90,-240)
    n.inputs['Strength'].default_value=.81
    link(normal,n.inputs['Color'])
    link(n.outputs['Normal'],bsdf.inputs['Normal'])
    bsdf.inputs['IOR'].default_value=1.495
    bsdf.inputs['Specular IOR Level'].default_value=.17
    bsdf.inputs['Coat Weight'].default_value=.012
    bsdf.inputs['Coat Roughness'].default_value=.29
    return mat


def make_panel(mat):
    # 从实拍拟合的边缘向中心划分同心网格，曲面几何超出白框约 2 cm。
    outline=np.array(json.loads((ASSETS/'outline.json').read_text(encoding='utf8')))
    n=len(outline)
    rings=38
    xy=(np.linspace(1/rings,1.008,rings)[:,None,None]*outline[None,:,:]).reshape(-1,2)
    xy=np.vstack(([0.,0.],xy))
    u,v=xy.T
    thickness=.018+.00065*np.sin(7.8*u-1.6*v)*np.cos(5.2*v)
    positions=on_vault(np.column_stack((xy,thickness)))
    faces=[]
    for j in range(n):
        a=1+j
        b=1+(j+1)%n
        faces.append((0,b,a))
        for k in range(rings-1):
            faces.append((a,b,b+n,a+n))
            a+=n
            b+=n
    me=bpy.data.meshes.new('Плафон · криволинейное основание')
    me.from_pydata(positions.tolist(),[],faces,shade_flat=False)
    me.materials.append(mat)
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=np.bool_))
    uv=me.uv_layers.new(name='UVMap')
    indices=np.empty(len(me.loops),dtype=np.int32)
    me.loops.foreach_get('vertex_index',indices)
    mapped=.5+.5*xy/outline.max(axis=0)
    uv.data.foreach_set('uv',mapped[indices].astype('float32').ravel())
    me.update()
    return me


def build():
    kit.collection('П. Д. Корин | 8 мозаик и лепные картуши')
    frame=make_cartouche()
    frame.location.y=CENTERS[0]
    panel=None
    for index,(title,y) in enumerate(zip(TITLES,CENTERS),1):
        mat=smalt_material(index,title)
        if panel is None:
            panel=make_panel(mat)
        obj=kit.link(bpy.data.objects.new(f'{index:02} · {title}',panel))
        obj.location.y=y
        obj.material_slots[0].link='OBJECT'
        obj.material_slots[0].material=mat
        obj['Фотография']='Nikolai Bulykin · 2023-12-08 · CC BY-SA 4.0'
        obj['Площадь, м²']=31.5
        if index>1:
            kit.instance(frame,f'Картуш · {index:02}',(0,y,0))
