"""根据吊灯正仰照、侧照建立灯环、古铜卷枝、车制件和玻璃筒。"""
from kit import *
from shell import cubic,side_z
from math import radians
from random import Random

MAIN=[-81+i*18 for i in range(9)]
# 环灯下缘与拱冠的高差由三个正视机位拟合，前厅沿用独立的短杆。
HALL_EXTENSION=.785
PLATFORM_EXTENSION=.26
LAMP_COLOR=(1.,.798,.604)
SIDE_COLOR=(1.,.815,.626)
PROTOS={}

def radial(a,r,z,q=0):
    return (cos(a)*r-sin(a)*q,sin(a)*r+cos(a)*q,z)

def rose(b,r,z,num,depth,mat):
    # 放射状叶脉与折返的瓣尖。
    for j in range(num):
        rows=[]
        for i in range(13):
            t=i/12
            width=(sin(pi*t)**.64*.79+.115)*pi/num
            cr=r*(.18+.81*t)
            rows.append([radial((j+.5)*tau/num+v*width,cr,z-depth*(sin(pi*t)*(.57+.43*cos(v*pi))+.25*t)) for v in [-1,-.69,-.38,0,.38,.69,1]])
        b.grid(rows,mat,smooth=True)
    b.torus((0,0,z-.33*depth),r*.3,.09*r,mat,48,10)
    b.ball((0,0,z-.6*depth),(r*.196,r*.196,depth*.57),mat,22,10)

def glass_unit(b,p,sc=1,detail=True):
    x,y,z=p
    def lat(parts,key,n=24):
        b.lathe(p,[(r*sc,h*sc) for r,h in parts],key,n)
    for h,r in [(0,.066),(.07,.062),(.12,.088),(.163,.073),(.536,.083),(.567,.092)]:
        b.torus((x,y,z+h*sc),r*sc,.009*sc,'brass',22,6)
    lat([(.031,-.042),(.063,-.02),(.065,.014),(.048,.031),(.034,.052),(.056,.074),(.09,.108),(.087,.123),(.069,.16)],'bronze')
    lat([(.001,.146),(.029,.156),(.031,.184),(.032,.469),(.029,.509),(.001,.523)],'灯芯',20)
    lat([(.034,.114),(.068,.139),(.067,.23),(.079,.472),(.09,.502),(.093,.532),(.075,.552),(.013,.552)],'玻璃灯壁',28)
    lat([(.094,.536),(.091,.548),(.08,.557),(.081,.566),(.073,.587),(.002,.592)],'brass')
    for i in range(8):
        a=i*pi/4
        def Q(radius,h,q=0): return (x+sc*(radius*cos(a)-q*sin(a)),y+sc*(radius*sin(a)+q*cos(a)),z+h*sc)
        b.tube([Q(.079,.095),Q(.097,.136),Q(.099,.165),Q(.078,.188)],.0065*sc,'bronze',5)
        if detail:
            b.ball(Q(.08,.578),(.015*sc,.015*sc,.028*sc),'bronze',8,6)
            b.ball(Q(.079,.162),(.011*sc,.011*sc,.022*sc),'brass',8,6)
    if detail:
        # 玻璃正面的几何压纹会在近景呈现细小高光。
        for j in range(19):
            a=tau*j/19
            for s in (-1,1):
                pts=[]
                for k in range(15):
                    t=k/14; th=a+s*t*1.61; rr=(.068+.012*t)*sc
                    pts.append((x+rr*cos(th),y+rr*sin(th),z+sc*(.185+.288*t)))
                b.tube(pts,.00172*sc,'压花玻璃',5)

def main_geometry(foyer=False):
    b=Batch()
    if foyer:
        b.lathe((0,0,0),[(.04,-.151),(.169,-.129),(.187,-.092),(.136,-.069),(.172,-.038),(.192,-.022),(.192,.015)],'bronze',48)
    else:
        rose(b,.553,-.024,14,.155,'粉饰')
        b.torus((0,0,-.055),.442,.041,'粉饰',64,12)
        b.torus((0,0,-.115),.29,.023,'粉饰',48,12)
    stem=[(.001,-.966),(.145,-.93),(.21,-.87),(.232,-.839),(.229,-.695),(.19,-.661),(.096,-.64),(.053,-.554),(.047,-.412),(.083,-.364),(.08,-.327),(.107,-.312),(.102,-.28),(.15,-.223),(.126,-.146),(.036,-.129)]
    b.lathe((0,0,0),stem,'bronze',48)
    for h,r in [(-.872,.228),(-.69,.224),(-.366,.085),(-.217,.141),(-.125,.187)]:
        b.torus((0,0,h),r,.014,'brass',48,8)
    for k in range(12):
        a=k*tau/12
        b.ball(radial(a,.234,-.8),(.026,.026,.03),'brass',12,6)
        for s in [-1,1]:
            branch=cubic([(.0,-.713),(.106,-.59),(.041,-.548),(.023,-.59),(.012,-.636),(.081,-.61),(.052,-.583)],6)
            b.tube([radial(a,.224+(.713+z)*.22,z,q*s) for q,z in branch],.008,'bronze',6)
    b.cyl((0,0,-2.928),(0,0,-.873),.033,'bronze',22)
    for s in (0,pi):
        b.tube([radial(i*.32+s,.036,-.91-i*.00355) for i in range(542)],.0081,'brass',6)
    # 中心器皿、轴头、八根金属辐条。
    b.lathe((0,0,0),[(.008,-3.79),(.11,-3.605),(.058,-3.491),(.132,-3.438),(.119,-3.38),(.281,-3.294),(.28,-3.208),(.241,-3.172),(.184,-3.146),(.129,-3.017),(.174,-2.942),(.324,-2.798),(.35,-2.745),(.059,-2.741)],'bronze',56)
    b.lathe((0,0,0),[(.055,-3.063),(.241,-2.909),(.31,-2.819),(.33,-2.791),(.316,-2.765)],'瓷白',52)
    for h,r in [(-2.738,.358),(-2.8,.336),(-3.179,.243),(-3.283,.283),(-3.407,.12),(-3.537,.083),(-3.743,.05)]:
        b.torus((0,0,h),r,.014,'brass',54)
    rose(b,.245,-3.31,16,.105,'brass')
    for j in range(12):
        a=j*tau/12
        b.tube([radial(a,r,z) for r,z in [(.16,-3.17),(.175,-3.002),(.334,-2.84),(.361,-2.762),(.336,-2.716)]],.011,'brass',7)
        b.ball(radial(a,.35,-2.727),(.03,.03,.029),'bronze',10,6)
        b.tube([radial(a+t*.48,.104*sin(t*pi)+.022,-3.443-.335*t) for t in [i/12 for i in range(13)]],.011,'bronze',6)
    h=-3.11
    b.lathe((0,0,h),[(1.037,-.055),(1.048,-.064),(1.219,-.064),(1.236,-.059),(1.24,-.027),(1.224,-.01),(1.047,-.01),(1.037,-.055)],'bronze',112,False)
    for z,rad,r in [(-.071,1.227,.012),(-.047,1.237,.011),(-.005,1.226,.015),(.132,1.231,.014),(.131,1.097,.015),(-.045,1.036,.015)]:
        b.torus((0,0,h+z),rad,r,'brass' if z!=.132 else 'bronze',128,7)
    spokes=16 if foyer else 8
    for j in range(spokes):
        a=j*tau/spokes+pi/16
        def f(r,z,q=0):return radial(a,r,z,q)
        b.cyl(f(.171,-3.209),f(1.106,h-.034),.021,'brass',8)
        b.cyl(f(.272,-3.258),f(1.065,h-.054),.011,'bronze',6)
        b.cyl(f(.154,-.878),f(1.142,h+.028),.009,'bronze',8)
        for q in (.165,.44,.656,.82):
            z=-.878+q*(h+.906); r=.154+q*.988
            b.ball(f(r,z),(.019,.019,.044),'brass',12,6)
        b.torus(f(.219,-1.011),.048,.009,'bronze',14)
    for j in range(16):
        a=j*tau/16
        def f(r,z,q=0):return radial(a,r,z,q)
        glass_unit(b,f(1.155,h+.119))
        b.cyl(f(1.155,h-.101),f(1.155,h+.147),.034,'bronze',14)
        b.ball(f(1.165,h-.072),(.045,.045,.031),'brass',12,6)
        # 大环外的 S 形铜蔓及两层小叶。
        path=cubic([(1.176,-.014),(1.199,-.448),(1.597,-.366),(1.496,-.18),(1.444,-.079),(1.308,-.164),(1.393,-.242),(1.44,-.283),(1.492,-.191),(1.43,-.187)],10)
        b.tube([f(r,h+z) for r,z in path],.013,'bronze',8)
        path=cubic([(1.222,-.045),(1.275,-.421),(1.628,-.426),(1.572,-.292),(1.549,-.241),(1.521,-.312),(1.557,-.309)],8)
        b.tube([f(r,h+z) for r,z in path],.008,'brass',6)
        b.tube([f(r,h+z) for r,z in cubic([(1.277,-.224),(1.369,-.367),(1.436,-.309),(1.412,-.403)],9)],.011,'bronze',7)
        b.tube([f(r,h+z) for r,z in cubic([(1.439,-.309),(1.472,-.321),(1.518,-.328),(1.553,-.352)],9)],.011,'bronze',7)
        for r,z in [(1.392,-.242),(1.548,-.349),(1.412,-.397)]:
            b.ball(f(r,h+z),(.028,.028,.031),'brass',10,6)
        for q in (-1,1):
            leaf_spine=[(1.419,-.309,0),(1.47,-.342,.005),(1.501,-.381,.014),(1.551,-.386,.009)]
            b.tube([f(r,h+z,q*t) for r,z,t in leaf_spine],[.013,.015,.011,.005],'bronze',7)
            for d in range(3):
                x=1.478+.036*d
                b.tube([f(x-.044,h-.31-.011*d,0),f(x,h-.34,.019*q),f(x+.014,h-.365,.029*q),f(x+.037,h-.393,.012*q)],[.007,.019,.014,.002],'bronze',7)
        for u in range(3):
            ang=a+(u+.5)*tau/48
            for s in (-1,1):
                pts=cubic([(-.076,.002),(-.047,.106),(.027,.149),(.051,.085),(.065,.043),(.008,.049),(.019,.078)],6)
                b.tube([radial(ang,1.226,h+z,s*q) for q,z in pts],.0085,'bronze',6)
        for v in range(10):
            b.ball(radial(a+v*tau/160,1.236,h-.028),(.011,.011,.014),'brass',7,4)
    stem_delta=1.11 if foyer else -HALL_EXTENSION
    b.v=[(x,y,z+stem_delta*min(max((-z-.93)/1.72,0),1)) for x,y,z in b.v]
    return b.finish('前厅 • 十六辐短吊灯' if foyer else '大吊灯 • 十六枝八辐铜饰')

def side_geometry(platform=False):
    b=Batch()
    rose(b,.314,-.018,12,.075,'bronze')
    b.torus((0,0,-.047),.205,.021,'brass',40)
    for k in range(16):
        a=k*tau/16
        for sign in (-1,1):
            path=cubic([(.104,.028),(.212,.002),(.326,.096),(.334,.018),
                        (.335,-.022),(.279,-.006),(.312,.011)],8)
            b.tube([radial(a,r,-.057-.012*sin(i*pi/16),q*sign) for i,(r,q) in enumerate(path)],.009,'bronze',6)
            b.ball(radial(a,.238,-.062,.036*sign),(.011,.011,.014),'brass',9,6)
    b.lathe((0,0,0),[(.02,-1.422),(.057,-1.343),(.037,-1.277),(.099,-1.242),(.068,-1.185),(.177,-1.096),(.195,-1.032),(.128,-.976),(.081,-.908),(.053,-.829),(.035,-.597),(.091,-.548),(.156,-.515),(.162,-.443),(.11,-.395),(.023,-.358),(.021,-.155),(.097,-.115)],'bronze',32)
    for r,h in [(.302,-.968),(.325,-.929),(.129,-.405),(.077,-1.22),(.134,-1.135),(.068,-1.347)]:
        b.torus((0,0,h),r,.01,'brass',42)
    for i in range(8):
        a=i*tau/8
        glass_unit(b,radial(a,.316,-.969),.86,False)
        b.cyl(radial(a,.106,-1.084),radial(a,.304,-.939),.018,'brass',8)
        b.cyl(radial(a,.129,-.458),radial(a,.291,-.565),.01,'bronze',8)
        path=cubic([(.154,-1.029),(.411,-.944),(.452,-1.18),(.322,-1.165),(.251,-1.158),(.294,-1.052),(.333,-1.101)],8)
        b.tube([radial(a,r,z) for r,z in path],.01,'bronze',6)
        b.ball(radial(a,.318,-1.174),(.022,.022,.024),'brass',8,5)
        b.tube([radial(a,.064*sin(t*pi)+.013,-1.24-.169*t) for t in [j/8 for j in range(9)]],.009,'bronze',6)
    if platform:
        b.v=[(x,y,z-PLATFORM_EXTENSION*min(max((-z-.144)/.216,0),1)) for x,y,z in b.v]
    return b.finish('小吊灯 • 站台八枝' if platform else '小吊灯 • 换乘廊')

def place(key,func,pos,scale):
    if key in PROTOS:
        ob=instance(PROTOS[key],PROTOS[key].name,pos)
    else:
        ob=PROTOS[key]=func()
        ob.location=pos
    ob.scale=(scale,)*3
    return ob

def main_lamp(x,y,ceiling_z,scale=1.0,foyer=False):
    obj=place('foyer' if foyer else 'big',lambda:main_geometry(foyer),(x,y,ceiling_z),scale)
    z=ceiling_z-(2.13 if foyer else 3.24+HALL_EXTENSION)*scale
    area('主灯 • 下照',(x,y,z),(x,y,0),426*scale**2,2.34*scale,LAMP_COLOR).visible_glossy=False
    # 同一灯环的磨砂罩形成展宽的反光。高光和漫反射分量分开取样，避免重复照亮石材。
    area('主灯 • 环下柔反射',(x,y,z),(x,y,0),315.24*scale**2,2.34*scale,LAMP_COLOR).visible_diffuse=False
    light('主灯 • 灯环漫射',(x,y,z+.58*scale),376*scale**2,LAMP_COLOR,1.272*scale).visible_glossy=False
    for j in range(16):
        a=j*tau/16
        center=(x+1.176*scale*cos(a),y+1.176*scale*sin(a),z+.562*scale)
        light('压花玻璃筒 • 反射',center,24.915*scale**2,(1,.852,.665),.060*scale).visible_diffuse=False
    upward=92 if foyer else 32
    area('主灯 • 拱顶反照',(x,y,z+.9*scale),(x,y,z+4),upward*scale**2,2.25*scale,(1,.875,.709))
    return obj

def side_lamp(x,y,h):
    obj=place('platform',lambda: side_geometry(True),(x,y,h),1)
    h-=PLATFORM_EXTENSION
    light('站台吊灯 • 灯罩',(x,y,h-.755),318,(1,.74,.514),.576).visible_glossy=False
    for k in range(8):
        a=tau*k/8
        center=(x+.337*cos(a),y+.337*sin(a),h-.677)
        light('站台吊灯 • 玻璃反射',center,11,(1,.805,.59),.052).visible_diffuse=False
    area('站台吊灯 • 上反照',(x,y,h-.51),(x,y,h+2),19,1.08,SIDE_COLOR).visible_glossy=False
    area('站台吊灯 • 下照',(x,y,h-1.105),(x,y,0),118,.78,(1,.771,.544))
    return obj

def build():
    collection('06 灯光 • 大厅与站台吊灯')
    for y in MAIN:main_lamp(0,y,9)
    for s in (-1,1):
        # 横向实拍显示小吊灯在大吊灯前后各一个柱间，纵向错开 4.5 米。
        for i in range(-8,8):
            x=s*8.14
            side_lamp(x,i*9+4.5,side_z(abs(x))-.004)
    collection('07 隐藏式檐口灯带')
    rng=Random(53)
    for s in (-1,1):
        for i in range(-18,17):
            y=i*4.5+2.25
            area('沿檐上洗',(s*4.714,y,5.198),(s*3.99,y,6.92),rng.uniform(53,67),4.49,(.676,.808,1),'RECTANGLE',.077)
