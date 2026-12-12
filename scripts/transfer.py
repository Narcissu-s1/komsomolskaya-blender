"""共青团站环线站台中部的换乘系统，按北西端到南东端为 +Y 建模。"""
from math import atan2, ceil, cos, pi, sin, sqrt, tau

import bpy

from kit import Batch, ROOT, collection, instance, light, material


# 莫斯科市文保档案《站台平面图》第 33 页，按两端柱轴重标定。
HOLES = [(-2.28, 2.28, -26.65, -14.60), (-2.28, 2.28, 16.35, 28.40)]
ASSET_DIR = ROOT / "assets" / "transfer"
UV_RECT = [(0, 0), (1, 0), (1, 1), (0, 1)]


def print_surface(name, emission=0, alpha=False):
    """灯箱图文是独立印刷面，其前后各自排字，避免背面呈镜像。"""
    key = "换乘｜" + name
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    mat = material(key, "#f7f7f7", .28)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bs = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(ASSET_DIR / (name + ".png")), check_existing=True)
    tex.extension = 'EXTEND'
    tex.location = (-470, 250)
    links.new(tex.outputs["Color"], bs.inputs["Base Color"])
    if emission:
        links.new(tex.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emission
    if alpha:
        links.new(tex.outputs["Alpha"], bs.inputs["Alpha"])
        bs.inputs["Roughness"].default_value = .5
    return mat


def display_face(batch, width, height, y, z, mat, direction=1):
    a, h = direction * width / 2, height / 2
    batch.face([(-a, y, z-h), (a, y, z-h), (a, y, z+h), (-a, y, z+h)], mat, UV_RECT)


def wayfinding_sign(name, center, width, angle, anchor, front, back):
    """圆角金属灯箱。支杆依安装处接在拱底或栏楣。正面法向默认为 -Y。"""
    b = Batch()
    w, h = width / 2, width / 8
    rim = material("灯箱｜深灰烤漆", "#343230", .29, .56)
    bezel = material("灯箱｜浅灰压条", "#9c9b94", .28, .66)
    wire = material("灯箱｜吊杆", "#4a4440", .33, .71)
    corners = [(1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)]

    def border(y, margin):
        r = .044 + margin
        return [(sx*(w-.044)+r*cos((q+i/5)*pi/2), y, sz*(h-.044)+r*sin((q+i/5)*pi/2))
                for sx, sz, q in corners for i in range(6)]

    b.grid([border(-.061, .020), border(-.056, .025), border(.056, .025),
            border(.061, .020)], rim, True)
    for s, graphic in [(-1, front), (1, back)]:
        b.grid([border(s*.061, .02), border(s*.064, .014), border(s*.064, .003),
                border(s*.062, 0)], bezel, True, reverse=s == -1)
        points = border(s*.0619, 0)
        coords = [(.5 - s*x/width, .5 + z/(2*h)) for x, _, z in points]
        if s == 1:
            points.reverse()
            coords.reverse()
        b.face(points, print_surface(graphic, .92), coords)
    rise = anchor-center[2]
    if rise < 0:
        # IMG_8683 斜拍能分辨两根向下的支杆。H032 上边两杆落在栏楣背后，顶面完整。
        for x in (-.316, .316):
            b.cyl((x, 0, rise-.13), (x, 0, -h-.018), .015, "steel", n=20)
            b.cyl((x, 0, -h-.065), (x, 0, -h-.019), .024, rim, n=24)
            b.box((x, .023, rise-.07), (.096,.016,.112), "steel", .003)
            for side in (-1,1):
                b.cyl((x+side*.032, .006, rise-.07), (x+side*.032, .017, rise-.07), .006, wire, n=6)
            b.cyl((x, 0, rise-.127), (x, 0, rise-.032), .022, bezel, n=16)
    else:
        for x in (-width*.245, width*.245):
            b.cyl((x, 0, h+.018), (x, 0, rise), .011, wire, n=12)
            b.cyl((x, 0, h+.02), (x, 0, h+.06), .022, rim)
            b.cyl((x, 0, rise-.045), (x, 0, rise+.008), .041, rim)
    obj = b.finish(name)
    obj.location = center
    obj.rotation_euler.z = angle
    return obj


def north_exit(center, top_z):
    """北端楼梯口，向星芒前厅行走时看见的 1–2 号出口指示。"""
    return wayfinding_sign("北前厅 • 两座火车站与市郊铁路", center, 2.28, pi, top_z,
                        "north_exit", "north_back")


def grille_casting():
    """栏板铸件原型。正面照片 2025-12-11 (50179)，双层叶片、八涡卷和四角绞索。"""
    b = Batch()
    from surfaces import patina
    rim = patina("栏板｜暗金铜框", "#c1af8b", .19, .37, 15, .32, .81)
    core = patina("栏板｜氧化凹槽", "#6b604d", .32, .55, 23, .46, .75)
    satin = patina("栏板｜磨亮的鎏铜", "#f0e6cc", .083, .225, 15, .18, .79)
    nickel = patina("栏板｜浅铜浮花", "#f7f4e6", .084, .214, 17, .17, .76)

    def point(r, a, offset=0):
        return r*cos(a), offset, r*sin(a)

    def leaf(a, start, stop, width, relief, shift=0, metal=nickel):
        """叶片的中脉、弯曲轮廓和正反面共享同一条边。"""
        front, rear = [], []
        for i in range(14):
            t = i / 13
            r = start + (stop-start)*t
            amp = max(.003, sin(pi*t))**.68
            w = width*amp*(1-.115*cos(6*pi*t))
            center = shift*t*t
            row, back = [], []
            for v in (-1, -.83, -.61, -.27, -.105, 0, .105, .27, .61, .83, 1):
                s = center + v*w
                x, z = r*cos(a)-s*sin(a), r*sin(a)+s*cos(a)
                # 浅色叶片由中脉分开，侧瓣反折，凹槽和叶缘分别接住顶光。
                flank = abs(v)
                y = relief*amp*((1-flank**.63)+.27*sin(flank*pi)**2+.075*sin(5*pi*t+v)*sin(flank*pi))
                row.append((x, -y, z))
                back.append((x, y, z))
            front.append(row)
            rear.append(back)
        b.grid(front, metal, reverse=True)
        b.grid(rear, metal)

    # 正方框的四个角向内凹进约四分之一圆，为角花留出透空区域。
    frame_path = []
    for side in range(4):
        ang = side * pi/2
        for step in range(10):
            t = step*pi/18
            x, z = .433-.208*sin(t), .433-.208*cos(t)
            frame_path.append((x*cos(ang)-z*sin(ang), 0, x*sin(ang)+z*cos(ang)))
    b.tube(frame_path, .021, core, n=8, closed=True)
    for side in (-1, 1):
        front_profile=[(1.043,.008),(1.038,.019),(1.029,.024),(.995,.024),(.986,.021),(.981,.012)]
        b.grid([[(x*d,side*y,z*d) for x, _, z in frame_path] for d,y in front_profile],
               nickel, closed=True, smooth=False, reverse=side<0)
        b.tube([(x*.962, side*.018, z*.962) for x, _, z in frame_path], .0062, satin, n=6, closed=True)
        b.box((0, 0, .487*side), (1, .051, .026), rim, bevel=.003)
        b.box((.487*side, 0, 0), (.026, .051, .949), rim, bevel=.003)
        for corner in (-1,1):
            for u in (.417,.454):
                b.cyl((side*.485,-.029,corner*u),(side*.485,.029,corner*u),.0067,core,n=10)
                b.cyl((side*u,-.029,corner*.485),(side*u,.029,corner*.485),.0067,core,n=10)
    for i in range(4):
        a = i*pi/2
        b.cyl(point(.10, a), point(.435, a), .011, satin, n=8)
        b.ball(point(.458, a), .021, rim, n=10, rings=6)
        for sign in (-1, 1):
            # 四边各有一对向内翻转的叶蔓。
            vine = []
            for k in range(25):
                t = k/24
                r = .111-.086*t
                u = pi + 2.34*pi*t
                x, z = .311+r*cos(u), sign*(.110+r*sin(u))
                vine.append((x*cos(a)-z*sin(a), 0, x*sin(a)+z*cos(a)))
            b.tube(vine, [.016-.006*k/24 for k in range(25)], satin, n=10)
            b.ball(vine[-1], .019, satin, n=12, rings=7)
            sprig=[]
            for k in range(20):
                t=k/19
                u=.18*pi+1.67*pi*t
                r=.060-.048*t
                d=.298+r*cos(u)
                e=sign*(.201+r*sin(u))
                sprig.append((d*cos(a)-e*sin(a), 0, d*sin(a)+e*cos(a)))
            b.tube(sprig,.009,satin,n=8)
            b.ball(sprig[-1],.012,nickel,n=9,rings=5)
            leaf(a+sign*.31, .205, .329, .022, .031, sign*.033, satin)
            leaf(a+sign*.46, .207, .347, .026, .025, -sign*.022, rim)
            leaf(a+sign*.55, .209, .334, .018, .019, sign*.028, satin)
            # 八个小卷内各有两瓣斜生小叶和一个收尖的豆形芽。
            leaf(a+sign*.284, .311, .391, .018, .027, -sign*.026, nickel)
            leaf(a+sign*.318, .302, .379, .014, .021, sign*.032, satin)
            b.ball(point(.356,a+sign*.514),.016,nickel,n=9,rings=6)
        # 螺旋绳结贯穿角花，细绳的阴影有别于底下的粗肋。
        ca = a + pi/4
        b.cyl(point(.385, ca), point(.65, ca), .021, core, n=8)
        for sign in (-1, 1):
            helix = []
            for k in range(33):
                t = k/32
                r = .404+.194*t
                w = .014*sign*cos(9*pi*t)
                helix.append((r*cos(ca)-w*sin(ca), sign*.014*sin(9*pi*t),
                              r*sin(ca)+w*cos(ca)))
            b.tube(helix, .012, satin, n=6)
            leaf(ca, .532, .648, .018, .018, .017*sign, satin)
            branch = []
            for k in range(17):
                t = k/16
                u = -pi/2+t*1.85*pi
                r = .059-.044*t
                d, e = .512+r*cos(u), sign*(.081+r*sin(u))
                branch.append((d*cos(ca)-e*sin(ca), 0, d*sin(ca)+e*cos(ca)))
            b.tube(branch, .011, rim, n=6)
            b.ball(branch[-1],.014,satin,n=9,rings=6)
            for j in range(4):
                d=.552+.027*j
                e=sign*(.023-.003*j)
                b.ball((d*cos(ca)-e*sin(ca),0,d*sin(ca)+e*cos(ca)),(.011,.023,.011),satin,n=9,rings=5)
    # 叶尖不在同一平面，浅色花心与锈暗的镂空框分开受光。
    for i in range(16):
        a = tau*i/16
        leaf(a+pi/16, .056, .212, .047, .029, .017, rim)
        leaf(a, .066, .256 if i % 2 == 0 else .237, .043, .048, -.011)
        leaf(a+.077, .079, .211, .027, .061, .019)
    b.cyl((0, -.034, 0), (0, .034, 0), .089, core, n=36)
    for sign in (-1, 1):
        b.tube([point(.078, k*tau/36, sign*.036) for k in range(36)], .011, satin, n=6, closed=True)
        for k in range(24):
            ang = k*tau/24
            b.cyl(point(.077,ang-.056,sign*.056),point(.103,ang+.054,sign*.046),.0086,nickel,n=8)
            b.ball(point(.081,ang-.033,sign*.055),.0085,satin,n=8,rings=5)
        b.ball((0, sign*.043, 0), (.058, .020, .058), core, n=16, rings=8)
        for i in range(4):
            b.ball(point(.033, pi/4+i*pi/2, sign*.058), .015, nickel, n=9, rings=6)
            angle=i*pi/2
            b.tube([point(.04+.018*(k/8)**2,angle+k*pi/32,sign*.065) for k in range(-8,9)],
                   .0076,satin,n=7)
    b.ball((0, 0, 0), (.027, .076, .027), satin, n=12, rings=8)
    return b.finish("换乘｜铸造花栏 • 第 01 块")


def balustrades():
    casting = grille_casting()
    count = 0
    b = Batch()
    for _, xmax, ymin, ymax in HOLES:
        s = 1 if ymin < 0 else -1
        closed = ymax if s == 1 else ymin
        start = closed - s*8.91
        # 端面按正反两个方向的实拍恢复为 2＋3＋2。中间三联没有白石立柱。
        runs = [((-xmax, start), (-xmax, closed), [2]*7),
                ((xmax, start), (xmax, closed), [2]*7),
                ((-xmax, closed), (xmax, closed), [2,3,2])]
        for (x1, y1), (x2, y2), groups in runs:
            angle = atan2(y2-y1, x2-x1)
            ux, uy = cos(angle), sin(angle)
            length = sqrt((x2-x1)**2 + (y2-y1)**2)
            sections=len(groups)
            grid=(length-.236-.134*(sections-1))/sum(groups)
            posts=[0]
            for group in groups[:-1]:
                posts.append(posts[-1]+group*grid+(.185 if len(posts)==1 else .134))
            posts.append(length)

            def beam(t, z, size, w, h, mat, bevel=.004):
                dims = (size, w, h) if abs(ux) > .5 else (w, size, h)
                b.box((x1+t*ux, y1+t*uy, z), dims, mat, bevel)

            for i in range(sections+1):
                terminal = i == 0 or i == sections
                if y1 == y2 and terminal:
                    continue
                t = posts[i]
                size = .235 if terminal else .134
                beam(t, .445, size, .222 if terminal else .166, .781, "marble", .007)
                if terminal:
                    beam(t, .05, .295, .289, .10, "marble", .009)
                    beam(t, .114, .280, .275, .038, "cream", .007)
                    beam(t, .824, .307, .307, .110, "marble", .012)
            for q,cells in enumerate(groups):
                begin=posts[q]
                step=posts[q+1]-begin
                low = begin + (.118 if q == 0 else .067)
                high = begin + step - (.118 if q == sections-1 else .067)
                # 石材在每一节栏板处断开，斜射光下能读出倒角和接缝。
                for z, w, h, mat, bevel in [(.049, .208, .098, "marble", .003),
                                            (.109, .217, .022, "cream", .003),
                                            (.126, .190, .014, "marble", .002),
                                            (.727, .178, .018, "cream", .003),
                                            (.748, .193, .024, "marble", .003),
                                            (.782, .218, .044, "marble", .006),
                                            (.827, .225, .046, "cream", .008)]:
                    pieces = cells+1 if z<.13 else (2 if cells==3 else 1)
                    for tile in range(pieces):
                        beam(begin+(tile+.5)*step/pieces,z,step/pieces-.0015,w,h,mat,bevel)
                for cell in range(cells):
                    count += 1
                    tw = (high-low)/cells
                    t = low+(cell+.5)*tw
                    p = (x1+t*ux, y1+t*uy, .4255)
                    ob = casting if count == 1 else instance(casting, f"换乘｜铸造花栏 • 第 {count:02} 块", p)
                    ob.location, ob.rotation_euler.z = p, angle
                    ob.scale = (tw-.003, .59, .585)
    b.finish("换乘｜白色石栏楣、压顶、收边立柱")


def escalator_materials():
    from surfaces import patina, stone

    resin = patina("扶梯｜酒红胶木", "#692c21", .195, .28, 3.5, .16, .025, .0001)
    bs = resin.node_tree.nodes["Principled BSDF"]
    bs.inputs["Coat Weight"].default_value = .38
    bs.inputs["Coat Roughness"].default_value = .17
    patina("扶梯｜褐红盖板", "#8c4835", .225, .315, 5, .17, .06, .00014)
    patina("踏步｜铝合金", "#494947", .31, .53, 23, .25, .62, .00024)
    patina("踏步｜警示黄", "#d6a82c", .28, .55, 15, .23, .12, .0002)
    patina("扶梯｜橡胶扶带", "#161618", .25, .40, 11, .13, .0, .00026)
    patina("扶梯｜磨光不锈钢", "#d9d8d2", .128, .235, 7, .081, .84, .00008)
    stone("扶梯｜酒红石材", "Marble007", (.965, .476, .451), .24, (.39,.34,.45), (.17,.08,.85))
    stone("换乘｜下厅铺地", "Kuznechnoye", (1.092, 1.537, 1.349), .267, (.63,.63,.61), (.54,.22,.33))
    stone("换乘｜间色条石", "Kuznechnoye", (.835, 1.211, .976), .301, (.56,.58,.61), (.26,.38,.71))
    stone("换乘｜米黄墙石", "Seamed1", (1.201, 1.036, .813), .218, (.36,.39,.44), (.16,.81,.29))
    patina("扶梯｜检修盖", "#716456", .31, .44, 5, .22, .32, .00037)
    patina("扶梯｜乳白检修标", "#cfc4a7", .35, .56, 15, .12, .17, .00028)


def belt_sweep(b, x, path):
    """用扁椭圆截面沿扶手曲线扫掠，竖向截面与坡度自然过渡。"""
    rows = []
    for i, (t, z) in enumerate(path):
        ya, za = path[max(0, i-1)]
        yb, zb = path[min(len(path)-1, i+1)]
        ang = atan2(zb-za, yb-ya)
        rows.append([(x+.041*cos(k*tau/12), t-.031*sin(k*tau/12)*sin(ang),
                      z+.031*sin(k*tau/12)*cos(ang)) for k in range(12)])
    b.grid(rows, "扶梯｜橡胶扶带", closed=True, reverse=True)


def step_casting(pitch):
    b = Batch()
    # 梳齿和边界黄条都有高度，斜视时仍然有遮挡。
    b.box((0, 0, -.119), (1.013, pitch-.0028, .229), "踏步｜铝合金", .002)
    b.box((0, pitch*.5-.013, -.002), (1.01, .025, .008), "踏步｜警示黄", .0015)
    for j in range(73):
        x = (j-36)*.0137
        b.box((x, -.011, -.001), (.0065, pitch-.029, .008), "iron")
        b.box((x, pitch*.5-.0105, .0012), (.0065, .019, .007), "踏步｜警示黄")
        b.box((x, pitch*.5-.0008, -.108), (.0068, .006, .205), "踏步｜铝合金")
    return b.finish("扶梯｜带齿梯级")


def escalator(top_y, sign, rise):
    """在本地 +Y 方向下行，另一台旋转半圈。上下梳板处铺平，主坡段 30°。"""
    body = Batch()
    nosing = "扶梯｜磨光不锈钢"
    brown = "扶梯｜酒红胶木"
    lead, ease = 1.04, 1.32
    incline = sqrt(3)*rise
    finish = lead+incline+ease
    bottom = finish+.88

    def level(t):
        t = max(0, min(t-lead, incline+ease))
        if t < ease:
            return -t*t / (2*ease*sqrt(3))
        if t < incline:
            return -(t-ease/2) / sqrt(3)
        return -rise + (incline+ease-t)**2 / (2*ease*sqrt(3))

    def local_object(batch, label):
        obj = batch.finish(label)
        obj.location.y = top_y
        obj.rotation_euler.z = 0 if sign > 0 else pi
        return obj

    def horizontal_strip(x0, x1, path, z, mat):
        body.grid([[(x0, t, level(t)+z), (x1, t, level(t)+z)] for t in path], mat)

    def side_strip(x, side, path, z0, z1, mat):
        body.grid([[(x, t, level(t)+z0), (x, t, level(t)+z1)] for t in path],
                  mat, reverse=side > 0)

    # 下部钢构封闭梯级链背面，顶部检修盖板分段留约 2 毫米拼缝。
    path = [.54 + (bottom-1.08)*i/68 for i in range(69)]
    horizontal_strip(-1.96, 1.96, path, -.24, "iron")
    horizontal_strip(-1.965, 1.965, path, -.42, "iron")
    for a in (-1.968, 1.968):
        side_strip(a, a, path, -.447, .063, "black")
    for center, span in [(-1.67, .60), (0, .70), (1.67, .60)]:
        left, right = center-span/2, center+span/2
        horizontal_strip(left, right, path, .821, "iron")
        sections = 13
        for i in range(sections):
            first = .54+(bottom-1.08)*i/sections+.0015
            last = .54+(bottom-1.08)*(i+1)/sections-.0015
            knots = [first+(last-first)*k/7 for k in range(8)]
            horizontal_strip(left+.058, right-.058, knots, .829, "扶梯｜褐红盖板")
            for side, x in [(-1, left), (1, right)]:
                side_strip(x, side, knots, .286, .787, brown)
                body.cyl((x, first, level(first)+.286), (x, first, level(first)+.78),
                         .0018, nosing, n=5)
        for side, x in [(-1, left), (1, right)]:
            side_strip(x, side, path, -.383, .157, brown)
            side_strip(x, side, path, .157, .294, nosing)
            side_strip(x, side, path, .768, .826, nosing)
            horizontal_strip(min(x, x-side*.091), max(x, x-side*.091), path, .831, nosing)
            body.tube([(x-side*.094, u, level(u)+.832) for u in path], .0071, nosing, n=7)
            body.tube([(x+side*.001, u, level(u)+.774) for u in path], .0065, nosing, n=7)
            body.tube([(x+side*.003, u, level(u)+.157) for u in path], .006, "steel", n=6)
        # 圆头半钢罩、两条黑色扶带及钢约束槽。标贴沿弧面贴合。
        for head, mirror, h0 in [(.54, 1, 0), (bottom-.54, -1, -rise)]:
            def arc(r, a):
                return (head-mirror*r*sin(a), h0+.442-r*cos(a))

            outline = [arc(.387, j*pi/28) for j in range(29)]
            body.grid([[(left, y, z), (right, y, z)] for y, z in outline], nosing, reverse=mirror < 0)
            for side, x in [(-1, left), (1, right)]:
                edge = [(x, y, z) for y, z in outline]
                body.face(edge if side*mirror < 0 else edge[::-1], brown)
                body.tube(edge, .010, nosing, n=7)
            for j in range(10):
                def sticker(v):
                    y, z = arc(.389, 1.39+v*1.04)
                    return (center-.148*mirror, y, z), (center+.148*mirror, y, z)

                a, c = j/10, (j+1)/10
                p0, p1 = sticker(a)
                p3, p2 = sticker(c)
                body.face([p0, p1, p2, p3], print_surface("caution"), [(0,a),(1,a),(1,c),(0,c)])
            for j in range(3):
                y, z = arc(.388, .67+.35*j)
                body.cyl((left+.09, y, z), (right-.09, y, z), .0019, "iron", n=5)
            body.box((center, head-.031*mirror, h0+.044), (span-.025, .416, .088), "iron", .012)
            body.box((center, head-.053*mirror, h0+.020), (span+.037, .544, .039), nosing, .009)
            body.box((center, head-.298*mirror, h0+.193), (.109, .038, .067), "steel", .009)
        ends = [(.54-.423*sin(j*pi/28), .442-.423*cos(j*pi/28)) for j in range(29)]
        tail = [(bottom-y, z-rise) for y, z in ends[::-1]]
        hand_path = ends + [(u, level(u)+.865) for u in path[1:-1]] + tail
        for side, x in [(-1, left), (1, right)]:
            if abs(x)>1.90:
                # 两条运行带的外侧为钢收口，封壳与墙之间没有另一条橡胶扶带。
                body.tube([(x-side*.023,y,z-.024) for y,z in hand_path],.016,nosing,n=10)
                continue
            belt_sweep(body, x-side*.049, hand_path)

    # 双带的实际独立梯级，踏面大致水平。
    n = round((bottom-1.15)/.355)
    pitch = (bottom-1.15)/n
    proto = step_casting(pitch)
    for lane in (-1, 1):
        for i in range(n):
            local = .575+(i+.5)*pitch
            p = (lane*.86, top_y+sign*local, level(local))
            ob = proto if lane == -1 and i == 0 else instance(proto, "扶梯｜单级踏板", p)
            ob.location = p
            ob.rotation_euler.z = 0 if sign > 0 else pi

    for t, h0, sense in [(0, 0, 1), (bottom, -rise, -1)]:
        body.box((0, t+.28*sense, h0-.022), (3.95, .59, .042), "steel", .005)
        for i in range(7):
            x = (i-3)*.559
            body.box((x, t+.22*sense, h0+.0014), (.555, .677, .008), "踏步｜铝合金", .002)
        for x in (-.86, .86):
            body.box((x, t+.537*sense, h0+.004), (1.017, .084, .016), nosing, .003)
            for j in range(71):
                xx = x+.0137*(j-35)
                body.box((xx, t+.585*sense, h0+.011), (.006, .069, .009), "steel")
        # 单跨镀铬导流栏，竖向金属底脚可见。
        cx = -.033
        xs = [cx-.51, cx+.51]
        railpath = [(xs[0], t-.25*sense, h0+.042), (xs[0], t-.25*sense, h0+.857)]
        for k in range(1, 7):
            a = pi/2*k/6
            railpath.append((xs[0]+.114*(1-cos(a)), t-.25*sense, h0+.857+.114*sin(a)))
        railpath.extend([(xs[1]-.114, t-.25*sense, h0+.971)])
        for k in range(1, 7):
            a = pi/2*k/6
            railpath.append((xs[1]-.114+.114*sin(a), t-.25*sense, h0+.857+.114*cos(a)))
        railpath.append((xs[1], t-.25*sense, h0+.042))
        body.tube(railpath, .023, "steel", n=12)
        for x in xs:
            body.cyl((x, t-.25*sense, h0-.002), (x, t-.25*sense, h0+.061), .081, nosing, n=24, r2=.042)
    local_object(body, "换乘｜ЭМ-1М 双带机组 • " + ("北" if sign > 0 else "南"))

    # 与主厅 0.76 × 0.75 米板块对应，机头靠外侧先用石材收边。
    surround = Batch()
    for side in (-1, 1):
        y1, y2 = sorted((top_y, top_y+sign*3.145))
        for row in range(int(y1//.75), int(y2//.75)+1):
            a, b = max(row*.75, y1), min((row+1)*.75, y2)
            if b-a > .01:
                surround.box((side*2.123, (a+b)*.5, -.028), (.315, b-a-.0022, .056), "granite", .0013)
        surround.box((side*2.121, (y1+y2)*.5, -.146), (.32, y2-y1, .278), "grout")
        surround.box((side*1.994, top_y+sign*1.53, .008), (.052, 3.1, .024), nosing, .003)
    surround.finish("扶梯｜井口石材补边")
    service = Batch()
    # 实景机头前方为分块检修板，左右各有一列白色定位补丁。
    for j in range(7):
        x = (j-3)*.603
        for k in range(3):
            t = -(k+.5)*.57
            service.box((x, t, .001), (.599, .568, .0025), "扶梯｜检修盖", .0008)
        for k in (0, 1):
            t = -.16 if k == 0 else -1.572
            if j in (0, 6) or (k == 1 and j in (1, 3, 5)):
                service.box((x, t, .003), (.207, .193, .003), "扶梯｜乳白检修标", .001)
    for x in (-2.15, 2.15):
        service.box((x, -.879, .002), (.043, 1.77, .004), "steel", .001)
    service.box((0, -1.746, .002), (4.34, .044, .004), "steel", .001)
    # 垂直控制柜贴近石栏端头，手动开关、拉手与小喇叭各自有结构。
    x, t = 2.196, 2.824
    service.box((x, t, .782), (.324, .294, 1.538), "steel", .018)
    service.box((x, t, .049), (.368, .327, .098), "iron", .013)
    service.box((x, t, 1.56), (.364, .329, .045), "扶梯｜磨光不锈钢", .007)
    service.box((x, t-.154, 1.024), (.289, .019, .93), "扶梯｜检修盖", .005)
    for k in range(6):
        service.box((x, t-.165, 1.304+.018*k), (.222,.006,.007), "rubber")
    service.cyl((x, t-.165, 1.187), (x, t-.183, 1.187), .056, "iron", n=24)
    service.cyl((x, t-.183, 1.187), (x, t-.197, 1.187), .044,
                material("扶梯｜红色按钮", "#952127", .27), n=20)
    service.tube([(x+.107, t-.167, .824), (x+.107, t-.199, .846),
                  (x+.107, t-.199, 1.002), (x+.107, t-.167, 1.028)], .009, nosing)
    local_object(service, "扶梯｜检修盖板、定位标和控制柜")
    return top_y+sign*bottom


def twin_light(b, x, y, z, side):
    """下部前厅的双臂铜壁灯，以拍摄片 04:49、04:58 为依据。"""
    b.cyl((x, y, z), (x+.075*side, y, z), .112, "bronze", n=24, r2=.082)
    for sign in (-1, 1):
        p = (x+.247*side, y+.194*sign)
        b.tube([(x+.047*side, y, z), (x+.115*side, y+sign*.045, z-.06),
                (x+.226*side, y+sign*.164, z-.087), (*p, z-.073), (*p, z+.01)],
               [.026,.023,.022,.019,.023], "bronze", n=9)
        b.lathe((*p, z), [(.003,-.033),(.053,-.019),(.086,.026),(.082,.051),
                          (.063,.075),(.071,.108)], "bronze", n=16)
        b.lathe((*p, z), [(.065,.077),(.067,.101),(.080,.36),(.09,.388),(.079,.426),
                          (.005,.431)], "opal", n=18)
        b.lathe((*p, z), [(.081,.398),(.085,.424),(.058,.44),(.017,.446),(.006,.467)], "brass", n=16)
    light("换乘井 • 双臂灯", (x+.43*side, y, z+.212), 74, (1,.835,.709), .30)


def shaft(top_y, end_y, rise):
    """围合下层井道。机头后端的过梁下留有足够的通行净高。"""
    s = 1 if top_y < 0 else -1
    length = abs(end_y-top_y)
    red = "扶梯｜酒红石材"
    b = Batch()
    ymid = (top_y+end_y)*.5
    b.box((0, ymid, -rise-.396), (4.57, length, .77), "换乘｜下厅铺地")
    b.box((0, top_y-.038*s, -rise*.5-.18), (4.55, .089, rise+.18), "grout")
    for side in (-1, 1):
        x = side*2.275
        b.box((x, ymid, -rise*.5-.157), (.11, length, rise+.30), "grout")
        nx, nz = 13, 10
        for i in range(nx):
            for j in range(nz):
                t = length*(i+.5)/nx
                if j*rise/nz > .59*max(0, t-1.25)+1.27:
                    continue
                b.box((side*2.214, top_y+s*t, -rise*(j+.5)/nz-.219),
                      (.038, length/nx-.0021, rise/nz-.0019), red, .0012)
        for z, w, h, mat in [(-.054,.165,.108,"cream"),(-.133,.172,.053,"marble"),
                              (-.176,.20,.032,"cream"),(-.216,.164,.052,"marble")]:
            b.box((side*2.242, top_y+s*7.598, z), (w, 8.904, h), mat, .004)
        # 倾斜外侧的盖板填至井壁，不留直通机房的裸缝。
        outside = []
        for i in range(55):
            # 盖板从站台面以下开始。机头外侧的上层通行带已由花岗岩补边封闭。
            t = 3.08 + i*(length-3.08-1.18)/54
            a = max(0.0, min(1.0, (t-1.69)/(rise*sqrt(3))))
            h = .79-rise*a
            outside.append([(side*1.967, top_y+s*t, h), (side*2.212, top_y+s*t, h)])
        b.grid(outside, "扶梯｜褐红盖板", reverse=s*side < 0)
        b.grid([outside[-1],[(x,y,-rise-.04) for x,y,z in outside[-1]]],"扶梯｜酒红胶木",reverse=s*side<0)
        twin_light(b, side*2.181, top_y+s*11.82, -2.82 if rise > 6.4 else -2.62, -side)
    t0 = top_y+s*12.05
    b.box((0, t0+s*.105, -.481), (4.55,.24,.946), "marble", .017)
    for z, size in [(-.139, .081), (-.186,.055), (-.824,.064), (-.904,.078)]:
        b.box((0, t0-.019*s, z), (4.51,.071,size), "cream", .007)
    b.box((0, (t0+end_y)/2, -1.056), (4.47, abs(end_y-t0)+.05, .23), "plaster", .009)
    b.finish("换乘｜带剖面的下沉井与酒红石饰面")


def octagonal_vent(b, x, y, z, side):
    """八角铜风口与八瓣透空纹。"""
    axis = (x+side*.011, y, z)
    b.cyl((x, y, z), axis, .434, "rubber", n=8)
    for r, d in [(.43,.027),(.365,.014),(.235,.012),(.109,.015)]:
        b.tube([(axis[0]+side*.016, y+r*cos((k+.5)*pi/4), z+r*sin((k+.5)*pi/4))
                for k in range(8)], d, "bronze", n=7, closed=True)
    for k in range(8):
        a = k*pi/4
        path = []
        for i in range(14):
            p = i*tau/14
            r, w = .207+.108*cos(p), .081*sin(p)
            path.append((x+side*.038, y+r*cos(a)-w*sin(a), z+r*sin(a)+w*cos(a)))
        b.tube(path, .013, "brass", n=6, closed=True)


def lower_hall(y0, y1):
    """红石下厅及三道并列的小通道，与实际 6.3 / 6.5 米标高之间平滑找坡。"""
    collection("换乘 • 红石下厅与分流口")
    b = Batch()
    mid = (y0+y1)/2
    red = "扶梯｜酒红石材"
    floor = "换乘｜下厅铺地"
    half = 2.873
    arch_span = 3.55

    def ground(y):
        return -6.3-.2*(y-y0)/(y1-y0)

    def tiles(x, a, c, key):
        ny = max(1, ceil((c-a)/1.13))
        b.box((x, (a+c)*.5, -3.64), (.06,c-a,5.78), "grout")
        for j in range(ny):
            center = a+(j+.5)*(c-a)/ny
            for k in range(9):
                b.box((x, center, -6.506+(k+.5)*.638),
                      (.082, (c-a)/ny-.0018, .6362), key, .0013)
        b.box((x, (a+c)*.5, ground((a+c)*.5)+.042), (.115,c-a,.142), "black", .006)

    tiles(-half, y0, y1, red)
    tiles(half, y0, mid-arch_span, red)
    tiles(half, mid+arch_span, y1, red)
    for y in (y0, y1):
        for side in (-1, 1):
            b.box((side*(half+2.18)/2, y, -3.742), (half-2.18, .122, 5.6), red, .006)
        b.box((0, y, -.973), (5.65, .124, .433), "plaster", .011)
    b.face([(x,y,ground(y)-.003) for x,y in ((-half,y0),(half,y0),(half,y1),(-half,y1))], "grout")
    nrows=round((y1-y0)/.30)
    for j in range(nrows):
        a,c=[y0+(y1-y0)*(j+u)/nrows for u in (0,1)]
        for left,right in stretchers(half,j,5):
            b.face([(x,y,ground(y)) for x,y in ((left,a+.001),(right,a+.001),
                    (right,c-.001),(left,c-.001))],floor if j%13 else "换乘｜间色条石")
    pitch = (y1-y0)/12
    for i in range(12):
        y = y0+pitch*i
        rows = []
        for j in range(15):
            t = j/14
            z = -1.048+.18*sin(pi*t)
            rows.append([(-half,y+pitch*t,z), (half,y+pitch*t,z)])
        b.grid(rows, "plaster", reverse=True)
        b.box((0, y, -1.04), (2*half,.124,.149), "cream", .007)
        octagonal_vent(b, -half+.042, y+pitch*.5, -1.901, 1)
        if abs(y+pitch*.5-mid) > arch_span+.4:
            octagonal_vent(b, half-.042, y+pitch*.5, -1.901, -1)
    for i in range(5):
        y = mid+(i-2)*4.04
        twin_light(b, -half+.045, y, ground(y)+3.16, 1)
        if abs(y-mid) > arch_span+.44:
            twin_light(b, half-.045, y, ground(y)+3.16, -1)
    # 摄像机从窄通道进入下厅并右转，面对的是环线站名灯箱。
    b.box((-half+.078, mid+1.98, -3.71), (.116,1.80,.482), "iron", .026)
    b.face([(-half+.138,mid+1.113,-3.925),(-half+.138,mid+2.847,-3.925),
            (-half+.138,mid+2.847,-3.495),(-half+.138,mid+1.113,-3.495)], print_surface("line_5",1.22), UV_RECT)
    b.box((-half+.076,mid-1.09,-5.394), (.118,1.061,2.052), "iron", .012)
    b.box((-half+.148,mid-1.09,-5.394), (.036,.999,1.981), "steel", .009)
    b.cyl((-half+.20,mid-.683,-5.48), (-half+.20,mid-.683,-5.22), .016, "rubber", n=10)
    # 缩短支通道上方的顶面，侧口与厅内地面连续，轨道下方保留结构余量。
    x0, x1 = half-.045, 11.26
    for j in range(12):
        xa = half+(x1-half)*j/12
        xb = half+(x1-half)*(j+1)/12
        for k in range(10):
            ya = mid-arch_span+2*arch_span*k/10
            yb = mid-arch_span+2*arch_span*(k+1)/10
            b.face([(x, y, -6.4 + (ground(y)+6.4)*(x1-x)/(x1-half))
                    for x,y in ((xa,ya),(xb,ya),(xb,yb),(xa,yb))], floor)
    walls = [-arch_span, -1.67, 1.67, arch_span]
    for w in walls:
        b.box(((x0+x1)/2, mid+w, -5.164), (x1-x0,.211,2.5), "grout")
        for i in range(8):
            xa = x0 + (x1-x0)*(i+.5)/8
            for j in range(5):
                b.box((xa, mid+w, -6.41+(j+.5)*.499), ((x1-x0)/8-.0019, .239, .497),
                      "换乘｜米黄墙石", .0011)
        b.box(((x0+x1)/2, mid+w, -6.352), (x1-x0, .275, .097), "black", .006)
        b.box(((x0+x1)/2, mid+w, -3.919), (x1-x0, .278, .105), "cream", .005)
    for a, c in zip(walls, walls[1:]):
        cy, rad = mid+(a+c)/2, (c-a)/2
        rows = []
        for x in (x0, x1):
            rows.append([(x, cy-rad*cos(u*pi/28), -3.922+.438*sin(u*pi/28)) for u in range(29)])
        b.grid(rows, "plaster")
        b.grid([rows[0], [(x0, y, -.866) for x, y, _ in rows[0]]], red, smooth=False, reverse=True)
        for x in (5.47, 9.58):
            b.box((x,cy,-3.523), (1.343,.147,.082), "steel", .008)
            for side in (-1,1):
                b.cyl((x-.614,cy+side*.035,-3.584), (x+.614,cy+side*.035,-3.584), .018, "opal")
            light("换乘分流 • 日光灯", (x,cy,-3.67), 32, (.897,.942,1.), .52).visible_glossy = False
    guard_fence(b,(-2.50,mid+.14),(-2.50,mid+4.92),ground(mid+2.4))
    guard_fence(b,(-2.37,mid+.15),(-2.37,mid+3.39),ground(mid+1.8))
    b.finish("换乘｜红石前厅与三道拱廊")
    return x1, mid


def corridor_lamp(x, y, z, large=False):
    # 延用站台原型，灯具投光高度和方向依本层地面重新定位。
    import luminaires
    from kit import area

    if large:
        scale = .82
        luminaires.place("foyer", lambda: luminaires.main_geometry(True), (x,y,z), scale)
        light("换乘厅｜纪念章前大环灯", (x, y, z-1.39), 311, (1,.874,.757), 1.04).visible_glossy = False
        area("换乘厅｜大环灯下照", (x,y,z-1.84), (x,y,z-5), 250, 1.90, (1,.89,.778)).visible_glossy = False
    else:
        luminaires.place("small", luminaires.side_geometry, (x,y,z), .91)
        light("换乘廊｜八枝小灯", (x,y,z-.644), 221, (1,.90,.80), .45).visible_glossy = False
        area("换乘廊｜小灯下照", (x,y,z-1.012), (x,y,z-4.4), 111, .81, (1,.90,.80)).visible_glossy = False


def corridor_wall(pitch, bend=0, door=False, vent=False):
    """按 2025-02-13 照片分解黄釉花砖、白瓷拱线和贝壳形托饰。"""
    b = Batch()
    from surfaces import patina
    biscuit = material("换乘廊｜瓷砖基底", "#c8ae84", .42)
    glazes = []
    for i,color in enumerate(("#d3bc92","#c6a878","#d5b88d","#c7ac86","#aa8962")):
        key = f"换乘廊｜釉料 {i+1}"
        glazes.append(bpy.data.materials.get(key) or patina(key,color,.28,.57,15,.23,0,.0005))
    ivory = material("换乘廊｜牙色描边", "#f1e3c7", .31)
    W, spring, rise = pitch/2, 2.18, 1.265
    rad = 1.445

    def edge(x):
        return spring + rise*sqrt(max(0,1-(x/rad)**2))

    # 前后表面之间是实心墙体，沿顶边切出圆拱轮廓。
    verts = []
    for i in range(65):
        x = W*(i/32-1)
        verts.append([(x,0,.017), (x,0,edge(x)+.36)])
    b.grid(verts, biscuit, reverse=True, smooth=False)
    segments = 16 if bend else 1
    for k in range(segments):
        xx = -W+pitch*(k+.5)/segments
        b.box((xx,-.019,.079), (pitch/segments,.066,.155), "black", .003)
        b.box((xx,-.037,.146), (pitch/segments,.04,.019), "bronze", .002)
    tile_w = pitch/13
    step = .175
    # 每一枚菱形瓷砖与下一行错半砖，细凸棱在侧向近看时投影。
    for row in range(1, 20):
        z = .158+row*step
        for j in range(13):
            x = -W+tile_w*(j+.25+.5*(row%2))
            if z > edge(x)-.04 or (door and abs(x) < .58 and z < 2.18):
                continue
            frame = []
            for quadrant in range(4):
                for k in range(5):
                    u = k/5
                    if quadrant%2:
                        u = 1-u
                    dx = (tile_w/2)*(1-u*u*(3-2*u))
                    dz = step*u
                    px = x + dx*(1 if quadrant in (0,3) else -1)
                    pz = z + dz*(1 if quadrant in (0,1) else -1)
                    frame.append((px, -.006, min(edge(px), pz)))
            tile = (row*13+j*j+row*j*3) % 16
            color = glazes[4 if tile == 13 else tile % 4]
            b.mesh(frame+[(x,-.009,z)], [(20,k,(k+1)%20) for k in range(20)], color, True)
            b.tube(frame, .0089, ivory, n=5, closed=True)
            petals = []
            for k in range(24):
                rr = .029 if k%3 == 0 else .039
                petals.append((x+rr*cos(k*pi/12), -.012, z+rr*sin(k*pi/12)))
            b.mesh(petals+[(x,-.029,z)], [(24,k,(k+1)%24) for k in range(24)], "cream")
            b.ball((x,-.029,z), (.010,.004,.01), ivory, n=6, rings=3)
    for rr, d, r, mat in [(0,-.035,.037,"cream"),(.057,-.047,.024,"cream"),
                          (.092,-.036,.023,ivory),(.131,-.013,.021,"cream")]:
        arc = [((rad+rr)*cos(i*pi/52), d, spring+(rise+rr)*sin(i*pi/52)) for i in range(53)]
        b.tube(arc, r, mat, n=8)
    for sign in (-1, 1):
        for z, w, h, d in [(2.064, .33, .044, .115),(2.113,.382,.061,.142),
                            (2.191,.394,.088,.158),(2.257,.418,.034,.182)]:
            b.box((sign*(W-w/2), -.057, z), (w,d,h), "cream", .004)
        b.tube([(sign*rad, -.069, spring+.028), (sign*(rad+.011), -.085, spring-.051),
                (sign*(rad+.048), -.113, spring-.098), (sign*(rad+.098), -.102, spring-.087)],
               [.035,.04,.034,.017], "cream")
        # 相邻墙段各出半个贝壳托座，拼接后共用一个中心点。
        rows = []
        for r,z in [(.017,1.869),(.071,1.889),(.082,1.911),(.047,1.927),(.129,1.948),
                    (.212,2.005),(.235,2.039),(.242,2.059),(.256,2.066)]:
            row = []
            for k in range(31):
                angle = k*pi/60
                fluted = r*(1+.061*cos(angle*22))
                row.append((sign*(W-fluted*sin(angle)), -.799*fluted*cos(angle), z))
            rows.append(row)
        b.grid(rows, "cream", reverse=sign>0)
        for k in range(6):
            angle = .095+k*.205
            points = []
            for j in range(7):
                t = j/6
                points.append((sign*(W-.236*sin(angle)*t), -.074-.061*sin(t*pi),
                               2.283+.309*cos(angle)*t))
            b.tube(points, [.007,.021,.026,.028,.033,.030,.009], "plaster", n=7)
        b.tube([(sign*(W-.095*sin(k*pi/15)),-.162,2.325+.095*cos(k*pi/15))
                for k in range(16)], .013, "cream", n=7)
        b.tube([(sign*(W-.258*j/9),-.151,2.333-.048*sin(j/9*pi)) for j in range(10)],
               .012, "cream", n=7)
    if vent:
        b.cyl((0,-.014,2.34), (0,-.079,2.34), .261, "cream", n=8)
        b.cyl((0,-.077,2.34), (0,-.088,2.34), .203, "iron", n=8)
        for i in range(8):
            a = i*pi/4
            b.cyl((0,-.101,2.34), (.194*cos(a),-.101,2.34+.194*sin(a)), .012, "bronze", n=7)
    if door:
        b.box((0,-.046,1.088), (1.065,.115,2.175), "iron", .006)
        b.box((0,-.112,1.073), (.962,.055,2.084), "steel", .006)
        b.box((0,-.146,1.865), (.282,.011,.109), material("换乘｜检修门牌", "#9b262c", .38), .003)
        b.cyl((.373,-.185,.932), (.373,-.185,1.201), .016, "iron")
    if bend:
        # 内、外弧均按曲率映射网格，悬挑的檐饰随墙面转弯。
        transformed = []
        for x,y,z in b.v:
            a = x*pi/(8*pitch)
            r = bend-y
            transformed.append((r*sin(a)*(1 if bend>0 else -1), bend-r*cos(a), z))
        b.v = transformed
    return b.finish("换乘廊｜黄釉花砖、白瓷线脚与贝壳托饰")


def guard_fence(batch, start, end, h=-6.4):
    x0, y0 = start
    x1, y1 = end
    dx, dy = x1-x0, y1-y0
    length = sqrt(dx*dx+dy*dy)
    n = max(1, round(length/1.73))
    for j in range(n):
        def point(t, z):
            return (x0+dx*(j+t)/n, y0+dy*(j+t)/n, h+z)

        batch.tube([point(.01,.115),point(.01,.987),point(.025,1.024),
                    point(.05,1.053),point(.95,1.053),point(.975,1.024),
                    point(.99,.986),point(.99,.116)], .015, "steel", n=8)
        batch.cyl(point(.01,.144),point(.99,.144),.012,"steel", n=8)
        for side in (.088,.912):
            x,y,_ = point(side,0)
            batch.cyl((x,y,h), (x,y,h+.148), .015, "iron", n=8)
            plate = Batch()
            plate.box((0,0,0),(.055,.46,.009),"steel",.002)
            batch.mesh([(x+(dx*u-dy*v)/length,y+(dy*u+dx*v)/length,h+.005+z)
                        for u,v,z in plate.v],plate.f,"steel")
        # IMG_1332 中两束细杆朝外弓起，中央有带菱牌的细杆。
        for sign in (-1,1):
            for i in range(5):
                t=.5+sign*(.074+.078*i)
                batch.tube([point(t+sign*.103*n/length*sin(k*pi/14),.144+.901*k/14)
                            for k in range(15)],.008,"steel",n=7)
        batch.cyl(point(.5,.144),point(.5,1.047),.006,"steel",n=8)
        for sign in (-1,1):
            diamond=[point(.5+u*n/length,.603+v) for u,v in
                     ((-.126,0),(0,.181),(.126,0),(0,-.181))]
            batch.face([(x-dy/length*.005*sign,y+dx/length*.005*sign,z)
                        for x,y,z in diamond[::sign]], "steel")


def stretchers(half, row, count):
    """每两排错开半块，切砖止于两侧边线，缝宽 2 mm。"""
    width = 2*half/count
    for k in range(count+row%2):
        x = -half+width*(k-.5*(row%2))
        yield max(-half,x)+.001, min(half,x+width)-.001


def transfer_corridor(x0, center):
    """文保图第 31 页的直廊、弯道和支通道口，完整横向剖面。"""
    collection("换乘 • 黄釉花砖步行廊")
    floor, pitch, half = -6.4, 3.64, 3.55
    straight, radius = pitch*11, 10.72
    length = straight+radius*pi/2
    b = Batch()

    def pt(t, offset, z):
        if t <= straight:
            return (x0+t, center-offset, floor+z)
        a = (t-straight)/radius
        return (x0+straight+(radius-offset)*sin(a), center-radius+(radius-offset)*cos(a), floor+z)

    def crown(v):
        return 2.175+2.987*sqrt(max(0, 1-(v/half)**2))

    def roof(u, v):
        return max(crown(v), 2.18+1.36*sqrt(max(0,1-(u/1.52)**2)))

    # 踩踏面、主拱与横向小拱都有连续曲线，实墙在横拱顶线闭合。
    for i in range(15):
        seg = pitch if i < 11 else radius*pi/8
        t0 = pitch*i if i < 11 else straight+(i-11)*seg
        rows = []
        for j in range(33):
            u = j/32
            ts = t0+u*seg
            row = []
            for k in range(49):
                offset = -half*cos(k*pi/48)
                row.append(pt(ts, offset, roof((u-.5)*pitch, offset)))
            rows.append(row)
        b.grid(rows, "plaster")
        rows_count = 12 if i<11 else 14
        for j in range(rows_count):
            ta, tb = t0+j*seg/rows_count, t0+(j+1)*seg/rows_count
            for k,(a,c) in enumerate(stretchers(half,j,6)):
                h = -.0006 if (i+j+k)%3 else 0
                b.face([pt(ta+.001,a,h),pt(tb-.001,a,h),
                        pt(tb-.001,c,h),pt(ta+.001,c,h)], "换乘｜下厅铺地" if j else "换乘｜间色条石")
            b.face([pt(ta,-half,-.003),pt(tb,-half,-.003),
                    pt(tb,half,-.003),pt(ta,half,-.003)], "grout")
    # 弧墙和地砖的等分数不同。用连续的砂浆层托住内、外弯处的三角形切边。
    subfloor = [0]+[straight+k*radius*pi/192 for k in range(97)]
    b.grid([[pt(t,-half-.085,-.009),pt(t,half+.085,-.009)] for t in subfloor],
           "grout",smooth=False)
    for side in (-1,1):
        b.grid([[pt(t,side*(half+.056),z) for z in (-.137,2.327)] for t in subfloor],
               "grout",smooth=False)
    # 将三条分流小拱与主廊穹顶间的侧墙收口。
    b.box((x0,center,floor-.045),(.153,2*half+.011,.083),"grout")
    # 弯廊以等角网格结束，斜厅拱口按等距网格放样，之间加一圈薄抹灰收口。
    collar = []
    for dy,inset in ((-.11,-.107),(-.103,.004),(-.08,.014),(.08,.014),(.105,.004),(.11,-.106)):
        collar.append([pt(length+dy,(half-inset)*cos(a*pi/96),
                          2.175+(2.987-inset)*sin(a*pi/96)) for a in range(97)])
    b.grid(collar,"plaster")
    x,y,z = pt(length,0,0)
    b.box((x,y,z-.041),(2*half,.131,.074),"grout")
    edges = [-3.55, -1.67, 1.67, 3.55]
    for a, c in zip(edges,edges[1:]):
        for i in range(28):
            u, v = i/28, (i+1)/28
            left, right = a+(c-a)*u, a+(c-a)*v
            b.face([pt(0,left,2.478+.438*sin(pi*u)),pt(0,right,2.478+.438*sin(pi*v)),
                    pt(0,right,max(2.48,crown(right))),pt(0,left,max(2.48,crown(left)))], "plaster")
    for sign in (-1,1):
        for scale, y, z in [(.51, .79, 4.382), (.702,1.803,3.731)]:
            points = []
            for j in range(26):
                angle = j/25*1.63*pi
                r = scale*(1-j/33)
                points.append(pt(.053, sign*(y+r*cos(angle)), z+r*sin(angle)))
            b.tube(points, [.059-.032*k/25 for k in range(26)], "plaster", n=7)
    templates = {}
    for side in (-1,1):
        for i in range(15):
            curved = i >= 11
            ang = ((i-11)+.5)*pi/8 if curved else 0
            axis = straight+radius*ang if curved else (i+.5)*pitch
            curve_radius = (radius-side*half)*side if curved else 0
            key = curve_radius, (i == 6 and side == 1), (i in (2,8))
            if key not in templates:
                obj = templates[key] = corridor_wall(pitch,*key)
            else:
                obj = instance(templates[key], "换乘廊｜白瓷连拱", (0,0,0))
            obj.location = pt(axis,side*half,0)
            obj.rotation_euler.z = -ang + (pi if side>0 else 0)
    for i in range(9):
        t = 3.78 + i*6.136
        corridor_lamp(*pt(t,0,crown(0)-.01))
    b.tube([pt(k*length/64,0,crown(0)-.014) for k in range(65)], .007, "iron", n=5)
    guard_fence(b, (x0+.11,center), (x0+10.67,center))
    b.finish("换乘廊｜连续筒拱、分流栏与石板地面")
    return pt(length,0,0)


def medal_panel(b, x, y, floor):
    """斜厅尽端的纪念章壁画。把现场侧视图中的镶嵌部分校回拱内，边框另建。"""
    from surfaces import bump, image_node, multiply, noise, scale_add, wire

    radius, spring = 2.995, floor+2.168
    mat = material("换乘｜纪念章石材镶嵌", "#c5ab79", .24)
    bs = mat.node_tree.nodes["Principled BSDF"]
    color = image_node(mat, ASSET_DIR/"commemorative.jpg", None, box=False)
    wire(mat, multiply(mat, color, (1.02, 1.03, 1.10), (-415,280)), bs.inputs["Base Color"])
    wear = noise(mat, (-989,-151), 37, 3, .46)
    wire(mat, scale_add(mat, wear, .191, .144, (-488,71)), bs.inputs["Roughness"])
    bump(mat, wear, .00127, .33)

    def uv(q, h):
        # 以拱顶、旗杆尖端、纪念章和丝带对应点估计单应关系。
        w = 1+.246*q+.11*h
        u = (430*q-24*h+390)/w
        v = (183*q-408*h+714)/w + 19.5*max(0,-q)*h
        # 原照左下方仅缺少一条无图案的大理石，沿石材方向收窄采样。
        u = abs(u) if u < 0 else u
        return min(.999, u/660), 1-v/880

    def wall(q, h):
        return (x-.036, y-radius*q, spring+radius*h)

    for i in range(80):
        q0, q1 = -cos(pi*i/80), -cos(pi*(i+1)/80)
        for j in range(16):
            quad = []
            for q, s in ((q0,j), (q1,j), (q1,j+1), (q0,j+1)):
                h = -.045 + (.045+sqrt(max(0,1-q*q)))*s/16
                quad.append((q, h))
            b.face([wall(*p) for p in quad], mat, [uv(*p) for p in quad])

    def ring(r, depth, a):
        return (x-depth, y+r*cos(a), spring+r*sin(a))

    profile = [(0,.036),(.013,.065),(.018,.281),(.048,.316),(.071,.316),
               (.083,.298),(.106,.279),(.129,.283),(.173,.322),(.232,.317),
               (.286,.286),(.299,.281),(.329,.302),(.353,.314),(.394,.301),
               (.414,.252),(.447,.117),(.454,.075),(.479,.054),(.487,.003)]
    b.grid([[ring(radius+d,depth,pi*i/112) for i in range(113)] for d,depth in profile],
           "plaster", reverse=True)
    # 拱腹的一列凹格与八瓣白花。每一朵均独立于墙上的图像。
    for k in range(19):
        a = pi*(k+.5)/19
        dark = [ring(radius+.016,d,a+u) for u,d in
                [(-.026,.102),(.026,.102),(.026,.248),(-.026,.248)]]
        b.face(dark, "iron")
        for j in range(8):
            aa = j*pi/4
            curve = []
            for i in range(7):
                r = .069*i/6
                curve.append(ring(radius-.002-.013*sin(i*pi/6), .175+r*cos(aa),
                                  a+r*sin(aa)/radius))
            b.tube(curve, [.006,.012,.017,.019,.016,.012,.003], "cream", n=6)
        b.ball(ring(radius-.016, .175, a), .023, "plaster", n=9, rings=5)

    # 矮石栏和裸装的配管按 2025 年远景照片布置。
    for left, right, n in [(-3.72,-1.93,6), (-1.05,3.84,17)]:
        cy, span = (left+right)/2, right-left
        for h, width, thick in [(.07,.26,.14),(.156,.238,.041),(.872,.217,.047),(.916,.254,.052)]:
            b.box((x-.562,y+cy,floor+h), (width,span,thick), "marble", .007)
        for j in range(n+1):
            yy = y+left+.067+(span-.134)*j/n
            if j in (0, n) or j%6 == 0:
                b.box((x-.562,yy,floor+.509), (.196,.146,.722), "marble", .004)
                continue
            b.lathe((x-.562,yy,floor),
                    [(.062,.161),(.065,.194),(.041,.228),(.026,.292),(.046,.41),
                     (.06,.473),(.059,.523),(.041,.562),(.059,.587),(.060,.614),
                     (.029,.721),(.025,.779),(.049,.819),(.049,.853)], "cream", n=12)
    for offset, height in [(-3.84,3.45),(-3.58,3.89),(3.90,3.74),(3.74,3.22)]:
        b.cyl((x-.239,y+offset,floor), (x-.239,y+offset,floor+height), .019, "cream", n=9)
        b.box((x-.255,y+offset,floor+height), (.16,.158,.165), "cream", .007)
        b.cyl((x-.319,y+offset,floor+height), (x-.359,y+offset,floor+height), .046, "steel", n=12)


def operator_booth(b, x, y):
    """下客端玻璃值守室，座位空置。近旁圆形小工作灯照亮面板。"""
    clear = material("换乘｜岗亭透明玻璃", "#9abbb8", .12)
    clear.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .13
    edge = material("换乘｜岗亭白漆", "#dadbd6", .32, .57)
    for z, height, w in [(.044,.084,1.012),(.818,.048,.981),(2.097,.067,1.043),(2.156,.065,1.11)]:
        b.box((x,y,z), (w,w+.16,height), edge, .012)
    for side in (-1,1):
        for sign in (-1,1):
            b.box((x+side*.462,y+sign*.561,1.069), (.043,.042,2.024), edge, .005)
        b.box((x+side*.461,y,.439), (.035,1.09,.714), edge, .003)
        b.box((x,y+side*.561,.443), (.914,.032,.714), edge, .004)
        b.face([(x+side*.456,y+q*.549,z)
                for q,z in [(-1,.84),(1,.84),(1,2.083),(-1,2.083)]], clear)
        b.face([(x+q*.451,y+side*.557,z)
                for q,z in [(-1,.84),(1,.84),(1,2.083),(-1,2.083)]], clear)
        for k in range(15):
            b.box((x+side*.482, y-.514+.074*k, .416), (.013,.024,.651), "steel", .004)
    b.box((x, y+.28, .865), (.871,.435,.048), "iron", .006)
    b.box((x, y+.31, .939), (.464,.207,.101), "steel", .007)
    for j in range(5):
        b.cyl((x+(j-2)*.081,y+.301,.975),(x+(j-2)*.081,y+.301,1.012),
              .019, "扶梯｜红色按钮" if not j else "rubber", n=9)
    b.box((x, y-.324, 1.064), (.434,.071,.44), "rubber", .027)
    b.box((x, y, 2.205), (.702,.829,.04), "iron", .013)
    b.cyl((x-.347,y+.42,.879),(x-.347,y+.42,1.241),.011,"steel",n=8)
    b.ball((x-.347,y+.42,1.237),(.083,.083,.058),"opal",n=12,rings=6)


def long_bank(origin, angle, half):
    """通往 1 号线方向的 ЭМ-4 四带斜井，提升 37.9 米，上接四柱换乘厅。"""
    rise = 37.9
    lead, ease = 1.611, 1.59
    incline = rise*sqrt(3)
    end = 2*lead+incline+ease
    b, covers = Batch(), Batch()
    brown, bright = "扶梯｜酒红胶木", "扶梯｜磨光不锈钢"

    def level(y):
        t = max(0, min(y-lead, incline+ease))
        if t < ease:
            return t*t/(2*ease*sqrt(3))
        if t < incline:
            return (t-ease/2)/sqrt(3)
        return rise-(incline+ease-t)**2/(2*ease*sqrt(3))

    def world(x, y, z):
        return (origin[0]+x*cos(angle)-y*sin(angle), origin[1]+x*sin(angle)+y*cos(angle),
                origin[2]+z)

    def place(obj):
        obj.location = origin
        obj.rotation_euler.z = angle

    # 白色筒拱与两端的加厚圈肋。外侧检修面同样按实际找坡。
    def section(y, inset):
        h = level(y)+2.185
        return [((half-inset)*cos(k*pi/60), y, h+(4.193-inset)*sin(k*pi/60))
                for k in range(61)]

    span = [end*i/90 for i in range(91)]
    b.grid([section(y,0) for y in span], "plaster")
    # 大厅与筒拱沿不同的方向划分网格，实体环带搭接两端不同步的拱边。
    b.grid([section(y,w) for y,w in ((-.132,-.20),(-.121,.009),(-.073,.039),
                                     (.06,.044),(.125,.022),(.154,-.17))],"plaster")
    for y in (.18, end-.18):
        b.grid([section(y+d,offset) for d,offset in [(-.18,.004),(-.158,.047),(-.113,.079),
                                                     (.116,.079),(.156,.047),(.18,.004)]],
               "plaster")
    for side in (-1, 1):
        b.grid([[(side*half,y,level(y)-.45), (side*half,y,level(y)+2.19)]
                for y in span], "plaster", reverse=side>0)
        b.grid([[(side*3.764,y,level(y)+.68), (side*half,y,level(y)+.68)]
                for y in span], "扶梯｜褐红盖板", reverse=side<0)
        for y in (0, end):
            b.box((side*(3.77+half)/2,y,level(y)+.337),
                  (half-3.77,.061,.684),"扶梯｜酒红胶木",.006)
            b.box((side*(3.77+half)/2,y,level(y)+.674),
                  (half-3.77,.062,.048),bright,.006)
        for r, z, mat in [(.019,.723,bright),(.044,.773,brown)]:
            b.tube([(side*(half-.027),y,level(y)+z) for y in span], r, mat, n=8)
    b.grid([[(-half,y,level(y)-.376), (half,y,level(y)-.376)] for y in span], "iron")

    path = [.49+(end-.98)*i/96 for i in range(97)]
    for k in range(-2,3):
        x = 1.72*k
        for side in (-1, 1):
            xs = x+side*.345
            for lo, hi, mat in [(-.38,.15,"iron"),(.15,.26,bright),(.26,.755,brown),(.755,.821,bright)]:
                b.grid([[(xs,y,level(y)+lo),(xs,y,level(y)+hi)] for y in path], mat,
                       reverse=side>0)
            b.tube([(xs-side*.054,y,level(y)+.793) for y in path], .032, bright, n=10)
            head = [(.49-.406*sin(a*pi/28), .442-.406*cos(a*pi/28)) for a in range(29)]
            tail = [(end-y, rise+z) for y,z in head[::-1]]
            belt_sweep(b,x+side*.304,head+[(y,level(y)+.848) for y in path[1:-1]]+tail)
        for a,c in zip(path,path[1:]):
            b.face([(x+u,y,level(y)+.767) for u,y in [(-.345,a),(.345,a),(.345,c),(-.345,c)]],
                   "扶梯｜褐红盖板")
            b.cyl((x-.331,a,level(a)+.767),(x+.331,a,level(a)+.767),.0017,"iron",n=5)
        for y0, direction in [(.49,1), (end-.49,-1)]:
            outline = [(y0-direction*.361*sin(a*pi/25), level(y0)+.412-.361*cos(a*pi/25))
                       for a in range(26)]
            b.grid([[(x-.344,y,z),(x+.344,y,z)] for y,z in outline], bright, reverse=direction>0)
            for side in (-1,1):
                b.face([(x+side*.344,y,z) for y,z in outline], brown)
        if abs(k) == 2:
            continue
        for j in range(12):
            y = 1.03+(end-2.06)*j/11
            z = level(y)+.765
            # 顶端带齿的黄铜盖、乳白渐扩玻璃和深色铸座，与 02:23 实景相同。
            b.lathe((x,y,z), [(.113,0),(.126,.019),(.113,.054),(.086,.071),(.068,.118),
                              (.062,.215),(.081,.234),(.088,.265),(.079,.289)], "bronze", n=16)
            b.lathe((x,y,z), [(.071,.279),(.078,.30),(.084,.495),(.095,.633),(.101,.652),
                              (.087,.669),(.081,.678)], "opal", n=20)
            b.lathe((x,y,z), [(.086,.677),(.106,.689),(.111,.719),(.064,.729),(.018,.747),
                              (.018,.788),(.027,.791),(.028,.811),(.002,.815)], "brass", n=16)
            for q in range(10):
                a = q*pi/5
                b.ball((x+.103*cos(a),y+.103*sin(a),z+.719), (.014,.014,.022), "brass", n=6,rings=4)
            if k == 0 and j%2:
                b.ball((x,y-.235,level(y-.235)+.772), (.079,.108,.074), "opal", n=12,rings=7)
            light("换乘｜扶梯立灯", world(x,y,z+.483), 48, (1,.884,.771), .21)

    # 踏板上表面始终水平，与斜置的侧板分开处理。
    n = round((end-1.22)/.356)
    pitch = (end-1.22)/n
    step = step_casting(pitch)
    for j in range(n):
        y = .61+pitch*(j+.5)
        for k in range(4):
            p = world((k-1.5)*1.72,y,level(y))
            ob = step if j == k == 0 else instance(step,"ЭМ-4｜连续梯级",p)
            ob.location = p
            ob.rotation_euler.z = angle+pi

    for y, sign in ((0,1),(end,-1)):
        covers.box((0,y+.056*sign,level(y)-.235),(2*half,.143,.442),"iron")
        for j in range(15):
            covers.box((((j+.5)/15-.5)*2*half,y+.308*sign,level(y)-.037),
                       (half*2/15-.002,.623,.073), "踏步｜铝合金", .004)
        for k in (-1.5,-.5,.5,1.5):
            covers.box((1.72*k,y+.598*sign,level(y)+.004), (1.023,.079,.013), bright, .002)
    for x in (-3.448,0.,3.448):
        covers.tube([(x,-.992,.014),(x,-.992,.984),(x,-.953,1.02),
                     (x,-.336,1.02),(x,-.291,.984),(x,-.291,.014)], .022, "steel", n=10)
    operator_booth(covers,-1.729,-1.074)
    guard_fence(covers, (.166,-1.27),(.166,-9.79),0)
    guard_fence(covers, (.166,-9.79),(.927,-12.302),0)
    guard_fence(covers, (.927,-12.302),(3.965,-11.993),0)
    place(b.finish("换乘｜四带主斜井、胶木机壳与三排立灯"))
    place(covers.finish("换乘｜上下梳板、空岗亭及分流围栏"))
    import upper
    upper.build(world(0,end,rise),angle,half)


def transfer_foyer(cx, cy, floor):
    """按换乘层平面图复原不规则转折厅，纪念章正对四带机下客区。"""
    collection("换乘 • 纪念章厅与四带主斜井")
    b = Batch()
    rx, breadth, end = cx+3.55, 8.44, 16.41
    sine, cosine = sqrt(1-.3**2), .30
    v0, v1 = -7.10*cosine, breadth*sine
    mid, half = (v0+v1)/2, (v1-v0)/2

    def point(t, v, z):
        # 下行影像 03:29，纪念章左边必须能看到步行廊。图纸的纸面 Y 向下。
        return (rx-sine*t+cosine*v, cy-cosine*t-sine*v, floor+z)

    def start(v):
        return cosine*v/sine if v > 0 else -sine*v/cosine

    def crown(v):
        return 2.185+4.193*sqrt(max(0,1-((v-mid)/half)**2))

    def entrance(v):
        return 2.175+2.987*sqrt(max(0,1-((v/cosine+3.55)/3.55)**2))

    # 入口截面与弯廊末端重合，斜厅的筒拱在局部升高以包住较小的拱洞。
    coords = [v0+(0-v0)*j/52 for j in range(52)] + [v1*j/86 for j in range(87)]
    for i in range(20):
        rows = []
        for q in (i/20,(i+1)/20):
            level = []
            for v in coords:
                h = crown(v)
                if v <= 0:
                    h += max(0,entrance(v)-h+.13)*max(0,1-q*6)**2
                level.append(point(start(v)*(1-q)+end*q, v, h))
            rows.append(level)
        b.grid(rows,"plaster",reverse=True)
    for a,c in zip(coords,coords[1:]):
        b.face([point(start(a),a,-.003),point(start(c),c,-.003),point(end,c,-.003),point(end,a,-.003)],
               "grout")
        if c <= 0:
            b.face([point(start(a),a,entrance(a)),point(start(c),c,entrance(c)),
                    point(start(c),c,max(crown(c),entrance(c)+.13)),
                    point(start(a),a,max(crown(a),entrance(a)+.13))],"plaster")
        else:
            b.face([point(start(a),a,2.127),point(start(c),c,2.127),
                    point(start(c),c,crown(c)),point(start(a),a,crown(a))], "plaster")
    # 斜厅的两条边线由两种方向的墙相交形成，按墙线裁切条石。
    for j in range(55):
        ta,tb = j*end/55+.001,(j+1)*end/55-.001
        for a,c in stretchers(half,j,9):
            lo,hi=max(mid+a,-tb*cosine/sine),min(mid+c,tb*sine/cosine)
            if lo>=hi:
                continue
            edge = [lo]+[v for v in (-ta*cosine/sine,ta*sine/cosine) if lo<v<hi]+[hi]
            cut=[point(max(start(v),ta),v,0) for v in edge]
            cut.extend(point(tb,v,0) for v in (hi,lo) if tb>start(v)+.00001)
            if len(cut)>=3:
                b.face(cut, "换乘｜下厅铺地" if j%12 else "换乘｜间色条石")
    b.box((rx+.031,cy-breadth*.5,floor+1.06),(.065,breadth+.025,2.17),"grout")
    for i in range(12):
        for j in range(4):
            b.box((rx,cy-breadth*(i+.5)/12,floor+.537*(j+.5)), (.051,breadth/12-.002,.535),
                  "换乘｜米黄墙石", .001)
    for s in (-1,1):
        y = cy-breadth*.5+s*3.662
        for h,t,d,mat in [(2.068,.063,.175,"marble"),(2.113,.037,.212,"bronze"),
                           (2.148,.056,.225,"cream")]:
            b.box((rx-.047,y,floor+h), (d,1.12,t), mat, .003)
        v = v0 if s < 0 else v1
        backing = Batch()
        backing.box((0,0,0),(.073,end-start(v)+.02,2.213),"grout")
        b.mesh([point((start(v)+end)/2+y,v+s*.045-x,1.091+z)
                for x,y,z in backing.v],backing.f,"grout")
        for j in range(4):
            for i in range(16):
                t = start(v)+(end-start(v))*(i+.5)/16
                ob = Batch()
                ob.box((0,0,0), (.077,(end-start(v))/16-.0017,.544), "换乘｜米黄墙石", .0014)
                b.mesh([point(t+y,v-x,.546*(j+.5)+z) for x,y,z in ob.v], ob.f, "换乘｜米黄墙石")
        for h,r,mat in [(2.102,.026,"bronze"),(2.145,.056,"cream"),(.057,.069,"black")]:
            b.cyl(point(start(v),v-s*.047,h),point(end,v-s*.047,h),r,mat,n=8)
    b.box((rx-.041,cy-breadth*.5,floor+.051),(.093,breadth,.107),"black",.004)
    medal_panel(b,rx,cy-breadth*.5,floor)
    b.finish("换乘｜相交拱顶与纪念章厅石栏")

    corridor_lamp(*point(7.682,mid,crown(mid)-.013),large=True)
    angle = atan2(sine,-cosine)
    cabinet = Batch()
    cabinet.box((0,0,0), (.192,.541,.761), "扶梯｜红色按钮", .011)
    cabinet.box((.099,0,0), (.023,.513,.727), "扶梯｜红色按钮", .007)
    cabinet.box((.121,.186,0), (.019,.029,.122), "steel", .004)
    obj = cabinet.finish("换乘｜墙面红色设备箱")
    obj.location = point(4.92,v1-.149,1.537)
    obj.rotation_euler.z = angle
    long_bank(point(end,mid,0),angle,half)


def information_display():
    """2024 年中部实景可见的明亮竖屏和红色求助柱，背面也能取景。"""
    b = Batch()
    rail = material("屏幕｜灰色面板", "#969995", .28, .67)
    dark = material("屏幕｜磨砂深灰", "#242429", .28, .61)
    border = material("屏幕｜黑玻璃边", "#111117", .125, .24)
    cinnabar = material("屏幕｜紧急呼叫", "#92252d", .32, .24)
    b.box((0, 0, .055), (1.14, .435, .105), "steel", .023)
    b.box((0, 0, .128), (1.079, .325, .066), "rubber", .008)
    b.box((0, 0, 1.199), (1.039, .258, 2.132), dark, .038)
    b.box((-.562, 0, 1.126), (.175, .259, 2.164), cinnabar, .036)
    for side in (-1, 1):
        b.box((0, side*.135, 1.477), (.943, .022, 1.539), border, .008)
        display_face(b, .827, 1.47, side*.149, 1.48, print_surface("display", 1.68), -side)
        b.box((0, side*.133, .425), (.94, .026, .539), rail, .011)
        for i in range(5):
            x = (i-2)*.123
            b.cyl((x-.146, side*.149, .159), (x+.146, side*.149, .695), .003, dark, n=6)
            b.cyl((x+.146, side*.149, .159), (x-.146, side*.149, .695), .003, dark, n=6)
        b.box((-.565, side*.133, 1.809), (.099, .018, .107), "cream", .006)
        b.box((-.565, side*.144, 1.809), (.074, .013, .079), cinnabar, .003)
        b.cyl((-.565, side*.147, 1.82), (-.565, side*.157, 1.82), .008, "cream", n=10)
        b.box((-.565, side*.155, 1.796), (.015, .006, .025), "cream", .002)
    for z in (.235, .32, 1.51, 1.69, 2.10):
        b.box((.52, 0, z), (.008, .116, .004), border)
    b.box((-.652, 0, 1.224), (.039, .188, .428), "steel", .008)
    for z in (1.13, 1.31):
        b.cyl((-.671, 0, z), (-.689, 0, z), .047, dark)
        b.cyl((-.689, 0, z), (-.697, 0, z), .039, cinnabar if z < 1.2 else "glass")
    b.finish("中部｜双面信息屏与求助柱").location = (0, .85, 0)


def wayfinding():
    collection("换乘 • 灯箱与地面导向")
    wayfinding_sign("厅中｜换乘与喀山站出口", (0, HOLES[0][3]-.137, 2.50), 1.76, 0, .85,
                 "transfer", "transfer_back")
    for x in (-5.5, 5.5):
        for y in (-45., -31.5, -13.5, 4.5, 22.5, 31.5):
            # 看向 +X 时右方为 -Y。站台和厅中两面的箭头需要对应。
            behind = y > -26.65
            if behind:
                first, second = "side_right_both", "side_left_both"
            else:
                first, second = "side_left", "side_right"
            wayfinding_sign("柱间｜双面换乘导视", (x, y, 3.009), 2.035, -pi/2, 3.975, first, second)
    information_display()
    b = Batch()
    b.face([(1.022, -28.993, .0013), (4.072, -28.993, .0013),
            (4.072, -28.493, .0013), (1.022, -28.493, .0013)],
           print_surface("ground", alpha=True), UV_RECT)
    b.finish("地面｜喀山站与 1 号线指引")


def build():
    collection("换乘 • 中央双带扶梯")
    escalator_materials()
    north = escalator(HOLES[0][2], 1, 6.3)
    south = escalator(HOLES[1][3], -1, 6.5)
    shaft(HOLES[0][2], north, 6.3)
    shaft(HOLES[1][3], south, 6.5)
    portal_x, portal_y = lower_hall(north, south)
    transfer_foyer(*transfer_corridor(portal_x, portal_y))
    collection("换乘 • 雕花栏板及端柱")
    balustrades()
    wayfinding()
