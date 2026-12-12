"""四带斜井上口。局部 +Y 朝上行，+X 是旅客右侧，原点在梳板外沿。"""
from math import cos, sin, pi, hypot, ceil
import numpy as np
from kit import Batch, ROOT, light, material, collection, instance
from surfaces import image_node, patina, noise, bump, scale_add, wire

H = 3.39
YELLOW = "上厅｜赭黄陶质花饰"
VINE = "上厅｜红白釉砖"
STONE = "换乘｜米黄墙石"
IVORY = "上厅｜柱缝白釉"


def glazes():
    patina(YELLOW, "#dfb763", .31,.48,6,.12,displace=.00035)
    patina(IVORY, "#eddec1", .21,.29,19,.043,displace=.00016)
    mat = material(VINE, "#842d30", .204)
    tex = ROOT/"assets/transfer/upper_vine.png"
    height = tex.with_name("upper_vine_height.png")
    shader = mat.node_tree.nodes['Principled BSDF']
    shader.inputs['Coat Weight'].default_value=.23
    shader.inputs['Coat Roughness'].default_value=.17
    color = image_node(mat,tex,None,(-930,451),box=False)
    wire(mat,color,shader.inputs['Base Color'])
    high = image_node(mat,height,None,(-930,-401),box=False,data=True)
    bump(mat,high,.0037,.59)
    wire(mat,scale_add(mat,noise(mat,(-820,5),12,3,.58),.135,.132,(-430,70)),
         shader.inputs['Roughness'])
    return high.node.image


def tile(height):
    """一块共享的雕花釉砖。将卷草和串珠的主体高度转换成可投影的网格。"""
    w,h=height.size
    pixels=np.empty(w*h*4,dtype='float32')
    height.pixels.foreach_get(pixels)
    field=pixels.reshape(h,w,4)[:,:,0]
    e=.41*sin(pi/8)/cos(pi/8)-.001
    nu,nv=80,90
    # 对高度场作小范围面积平均，玻璃质地的细小起伏留给着色器。
    u=np.linspace(0.,1.,nu+1)
    v=np.linspace(0.,1.,nv+1)
    relief=np.zeros((nv+1,nu+1))
    for a in (-4,0,4):
        for c in (-4,0,4):
            relief+=field[np.ix_(np.clip((v*(h-1)).round().astype(int)+a,0,h-1),
                                 np.clip((u*(w-1)).round().astype(int)+c,0,w-1))]/9
    b=Batch()
    b.grid([[(.41+.009*(relief[j,i]-.19),e*(2*s-1),.4*t) for i,s in enumerate(u)]
            for j,t in enumerate(v)],VINE)
    uv=[(s,t) for t in v for s in u]
    b.uv={i:[uv[q] for q in face] for i,face in enumerate(b.f)}
    return b.finish("上厅｜单块釉面卷草浮雕砖")


def pillar():
    """摄像片 01:44 的五层釉砖、双层石脚、八面赭黄色浮雕和白色四面托腋。"""
    b=Batch()
    def octagon(profile,key):
        b.lathe((0,0,0),[(r/cos(pi/8),h) for r,h in profile],key,n=8,smooth=False,start=pi/8)
    octagon([(.467,-.015),(.467,.063),(.459,.071)],'black')
    octagon([(.452,.068),(.479,.075),(.485,.088),(.485,.124),(.476,.142),
             (.442,.144),(.441,.153),(.482,.154),(.497,.172),(.497,.202),
             (.484,.226),(.442,.235),(.401,.247)],'cream')
    octagon([(.407,.228),(.407,2.285)],'grout')
    octagon([(.414,2.246),(.43,2.255),(.43,2.28),(.455,2.291),(.464,2.318),
             (.464,2.365),(.535,2.541),(.545,2.548),(.554,2.566),(.554,2.604),
             (.531,2.618),(.36,2.618)],YELLOW)
    for i in range(8):
        a = i*pi/4
        def p(u,r,z):
            return (r*cos(a)-u*sin(a),r*sin(a)+u*cos(a),z)
        e=.41*sin(pi/8)/cos(pi/8)
        for j in range(5):
            hi=.642+j*.402
            b.cyl(p(-e,.41,hi),p(e,.41,hi),.0018,'阴缝',6)
        b.cyl(p(e,.409,.232),p(e,.409,2.252),.0028,IVORY,10)
        # 柱头每面由两片翻出的羽叶包住一条居中的短直茎。
        for sign in (-1,1):
            blade=[]
            for k in range(15):
                t=k/14
                z=2.322+.212*t
                r=.466+.069*t
                center=sign*(.013+.106*t**1.75)
                width=.004+.052*sin(pi*t)**.62
                blade.append([p(center+u*width,r+.006+.023*(1-abs(u))*sin(pi*t),z)
                              for u in (-1,-.48,0,.48,1)])
            b.grid(blade,YELLOW)
            b.tube([p(sign*(.013+.106*t**1.75),.48+.068*t+.018*sin(pi*t),2.322+.212*t)
                    for t in (0,.2,.4,.6,.8,1)],.006,YELLOW,7)
            scroll=[]
            for j in range(23):
                t=j/22
                v=2*pi*t
                r=.061-.046*t
                z=2.476+r*sin(v)
                scroll.append(p(sign*(.134+r*cos(v)),.482+(z-2.322)*.334,z))
            b.tube(scroll,.009,YELLOW,7)
            b.ball(p(sign*.133,.539,2.474),.019,YELLOW,n=9,rings=6)
        # 图 187 的花心及两枚短叶。花瓣的背脊从面上抬起，尖端回卷。
        for j in range(6):
            alpha=j*pi/3
            petal=[]
            for t in (0,.21,.48,.79,1):
                u=.067*t*cos(alpha)
                z=2.474+.058*t*sin(alpha)
                r=.473+.315*(z-2.322)
                w=.002+.019*sin(pi*t)**.7
                petal.append([p(u-k*w*sin(alpha),r+.012+(.014-.009*abs(k))*sin(pi*t),
                                z+k*w*cos(alpha)) for k in (-1,0,1)])
            b.grid(petal,YELLOW)
        b.ball(p(0,.549,2.474),.016,YELLOW,n=12,rings=7)
        b.tube([p(0,r,z) for r,z in ((.481,2.316),(.505,2.348),(.514,2.381),(.526,2.443))],
               [.007,.014,.008,.006],YELLOW,8)
        for s in (-1,1):
            b.tube([p(s*u,r,z) for u,r,z in ((0,.51,2.36),(.029,.52,2.381),(.064,.525,2.377),
                    (.079,.532,2.39),(.057,.54,2.403))],[.005,.013,.009,.007,.003],YELLOW,7)
    # 片中白色托腋从八角柱帽内过渡为近方形，四边与低平顶相切。
    rows=[]
    for j in range(18):
        t=pi*j/34
        h=2.609+(H-2.602)*sin(t)
        w=.356+.684*(1-cos(t))
        cut=.182+.24*(1-cos(t))
        rows.append([(x,y,h) for x,y in ((w,-w+cut),(w,w-cut),(w-cut,w),(-w+cut,w),
                    (-w,w-cut),(-w,-w+cut),(-w+cut,-w),(w-cut,-w))])
    for i in range(8):
        b.grid([[row[i],row[(i+1)%8]] for row in rows],"plaster")
    return b.finish("上厅｜红白花砖柱、八面陶质花饰与四面托腋")


def wall(b,a,c):
    """沿图纸边线拼浅色板石；各列缝内可见砂浆。"""
    dx,dy=c[0]-a[0],c[1]-a[1]
    d=hypot(dx,dy)
    ux,uy=dx/d,dy/d
    def box(t,v,h,w,dep,z,mat,bevel=0):
        tmp=Batch()
        tmp.box((t,v,h),(w,dep,z),mat,bevel)
        b.mesh([(a[0]+ux*i-uy*j,a[1]+uy*i+ux*j,k) for i,j,k in tmp.v],tmp.f,mat)
    box(d/2,-.081,H/2,d+.182,.153,H+.05,'grout')
    box(d/2,.018,.061,d+.04,.078,.124,"black",.004)
    n=ceil(d/1.26)
    for j in range(n):
        for k in range(5):
            box((j+.5)*d/n,.002,.119+(k+.5)*.574,d/n-.0018,.042,.5725,STONE,.0011)
    box(d/2,.006,3.191,d+.061,.116,.433,"plaster",.004)
    for h,dep,z in [(2.995,.089,.031),(3.342,.124,.043)]:
        box(d/2,.018,h,d+.067,dep,z,'粉饰',.006)
    b.cyl((a[0]-.071*uy,a[1]+.071*ux,2.946),(c[0]-.071*uy,c[1]+.071*ux,2.946),.008,'iron',8)


def floor(b,poly):
    b.face([(x,y,-.003) for x,y in poly],"grout")
    b.face([(x,y,H) for x,y in poly[::-1]],"plaster")
    # 墙角处切砖。把施工分缝和多边形顶点放在同一张横向切割表里。
    levels=sorted(set([0]+[.186*k for k in range(1,98)]+[y for _,y in poly]))
    for row,(lo,hi) in enumerate(zip(levels,levels[1:])):
        if hi-lo<.005:
            continue
        y0,y1=lo+.0009,hi-.0009
        edges=[]
        for (x,y),(u,v) in zip(poly,poly[1:]+poly[:1]):
            if not min(y,v)<(lo+hi)*.5<max(y,v):
                continue
            edges.append((x+(y0-y)*(u-x)/(v-y),x+(y1-y)*(u-x)/(v-y)))
        edges.sort(key=lambda e:sum(e))
        for left,right in zip(edges[::2],edges[1::2]):
            for col in range(-13,21):
                a=col*.752
                corners=[(left[0],y0),(right[0],y0),(right[1],y1),(left[1],y1)]
                for limit,sign in [(a+.001,1),(a+.751,-1)]:
                    cut=[]
                    for (x,y),(u,v) in zip(corners,corners[1:]+corners[:1]):
                        if sign*(x-limit)>=0:
                            cut.append((x,y))
                        if (x-limit)*(u-limit)<0:
                            cut.append((limit,y+(v-y)*(limit-x)/(u-x)))
                    corners=cut
                if len(corners)>=3:
                    band = col in (-1,0) and 4.05<lo<13.1
                    b.face([(x,y,0) for x,y in corners],"换乘｜间色条石" if band else "换乘｜下厅铺地")


def doors(b):
    door=material("上厅｜浅灰门扇","#afb1a5",.37,.18)
    from transfer import octagonal_vent
    for x,y,count,co,si in [(-8.371,10.35,2,1.,0.),(-5.712,14.867,1,.7694,-.6388),
                            (-6.084,1.343,1,.7482,.6635)]:
        leaf=Batch()
        leaf.box((.065,0,1.066),(.063,count*.889+.116,2.132),"iron",.004)
        for k in range(count):
            v=(k-(count-1)*.5)*.889
            leaf.box((.101,v,1.042),(.049,.886,2.077),door,.007)
            hand=v+(.355 if (not k and count>1) else -.355)
            leaf.box((.134,hand,1.016),(.045,.047,.191),'steel',.006)
            leaf.cyl((.158,hand,1.037),(.158,hand+(-.10 if hand<0 and count>1 else .10),1.037),.018,'iron',10)
        leaf.box((.13,0,1.948),(.011,.201,.073),'检修红',.003)
        if count==1 and y>10:
            leaf.box((.067,0,2.606),(.097,1.019,.93),'iron',.004)
            octagonal_vent(leaf,.126,0,2.606,1)
        # 单扇门和菱形风口位于折墙，双扇门在正墙，远柱恰好位于两者之间。
        verts=[(x+co*u-si*v,y+si*u+co*v,z) for u,v,z in leaf.v]
        start=len(b.v)
        b.v.extend(verts)
        slots=[b.slot(key) for key in leaf.slots]
        b.f.extend(tuple(k+start for k in face) for face in leaf.f)
        b.mat.extend(slots[num] for num in leaf.mat)
        b.sm.extend(leaf.sm)
    b.tube([(-8.28,6.21,2.947),(-8.28,11.66,2.947),(-7.928,12.09,2.947),
            (-7.928,12.09,2.34)],.012,'steel',8)
    for y in (6.236,7.931,9.415,10.89):
        b.box((-8.28,y,2.95),(.063,.039,.127),'steel',.004)
    b.box((-8.286,7.319,1.574),(.129,.646,.813),'检修红',.011)
    b.box((-8.209,7.319,1.574),(.049,.61,.781),'扶梯｜红色按钮',.004)
    b.box((-8.171,7.085,1.574),(.033,.012,.176),'steel',.002)


def counter():
    """视频 01:42 红白弧形柜台的柜身与台面。"""
    b=Batch()
    x,y=0.,0.
    red=material("上厅｜服务台红漆","#ba172d",.27,.14)
    white=material("上厅｜柜身搪瓷","#f0e9d9",.29,.093)
    for r,h,z,mat in [(1.104,.085,.042,'iron'),(1.117,.088,.127,red),
                      (1.102,.752,.546,white),(1.117,.072,.957,red),
                      (1.129,.075,1.026,white),(1.137,.031,1.077,red)]:
        b.cyl((x,y,z-h/2),(x,y,z+h/2),r,mat,n=48)
    for dx in (-.872,.872):
        b.box((x+dx,y,1.514),(.084,.27,.875),red,.016)
        b.box((x+dx,y-.052,1.41),(.12,.375,.65),white,.012)
    b.box((x,y,1.98),(2.041,.717,.155),red,.028)
    b.box((x,y-.364,1.98),(1.83,.029,.097),white,.008)
    b.box((x+.17,y+.106,1.313),(.565,.078,.357),'iron',.018)
    b.box((x+.17,y+.106,1.144),(.043,.048,.204),'iron',.006)
    for z in (.34,.697):
        b.torus((x,y,z),1.105,.012,red,n=54,k=7)
    return b.finish("上厅｜弧面咨询台")


def build(center,angle,half):
    """结束于文保图 5.4 的厅外转折，图外二次换乘梯仅保留转角平台。"""
    collection("换乘 • 四带上口与釉砖四柱厅")
    relief=glazes()
    def pos(x,y,z=0):
        return (center[0]+x*cos(angle)-y*sin(angle),center[1]+x*sin(angle)+y*cos(angle),center[2]+z)
    b=Batch()
    # 文保平面图 32 页。非正八边形平面向右前方扩展，两处开口间保留分流墙垛。
    outline=[(half,0),(half,.74),(8.10,3.77),(8.10,10.58),(13.70,11.98),(12.13,18.20),
             (8.37,17.28),(5.148,14.958),(3.403,16.788),(-4.117,16.788),(-8.371,11.664),
             (-8.371,3.912),(-half,.217),(-half,0)]
    floor(b,outline)
    for a,c in zip(outline,outline[1:]):
        wall(b,a,c)
    pier=[(6.925,12.705),(7.909,12.96),(11.031,14.62),(10.657,15.443),(7.286,13.774)]
    for a,c in zip(pier,pier[1:]+pier[:1]):
        wall(b,c,a)
    doors(b)
    desk=counter()
    desk.location=pos(-6.91,4.827)
    desk.rotation_euler.z=angle+.595*pi
    # 将斜井上口从弧顶逐渐压低到平顶，伸入筒壁，避免上口外露。
    soffit=[]
    for j in range(31):
        y=-6.14+6.14*j/30
        h=H+.096*y*y
        soffit.append([(half*(k/40-1),y,h) for k in range(81)])
    b.grid(soffit,'plaster',reverse=True)
    for sign in (-1,1):
        b.box((sign*(half+.037),-.04,1.695),(.09,.239,3.44),"plaster",.003)
    crown=[(half*cos(k*pi/60),0,2.185+4.193*sin(k*pi/60)) for k in range(61)]
    b.grid([crown,[(x,0,H) for x,_,z in crown]],'plaster',smooth=False)
    b.box((0,.037,-.078),(2*half,.185,.127),"grout")
    b.box((0,-.018,-.021),(2*half,.08,.04),"steel",.003)
    for y,xs in [(2.75,[-3.28,0,3.28]),(8.55,[-5.83,0,5.83]),(14.0,[-3.28,0,4.0]),(13.0,[10.348])]:
        for x in xs:
            b.box((x,y,H-.039),(1.301,.21,.088),'瓷白',.008)
            for side in (-1,1):
                b.cyl((x-.612,y+side*.062,H-.119),(x+.612,y+side*.062,H-.119),.021,'灯芯',n=14)
                for t in (-.616,.616):
                    b.box((x+t,y+side*.062,H-.096),(.051,.063,.069),'cream',.007)
            light("上厅｜双管顶灯",pos(x,y,H-.217),136,(1,.869,.699),.583).visible_glossy=False
    for x in (-5.53,.05,5.53):
        for y in (5.42,11.61):
            b.lathe((x,y,H),[(.085,0),(.082,-.023),(.053,-.03),(.041,-.061),(.018,-.071),(.001,-.073)],"cream",n=16)
    ob=b.finish("上厅｜八角厅壳、墙板、门洞、分流墙和柜台")
    ob.location=center
    ob.rotation_euler.z=angle
    proto=pillar()
    vine=tile(relief)
    for j,(x,y) in enumerate([(-2.25,5.369),(2.25,5.369),(-2.25,11.637),(2.25,11.637)]):
        ob=proto if j==0 else instance(proto,proto.name,pos(x,y))
        ob.location=pos(x,y)
        ob.rotation_euler.z=angle
        for side in range(8):
            for row in range(5):
                piece=vine if j==side==row==0 else instance(vine,vine.name,pos(x,y))
                piece.location=pos(x,y,.242+row*.402)
                piece.rotation_euler.z=angle+side*pi/4
