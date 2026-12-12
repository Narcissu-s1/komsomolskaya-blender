"""卷叶、对称白花、拱肩金地镶嵌及交叉肋。依据实物曲线放样。"""
from kit import *
from shell import U,R,vault
from masterpieces import Relief,bezier,join,acanthus,leaf,shell,scroll,spiral,tangent_frame,path_length,sample_path
from surfaces import image_node,wire,node,scale_add,multiply
from luminaires import MAIN

CACHE={}
IVORY='粉饰'
SY=.00763
SZ=.00821

def fit(x,y):
    return np.array([(x-450)*SY,(535-y)*SZ+.035])

def path(*controls,steps=18):
    return bezier(*[fit(*p) for p in controls],steps)

def put(relief,b,sym=True):
    src=relief.batch
    v=np.asarray(src.v)
    if not len(v):return
    x,h,d=v.T
    a=(U-h)/R
    coords=np.column_stack(((R-d)*np.sin(a),-x,9-R+(R-d)*np.cos(a)))
    # 以正向拱肩为母板，与对面采用旋转实例。
    mm=[b.slot(item) for item in src.slots]
    for sign in ([1,-1] if sym else [1]):
        first=len(b.v)
        b.v.extend((coords*(1,sign,1)).tolist())
        b.f.extend(tuple(first+j for j in (q if sign==1 else q[::-1])) for q in src.f)
        b.mat.extend([mm[k] for k in src.mat]);b.sm.extend(src.sm)

def egg_band(relief,p,width,base):
    length=path_length(p)
    count=int(length/.138)
    for i in range(count):
        d=(i+.5)/count
        a,b=sample_path(p,[length*(d-.003),length*(d+.003)])
        f=(b-a)/np.linalg.norm(b-a); n=f[::-1]*(-1,1)
        w=np.interp(d,np.linspace(0,1,len(p)),width)
        q=(a+b)/2
        relief.rod(bezier(q-n*w*.365-f*.06,q-n*w*.07+f*.03,q+n*w*.06-f*.025,q+n*w*.365+f*.06,7),.012,base+.004,steps=5)

def make_wing():
    b=Batch(); rel=Relief()
    def Q(x,y): return np.array(((x-450)*.0081,(253-y)*.0084+.058))
    p1=bezier(Q(489,108),Q(453,225),Q(678,261),Q(619,151),32)
    p2=bezier(p1[-1],Q(596,104),Q(537,151),Q(569,170),22)
    p3=bezier(p2[-1],Q(588,181),Q(605,154),Q(577,156),13)
    line=join(p1,p2,p3)
    w=np.interp(np.linspace(0,1,len(line)),[0,.35,.62,1],[.192,.292,.18,.075])
    scroll(rel,line,w,.119,.75)
    egg_band(rel,line[:46],w[:46],.119)
    # 约 7.2 m 宽的主叶和随弯曲叶脉翻出的侧裂。
    acanthus(rel,bezier(Q(541,205),Q(684,277),Q(718,75),Q(882,222),46),1.07,.064)
    acanthus(rel,bezier(Q(560,211),Q(658,222),Q(612,149),Q(640,89),29),.91,.082)
    acanthus(rel,bezier(Q(583,222),Q(693,228),Q(716,113),Q(795,159),32),.82,.085)
    acanthus(rel,bezier(Q(687,174),Q(774,111),Q(803,211),Q(892,225),35),.76,.063)
    leaf(rel,bezier(Q(475,128),Q(512,128),Q(514,91),Q(480,115),16),.063,.098,.062,2)
    put(rel,b)
    center=Relief()
    shell(center,Q(450,92),pi/2,.416,1.47,.051,.081,11)
    shell(center,Q(450,105),-pi/2,.336,1.06,.054,.087,7)
    for end,w1,w2 in [(89,110,88),(83,104,100),(97,96,96)]:
        q=Q(450,end)
        center.sweep(np.array([q+np.array((x,0)) for x in [-w1*.0041,w2*.0041]]),
                     [(-.04,-.003),(-.04,.114),(-.025,.134),(.022,.134),(.045,.126),(.047,-.003)])
    put(center,b,False)
    return b.finish('檐上卷叶 • 双螺旋贝壳')

def repeat_pair(key,constructor,y):
    for s in (1,-1):
        if key not in CACHE:
            o=CACHE[key]=constructor()
        else: o=instance(CACHE[key],CACHE[key].name,(0,y,0))
        o.location=(0,y,0);o.rotation_euler.z=0 if s>0 else pi

def wings(y):
    repeat_pair('wing',make_wing,y)

def flank_outline():
    # 以实拍 900×600 影像局部的白色内缘为标尺。内折角保留尖锐转折。
    crown=path((457,97),(458,183),(504,230),(579,235),steps=36)
    ledge=fit(568,314)
    outer=fit(623,282)
    bottom=path((623,282),(643,468),(706,451),(795,510),steps=40)
    foot=path((795,510),(805,517),(842,509),(850,535),steps=12)
    return join(crown,np.linspace(crown[-1],ledge,10),np.linspace(ledge,outer,8),bottom,foot)

def shoulder_frame():
    b=Batch();rel=Relief()
    line=flank_outline()
    profile=[(-.019,.006),(-.014,.057),(.005,.077),(.023,.08),(.032,.065),(.109,.064),(.117,.076),(.126,.096),(.148,.104),(.167,.10),(.174,.071),(.184,.062),(.257,.062),(.282,.089),(.303,.098),(.325,.086),(.333,.016)]
    # 直接描出折角外轮廓，保证宽线脚经过锐角时不自相交。
    tip=path((494,91),(493,171),(553,202),(617,199),steps=36)
    ledge=fit(610,261)
    outer=fit(648,237)
    bottom=path((648,237),(675,368),(736,435),(817,472),steps=40)
    foot=path((817,472),(852,478),(891,493),(884,535),steps=12)
    guide=join(tip,np.linspace(tip[-1],ledge,10),np.linspace(ledge,outer,8),bottom,foot)
    section=np.asarray(profile)
    xy=line[:,None,:]+(guide-line)[:,None,:]*(section[:,0]/.333)[None,:,None]
    z=np.broadcast_to(section[:,1],xy.shape[:2])
    rel.surface(np.dstack((xy,z)))
    # H029 与 H031 可见卷眼背后是白灰托底，线脚间的阴影由高差产生。
    rel.pad(fit(505,88),(.139,.139),.079)
    rel.pad(fit(785,384),(.221,.228),.086)
    p=path((475,139),(442,38),(574,35),(528,104),steps=34)
    q=bezier(p[-1],fit(507,129),fit(472,72),fit(509,88),22)
    loop=join(p,q)
    scroll(rel,loop,np.linspace(.344,.103,len(loop)),.104,.69)
    p1=path((630,265),(693,365),(692,476),(808,439),steps=30)
    p2=bezier(p1[-1],fit(932,396),fit(748,283),fit(759,384),35)
    p3=bezier(p2[-1],fit(766,433),fit(828,395),fit(799,373),24)
    p=join(p1,p2,p3)
    w=np.interp(np.linspace(0,1,len(p)),[0,.34,.5,.8,1],[.148,.419,.378,.193,.062])
    scroll(rel,p,w,.113,.98)
    acanthus(rel,path((749,381),(761,315),(684,239),(678,182),steps=42),.882,.032)
    acanthus(rel,path((756,371),(718,314),(716,224),(641,203),steps=34),.572,.046)
    # 折角旁两枚倒卷小叶，一枚横折，一枚往拱冠收尖。
    bud=path((690,204),(686,167),(643,151),(649,124),steps=30)
    acanthus(rel,bud,.49,.041)
    curl=path((686,212),(669,181),(628,208),(618,180),steps=28)
    leaf(rel,curl,.065,.046,.05,3)
    curl2=path((687,212),(675,178),(651,190),(660,171),steps=29)
    leaf(rel,curl2,.053,.057,.049,3)
    rel.rod(curl,.009,.092)
    acanthus(rel,path((785,461),(729,448),(694,434),(673,376),steps=34),.79,.115)
    acanthus(rel,path((762,469),(857,445),(907,441),(952,480),steps=36),.84,.038)
    acanthus(rel,path((765,459),(838,474),(858,427),(872,342),steps=35),.98,.073)
    p=path((734,450),(800,516),(877,451),(857,523),steps=29)
    leaf(rel,p,.084,.063,.066,3)
    rel.rod(path((765,468),(882,474),(812,525),(879,518),steps=30),.031,.067)
    put(rel,b)
    center=Relief()
    shell(center,fit(450,107),pi/2,.815,1.03,.052,.098,11)
    shell(center,fit(450,105),pi/2,.448,.66,.132,.076,7)
    put(center,b,False)
    return b.finish('金地拱肩 • 内折线脚、棕叶及涡卷')

def artwork_material(key):
    m=material('拱肩金地 • '+key,'#a87a26',.34,.32)
    bs=m.node_tree.nodes['Principled BSDF']
    tex=image_node(m,ROOT/'assets'/'smalt'/(key+'.jpg'),None,(-1140,450),False)
    col=multiply(m,tex,(1.11,.986,.742) if key=='north' else (1.16,1.017,.847),(-665,500))
    wire(m,col,bs.inputs['Base Color'])
    # 金地与暗底具有不同的高光宽度。微法线以瓷片方向而非相机方向取样。
    ramp=node(m,'ValToRGB',(-657,205))
    ramp.color_ramp.elements[0].position=.04
    ramp.color_ramp.elements[1].position=.62
    ramp.color_ramp.elements[0].color=(.05,.05,.05,1)
    ramp.color_ramp.elements[1].color=(.76,.76,.76,1)
    wire(m,tex,ramp.inputs[0]);wire(m,ramp.outputs[0],bs.inputs['Metallic'])
    wire(m,scale_add(m,ramp.outputs[0],-.205,.485,(-385,90)),bs.inputs['Roughness'])
    pattern=image_node(m,ROOT/'assets'/'mosaics'/'smalt_normal.png',None,(-1090,-274),False,True)
    normals=node(m,'NormalMap',(-522,-243))
    normals.inputs['Strength'].default_value=.96
    wire(m,pattern,normals.inputs['Color'])
    wire(m,normals.outputs[0],bs.inputs['Normal'])
    return m

def alternative_uv(pixels,key):
    # 第二种纹样按实景 09:21 的折角、边缘与扇冠校正。
    anchors=np.array([[450,109,724,267],[321,235,638,376],[331,313,658,445],
            [273,282,613,428],[576,235,848,338],[569,314,858,414],
            [623,282,900,378],[199,434,597,551],[699,434,963,492],
            [50,535,503,674],[450,535,786,632],[850,535,1100,585],
            [450,310,761,454],[450,226,741,392],[450,450,772,566],
            [122,495,556,608],[778,495,1021,534]],float)
    if key=='modern':
        anchors=np.array([[450,103,656,211],[321,235,706,281],[331,313,747,292],
                [273,282,731,306],[578,235,740,168],[569,314,785,191],
                [623,282,785,166],[161,461,793,375],[733,461,924,186],
                [49,535,812,415],[450,535,907,295],[850,535,995,175],
                [450,310,782,251],[450,227,719,239],[450,450,869,286],
                [208,429,796,345],[692,429,894,192]],float)
    if key=='round':
        anchors=np.array([[450,103,655,265],[321,235,669,340],[331,313,699,370],
                [273,282,668,385],[578,235,776,297],[569,314,803,349],
                [623,282,824,317],[161,461,687,505],[733,461,929,404],
                [49,535,662,569],[450,535,830,510],[850,535,995,451],
                [450,310,747,385],[450,227,711,332],[450,450,797,465],
                [208,429,689,493],[692,429,900,402]],float)
    x,y=anchors[:,:2].T/500
    A=np.c_[np.ones(len(x)),x,y,x*y,x*x,y*y]
    coeff=np.linalg.lstsq(A,anchors[:,2:],rcond=None)[0]
    a,b=pixels.T/500
    fit=np.c_[np.ones(len(a)),a,b,a*b,a*a,b*b] @ coeff
    errors=anchors[:,2:]-A@coeff
    ds=np.sum((anchors[None,:,:2]-pixels[:,None,:])**2,axis=2)
    w=1/(ds+240)**1.4
    return fit+(w@errors)/w.sum(axis=1)[:,None]

def shoulder_art(key):
    # 对边线作逐行扫描，内折位置分成三段生成曲面，避免非凸轮廓被错误填平。
    outline=flank_outline()
    pts=np.concatenate((outline,outline[::-1]*(-1,1)))
    p,q=pts,np.roll(pts,-1,axis=0)
    heights=np.unique(np.r_[np.linspace(.036,outline[0,1]-.0001,178),outline[:,1]])
    verts=[];faces=[]
    def sides(h):
        z=(p[:,1]>h)!=(q[:,1]>h)
        a,b=p[z],q[z]
        return sorted(a[:,0]+(h-a[:,1])*(b[:,0]-a[:,0])/(b[:,1]-a[:,1]))
    for lo,hi in zip(heights,heights[1:]):
        if hi-lo<.00001:continue
        a,c=sides(lo+1e-7),sides(hi-1e-7)
        if len(a)!=len(c):continue
        for j in range(0,len(a),2):
            l,r=a[j:j+2];u,v=c[j:j+2]
            k=len(verts);n=27
            verts.extend((x,lo) for x in np.linspace(l-.003,r+.003,n))
            verts.extend((x,hi) for x in np.linspace(u-.003,v+.003,n))
            faces.extend((k+i,k+i+1,k+n+i+1,k+n+i) for i in range(n-1))
    coords=np.array(verts)
    px=np.c_[450+coords[:,0]/SY,535-(coords[:,1]-.035)/SZ]
    if key!='south':
        px=alternative_uv(px,key)
        dims={'north':(1280,720),'modern':(1000,666.667),'round':(1000,605.469)}[key]
    else:dims=(900,600)
    uv=px/dims;uv[:,1]=1-uv[:,1]
    vertices=[vault(U-h,-x,.018) for x,h in coords]
    b=Batch()
    b.mesh(vertices,faces,artwork_material(key),True)
    b.uv={j:uv[list(q)] for j,q in enumerate(faces)}
    return b.finish('弧面金镶嵌 • '+key)

def ribs():
    b=Batch()
    for s in (-1,1):
        for q in (-1,1):
            prof=[(-.163,-.004),(-.155,.029),(-.141,.048),(-.124,.05),(-.114,.032),(-.103,.034),(-.096,.056),(-.082,.071),(-.078,.080),(-.061,.083),(.058,.083),(.072,.073),(.081,.053),(.092,.048),(.109,.061),(.129,.056),(.144,.025),(.145,-.007)]
            rows=[]
            # 弧段按实拍反投影校正，灯心和两侧檐口的交点保持不动。
            for t in np.linspace(.02,1,90):
                station=4.5*(.45*t+.55*sin(U*t/R)/sin(U/R))
                rows.append([vault(s*U*t,q*(station+1.39*w),d) for w,d in prof])
            b.grid(rows,'粉饰',smooth=False,reverse=s*q<0)
    # 吊灯的石膏托盘。曲边各瓣逐级抬起。
    profile=[(.27,.12),(.39,.104),(.41,.135),(.49,.138),(.53,.085),(.57,.089),(.579,.058),(.606,.047),(.618,.009),(.625,-.008)]
    rows=[]
    for r,h in profile:
        rows.append([vault(r*cos(t)*(1+.049*cos(8*t)),r*sin(t)*(1+.049*cos(8*t)),h) for t in np.linspace(0,2*pi,128,endpoint=False)])
    b.grid(rows,'粉饰',True,smooth=False)
    return b.finish('交会拱肋 • 多级截面')

def build():
    collection('08 拱顶 • 白色交叉肋、卷叶和金地嵌饰')
    array(ribs(),[(0,y,0) for y in MAIN])
    for y in MAIN:
        repeat_pair('frame',shoulder_frame,y)
        # 公开版仅采用两张有 CC0 授权的拱肩照片及各自的投影。
        key='modern' if y<0 else 'round'
        repeat_pair(key,lambda:shoulder_art(key),y)
    for i in range(-4,5):
        wings(i*18)
