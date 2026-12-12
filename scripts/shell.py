"""共青团站柱廊、拱券、站台与三联拱。车站里程方向取 +Y 向胸像。"""
from kit import *
from math import sqrt, asin
from random import Random

COL=5.5
PITCH=4.5
WALL=11.92
R=(4.75**2+3.85**2)/(2*3.85)
U=R*asin(4.75/R)
COLUMNS=[-74.25+i*PITCH for i in range(34)]
BAYS=[-72+i*PITCH for i in range(33)]
rand=Random(1952)

def vault(u,y,d=0):
    t=u/R
    return ((R-d)*sin(t),y,9-R+(R-d)*cos(t))

def section_at(y,z,xh=4.75):
    return [(xh,y,z),(-xh,y,z)]

def vein(idx=None):
    if idx is None: idx=rand.choices(range(12),[8,10,7,7,5,5,2,8,7,5,1,8])[0]
    return '石材 %02d'%idx if idx else 'marble'

def floor_tile():
    i=rand.randrange(9)
    return '铺地 %02d'%i if i else 'granite'

def floor(holes):
    collection('01 站台 • 花岗岩分块')
    def strips(x0,x1,y0,y1):
        for a,b,c,d in holes:
            if a>=x1 or b<=x0 or c>=y1 or d<=y0: continue
            if x0<a: yield (x0,a,y0,y1)
            if x1>b: yield (b,x1,y0,y1)
            if y0<c: yield (max(x0,a),min(x1,b),y0,c)
            if y1>d: yield (max(x0,a),min(x1,b),d,y1)
            return
        yield (x0,x1,y0,y1)

    def paver(batch,x0,x1,y0,y1,key):
        if x1-x0<.006 or y1-y0<.006:return
        z=rand.uniform(-.00046,.00016)
        batch.box(((x0+x1)/2,(y0+y1)/2,z-.028),(x1-x0-.0039,y1-y0-.0038,.056),key,.00165)

    for seg in range(17):
        b=Batch()
        y0=-76.5+seg*9
        for row in range(12):
            y=y0+row*.75
            # 中轴通常是完整的一块；在换乘口收边，少量替换板在中线另有接缝。
            xcuts=[-5.32]+[(k+.5)*.76 for k in range(-7,7)]+[5.32]
            if (seg*12+row) in (11,32,33,58,71,82,92,117,135,146,181,193):
                xcuts.insert(8,0.)
            for x0,x1 in zip(xcuts,xcuts[1:]):
                for rect in strips(x0,x1,y,y+.75):
                    paver(b,*rect,floor_tile())
            for s in (-1,1):
                for j in range(8):
                    x=5.32+j*.28
                    for half in (0,1):
                        ya=y+.375*half
                        paver(b,min(s*x,s*(x+.28)),max(s*x,s*(x+.28)),ya,ya+.375,rand.choice(('月台红石',floor_tile())))
                for a,c,key in [(7.56,7.67,'浅色安全带'),(7.67,7.94,'月台红石'),(7.94,8.30,'granite')]:
                    paver(b,min(s*a,s*c),max(s*a,s*c),y,y+.75,key)
        b.finish('站台石板 %02d'%(seg+1))
    b=Batch()
    for a,c,d,e in [(-8.295,-2.28,-76.5,76.5),(2.28,8.295,-76.5,76.5)]:
        b.box(((a+c)/2,0,-.15),(c-a,e-d,.291),'grout')
    ends=[-76.5]+[v for hole in sorted(holes,key=lambda h:h[2]) for v in hole[2:]]+[76.5]
    for a,c in zip(ends[::2],ends[1::2]):
        b.box((0,(a+c)/2,-.15),(4.56,c-a,.291),'grout')
    for s in (-1,1):
        b.box((s*7.87,0,-.58),(.44,153,1.04),'混凝土')
        b.box((s*8.284,0,-.14),(.044,153,.18),'black',.006)
        for j in range(17):
            b.box((s*8.086,(j-8)*9,-.405),(.043,8.996,.093),'iron',.005)
    b.finish('站台承板与下沿 • 留换乘洞口')

def octagon(b,profile,mat):
    b.lathe((0,0,0),[(r/cos(pi/8),z) for r,z in profile],mat,8,False,pi/8)

def columns():
    collection('02 八角石柱 • 分缝及抱鼓')
    # 石板接缝在五层板块及八个面之间分别留出。
    for s in (-1,1):
        for k,y in enumerate(COLUMNS):
            b=Batch()
            octagon(b,[(.70,-.008),(.70,.07),(.696,.092),(.687,.119),(.671,.141),(.65,.157),(.626,.161),(.56,.161)],'black')
            octagon(b,[(.603,.161),(.603,.194),(.60,.205),(.578,.226),(.556,.227)],'cream')
            octagon(b,[(.557,.203),(.557,2.535)],'阴缝')
            palette=rand.choice([[0,1,2,3,5,6],[1,7,8,9,11,4],[0,1,2,9,11,3],[0,1,5,3,10,11],[1,3,4,7,8,9]])
            for j in range(5):
                z=.218+j*.454
                for i in range(8):
                    t=i*pi/4
                    key=vein(rand.choice(palette))
                    u,v=cos(t),sin(t)
                    verts=[]
                    # 四周细倒角，竖缝保持独立。
                    for r,a,z1,z2 in [(.556,.231,z+.0007,z+.4533),(.568,.234,z+.0007,z+.4533),(.5693,.2327,z+.002,z+.452)]:
                        verts.extend([(r*u-w*v,r*v+w*u,h) for w,h in [(-a,z1),(a,z1),(a,z2),(-a,z2)]])
                    faces=[(8,9,10,11)]
                    for j0 in [0,4]:
                        faces.extend([(j0+p,j0+(p+1)%4,j0+(p+1)%4+4,j0+p+4) for p in range(4)])
                    b.mesh(verts,faces,key)
            o=b.finish('八角柱 • %s%02d'%('和平大道方向' if s<0 else '库尔斯克方向',k+1))
            o.location=(s*COL,y,0)
    cap=capital()
    array(cap,[(s*COL,y,0) for s in (-1,1) for y in COLUMNS])

def relief_band(b,points,width,mapper,mat='cream',depth=.05):
    rows=[]
    for i,(x,y) in enumerate(points):
        p1=points[max(0,i-1)]; p2=points[min(i+1,len(points)-1)]
        dx=p2[0]-p1[0];dy=p2[1]-p1[1];length=math.hypot(dx,dy) or 1
        w=(width[i] if isinstance(width,list) else width)/2
        h=depth(i/(len(points)-1)) if callable(depth) else depth
        rows.append([mapper(x-dy*w*side/length,y+dx*w*side/length,d) for side,d in [(-1,0),(-1,h*.92),(-.91,h),(.91,h),(1,h*.92),(1,0)]])
    b.grid(rows,mat,False,False,False)
    b.face(rows[0][::-1],mat); b.face(rows[-1],mat)

def cubic(points,n=12):
    p=[Vector(v) for v in points]; path=[]
    for i in range(0,len(p)-3,3):
        for j in range(n):
            t=j/n; u=1-t
            path.append(tuple(u**3*p[i]+3*u*u*t*p[i+1]+3*u*t*t*p[i+2]+t**3*p[i+3]))
    path.append(tuple(p[-1]))
    return path

def capital():
    b=Batch()
    bead=[(.554+.054*cos(a),2.523+.054*sin(a)) for a in np.linspace(-pi/2,pi/2,19)]
    octagon(b,bead,'cream')
    for i in range(8):
        a=pi/8+i*pi/4
        b.tube([((r+.0003)*cos(a)/cos(pi/8),(r+.0003)*sin(a)/cos(pi/8),z) for r,z in bead],.0011,'阴缝',6)
    octagon(b,[(.566,2.574),(.566,2.866),(.590,2.929),(.646,2.959)],'cream')
    # 方形压板上宽下窄，与圆拱承座连续衔接。
    def abacus(r,z):return [(r,r,z),(-r,r,z),(-r,-r,z),(r,-r,z)]
    rim=[(.609,2.912),(.629,2.916),(.635,2.925),(.705,3.0),(.712,3.007),(.713,3.099),(.707,3.104)]
    b.grid([abacus(r-.003,z) for r,z in rim],'阴缝',True,smooth=False)
    b.grid([abacus(.623,2.909),abacus(.628,2.917)],'阴缝',True,smooth=False)
    b.face(abacus(.612,2.912)[::-1],'cream'); b.face(abacus(.707,3.104),'cream')
    for j in range(4):
        t=j*pi/2
        def F(x,h,d):
            return ((.564+d)*cos(t)-x*sin(t),(.564+d)*sin(t)+x*cos(t),h)
        # 每一面压板由两端短石和中间整石组成，接缝贯穿斜口。
        for part in range(3):
            stack=[]
            for r,z in rim:
                a,c=[(-r,-.4715),(-.4685,.4685),(.4715,r)][part]
                stack.append([F(u,z,r-.564) for u in (a,c)])
            b.grid(stack,'cream',smooth=False)
        for sd in [-1,1]:
            # H033 的四个圆眼与下脚依正面标记反投影。涡卷内圈窄于外圈，留下阴刻线。
            path=cubic([(.168,2.561),(.170,2.69),(.086,2.79),(.038,2.743),
                        (-.010,2.697),(.047,2.637),(.085,2.674),
                        (.116,2.708),(.059,2.742),(.049,2.707)],20)
            widths=np.interp(np.linspace(0,1,len(path)),[0,.25,.46,.7,1],[.101,.064,.042,.027,.016]).tolist()
            relief_band(b,[(sd*x,y) for x,y in path],widths,F,depth=lambda t:.043+.013*t**1.9)
            b.cyl(F(sd*.063,2.699,.004),F(sd*.063,2.699,.061),.0245,'cream',36,.023)
            path=cubic([(.077,2.758),(.018,2.789),(.009,2.858),(.048,2.878),
                        (.093,2.9),(.121,2.829),(.069,2.831)],20)
            relief_band(b,[(sd*x,y) for x,y in path],[.043-.025*i/(len(path)-1) for i in range(len(path))],F,depth=.043)
            b.cyl(F(sd*.073,2.85,.005),F(sd*.073,2.85,.055),.022,'cream',36,.021)
        t+=pi/4
        def G(w,h,d):
            return (d*cos(t)-w*sin(t),d*sin(t)+w*cos(t),h)
        for sign in [-1,1]:
            for a,c,ra,rc in [(0,.017,.103,.107),(.017,.037,.107,.107),(.037,.048,.107,.101),(.048,.173,.101,.096),(.173,.226,.096,.108)]:
                b.cyl(G(sign*a,2.824,.661),G(sign*c,2.824,.661),ra,'cream',36,rc)
            def vol(x,h,d): return G(sign*(.225+d),h,x)
            path=cubic([(.567,2.572),(.575,2.706),(.534,2.919),(.662,2.926),(.817,2.931),(.779,2.686),(.654,2.741),(.56,2.783),(.648,2.909),(.689,2.839),(.714,2.796),(.645,2.785),(.657,2.824)],22)
            relief_band(b,path,[.038-.017*i/(len(path)-1) for i in range(len(path))],vol,depth=lambda t:.012+.012*t)
            b.cyl(G(sign*.226,2.824,.661),G(sign*.259,2.824,.661),.027,'cream',22)
    return b.finish('柱头 • 双涡卷与角卷')

AZ=3.085
AW=1.627
AH=.94
AR=(AW**2+AH**2)/(2*AH)
ANGLE=asin(AW/AR)
def arch(t,offset=0):
    return ((AR+offset)*sin(t),AZ+AH-AR+(AR+offset)*cos(t))

def stone_courses(b,s,side,y):
    # 大理石沿拱弧裁下口。每块的上、下唇和侧边都折入灰缝，避免透过接缝看到背后的站台。
    radius=AR+.115
    zc=AZ+AH-AR
    def edge(q):
        return max(AZ,zc+sqrt(max(0,radius*radius-q*q)))
    def point(q,z,depth):
        return (s*(COL+side*depth),y+q,z)
    rev=s*side<0
    span=np.linspace(-2.25,2.25,135)
    b.grid([[point(q,edge(q),.5485) for q in span],[point(q,4.704,.5485) for q in span]],
           '阴缝',smooth=False,reverse=rev)
    heights=(AZ,3.506,3.922,4.341,4.704)
    for i,(z0,z1) in enumerate(zip(heights,heights[1:])):
        start=-2.25-(.45 if i%2==0 else 0)
        low=z0+.00135
        high=z1-.00135
        split=sqrt(max(0,radius**2-(high-zc)**2))
        for j in range(6):
            left=max(-2.25,start+j*.90)+.00135
            right=min(2.25,start+(j+1)*.90)-.00135
            ranges=[(left,right)] if not split else [(left,min(-split,right)),(max(split,left),right)]
            for a,c in ranges:
                if c-a<.004:continue
                qs=np.linspace(a,c,max(3,round((c-a)/.037)))
                def slab(inset,depth):
                    floor=[]
                    top=[]
                    for q in qs:
                        u=max(a+inset,min(c-inset,q))
                        floor.append(point(u,min(high-inset,max(edge(u),low+inset)),depth))
                        top.append(point(u,high-inset,depth))
                    return floor,top
                front,cap=slab(.0013,.553)
                lower,upper=slab(0,.5492)
                mat=vein(rand.choice([0,1,2,3,11,7]))
                b.grid([front,cap],mat,smooth=False,reverse=rev)
                b.grid([lower,front],mat,smooth=False,reverse=rev)
                b.grid([cap,upper],mat,smooth=False,reverse=rev)
                b.grid([[lower[0],front[0]],[upper[0],cap[0]]],mat,smooth=False,reverse=rev)
                b.grid([[front[-1],lower[-1]],[cap[-1],upper[-1]]],mat,smooth=False,reverse=rev)

def arcade():
    collection('03 连拱 • 石券与檐口')
    # 一侧石拱贯通到站台的交叉拱面。
    for s in (-1,1):
        b=Batch()
        for y in BAYS:
            ts=[-ANGLE+2*ANGLE*i/40 for i in range(41)]
            def par(x,t,r=0):
                w,z=arch(t,r)
                return (s*(COL+x),y+w,z)
            b.grid([[par(x,t) for t in ts] for x in (-.548,.57)],'plaster',reverse=s>0)
            for side in (-1,1):
                h=s*side
                prof=[(.526,.003),(.576,-.009),(.598,.005),(.607,.025),(.617,.055),(.610,.083),(.592,.102),(.576,.107),(.577,.128),(.568,.136),(.521,.137)]
                for k in range(9):
                    angles=[-ANGLE+(k+i/6)*(2*ANGLE/9) for i in range(7)]
                    rows=[[par(side*xx,t,rr) for xx,rr in prof] for t in angles]
                    b.grid(rows,vein(rand.choice([0,1,2,3,11])),reverse=h<0)
                # 实拍中拱眉脚下有一条暗缝，外沿顺着九块石券连续转折。
                b.tube([par(side*.578,t,-.008) for t in ts],.0075,'阴缝',7)
                b.tube([par(side*.583,t,.119) for t in ts],.008,'cream',7)
                b.tube([par(side*.566,t,.135) for t in ts],.005,'阴缝',6)
                stone_courses(b,s,side,y)
            b.box((s*COL,y,4.687),(1.095,4.5,.958),'marble')
        for end in (-1,1):
            b.box((s*COL,end*75.375,3.975),(1.107,2.25,1.775),'marble')
            b.box((s*COL,end*76.005,1.546),(1.12,.99,3.1),'marble',.006)
            b.box((s*COL,end*75.18,1.546),(1.104,.778,3.1),'marble',.004)
        b.finish('连续浅拱与石砌拱肩')
        b=Batch()
        # 外挑石檐下方的凹线产生连贯的暗带。
        for k in range(102):
            y=-75.75+k*1.5
            for x,z,w,h,key in [(4.935,4.716,.09,.046,'marble'),(4.912,4.767,.11,.052,'cream'),(4.88,4.81,.133,.032,'阴缝'),(4.878,4.852,.151,.052,'marble'),(4.862,4.966,.213,.187,vein(1)),(4.829,5.073,.234,.037,'cream'),(4.833,5.116,.254,.05,vein(2))]:
                b.box((s*x,y,z),(w,1.498,h),key,.005)
            b.cyl((s*4.815,y-.748,4.919),(s*4.815,y+.748,4.919),.088,'marble',18)
            b.box((s*4.798,y,5.157),(.063,1.487,.024),'沿口光',.005)
        b.box((s*4.858,0,5.103),(.171,153,.134),'阴缝')
        b.finish('复合檐口 • 暗槽照明')
    b=Batch()
    b.grid([[vault(U*(-1+2*i/180),y) for i in range(181)] for y in (-76.5,76.5)],'yellow',reverse=True)
    b.finish('中央柱面拱顶 • 冠高 9.00 m')

def side_z(x):
    # 站台顶为压低的圆弧，在内侧和纵向拱券相贯。
    w=(WALL-6.03)/2
    rise=1.85
    r=(w*w+rise**2)/(2*rise)
    return 4.90-r+sqrt(max(.001,r*r-(x-(6.03+w))**2))

def corbel():
    # 轨旁半柱托座，由收颈、双层压板、角卷和石球组成。局部 +X 朝向轨道。
    b=Batch()
    def section(r,w,z):
        return [(-.03,-w,z),(r*.42,-w,z),(r,-.53*w,z),(r,.53*w,z),(r*.42,w,z),(-.03,w,z)]
    profile=[(.091,.134,2.317),(.117,.145,2.328),(.164,.183,2.392),
             (.177,.193,2.414),(.195,.207,2.417),(.202,.216,2.441),
             (.166,.203,2.462),(.231,.263,2.577),(.339,.383,2.641),
             (.386,.44,2.647),(.391,.452,2.662),(.386,.442,2.687),
             (.374,.431,2.701),(.393,.446,2.714),(.393,.452,2.762),
             (.349,.406,2.77),(.321,.373,2.787),(.323,.368,2.972),
             (.386,.465,2.982),(.398,.482,3.043),(.388,.472,3.092)]
    b.grid([section(*row) for row in profile],'cream',True,smooth=False)
    b.face(section(*profile[-1]),'cream')
    b.face(section(*profile[0])[::-1],'cream')
    b.ball((.048,0,2.424),(.112,.194,.118),'cream',32,16)
    for s in [-1,1]:
        def F(u,z,d): return (.320+d,s*u,z)
        path=cubic([(.154,2.768),(.164,2.844),(.046,2.924),(.026,2.857),
                    (.014,2.82),(.091,2.801),(.091,2.851),(.091,2.875),(.046,2.862),(.066,2.85)],10)
        relief_band(b,path,[.041-.027*i/(len(path)-1) for i in range(len(path))],F,depth=.033)
        path=cubic([(.091,2.888),(-.014,2.938),(.039,2.989),(.077,2.97),
                    (.117,2.948),(.058,2.922),(.065,2.952)],9)
        relief_band(b,path,[.03-.015*i/(len(path)-1) for i in range(len(path))],F,depth=.032)
        for a,c,r1,r2 in [(.005,.105,.099,.086),(.105,.129,.09,.092),(.129,.232,.084,.084),(.232,.297,.085,.104),(.297,.333,.104,.103)]:
            b.cyl((a,s*.321,2.901),(c,s*.321,2.901),r1,'cream',32,r2)
        path=cubic([(.221,2.794),(.21,2.865),(.199,2.995),(.321,2.994),
                    (.455,2.991),(.43,2.796),(.324,2.829),(.238,2.859),(.309,2.985),(.346,2.923),
                    (.368,2.888),(.304,2.883),(.325,2.902)],9)
        def G(u,z,d):return (.332+d,s*u,z)
        relief_band(b,path,[.038-.023*i/(len(path)-1) for i in range(len(path))],G,depth=.017)
        b.cyl((.332,s*.32,2.902),(.359,s*.32,2.902),.022,'cream',20)
    return b.finish('横肋 • 轨墙半柱托座')

def side_vaults():
    collection('04 侧厅 • 筒拱、横肋与壁托')
    seat=corbel()
    first=True
    for s in (-1,1):
        b=Batch()
        for y in BAYS+[-76.5,76.5,-81,81,-85.5,85.5]:
            def line(v):
                az=max(3.06,AZ+AH-AR+sqrt(max(.0001,AR*AR-v*v))) if abs(v)<AW else 3.06
                return [(s*x,y+v,max(side_z(x),az) if x<8.8 and abs(y)<75 else side_z(x)) for x in [6.025+(WALL-6.025)*i/48 for i in range(49)]]
            b.grid([line(-2.25+4.5*i/32) for i in range(33)],'plaster',reverse=s>0)
        b.finish('站台白色交叉筒拱')
        b=Batch()
        xlist=[6.015+(WALL-6.015)*i/60 for i in range(61)]
        for y in COLUMNS+[-78.75,78.75,-83.25,83.25,-87.75,87.75]:
            profile=[(-.225,.015),(-.219,-.017),(-.206,-.04),(-.172,-.04),(-.165,-.07),(-.146,-.083),(.146,-.083),(.165,-.07),(.172,-.04),(.206,-.04),(.219,-.017),(.225,.015)]
            b.grid([[(s*x,y+dy,side_z(x)+dz) for dy,dz in profile] for x in xlist],'粉饰',smooth=False,reverse=s<0)
            for q in (-1,1):
                b.tube([(s*x,y+q*.191,side_z(x)-.04) for x in xlist],.009,'阴缝',6)
                b.tube([(s*x,y+q*.211,side_z(x)-.033) for x in xlist],.011,'cream',7)
            pos=(s*WALL,y,0)
            ob=seat if first else instance(seat,seat.name,pos)
            ob.location=pos
            ob.rotation_euler.z=0 if s<0 else pi
            first=False
        b.finish('站台横肋 • 双压线')

def build(holes):
    floor(holes)
    columns()
    arcade()
    side_vaults()
