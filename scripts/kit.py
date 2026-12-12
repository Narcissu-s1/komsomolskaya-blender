"""地铁站几何工具。长度单位为米，z 轴向上。"""
import math
from math import sin, cos, tau, pi
from pathlib import Path
from functools import lru_cache
import bpy
import numpy as np
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
active = None

def collection(name):
    global active
    active = bpy.data.collections.get(name)
    if active is None:
        active = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(active)
    return active

def link(ob):
    (active or bpy.context.scene.collection).objects.link(ob)
    return ob

def srgb(hexcolor):
    if not isinstance(hexcolor, str):
        return tuple(hexcolor[:3]) + (1.,)
    v = bytes.fromhex(hexcolor.lstrip('#'))
    return tuple(((x/255+.055)/1.055)**2.4 if x>10 else x/3294.6 for x in v)+(1.,)

def material(name, color, rough=.4, metal=0, emit=0):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = srgb(color)
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = srgb(color)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    if emit:
        bs.inputs['Emission Color'].default_value = srgb(color)
        bs.inputs['Emission Strength'].default_value = emit
    return m

def basic_materials():
    for row in [
        ('marble','#c9baa7',.29), ('cream','#e5d6bd',.38), ('plaster','#eee9db',.64),
        ('yellow','#e5b653',.68), ('granite','#805343',.34), ('black','#332824',.26),
        ('bronze','#795033',.32,.85), ('brass','#c19756',.29,.8), ('steel','#a7a6a1',.27,.85),
        ('rubber','#201f20',.58), ('glass','#c9e0de',.16,.26), ('opal','#fff1db',.24,0,8),
        ('wood','#794a31',.38), ('grout','#514136',.88), ('iron','#474039',.37,.72)]:
        material(*row)

def light(name,xyz,watts,color=(1,.85,.64),radius=.5):
    data = bpy.data.lights.new(name,'POINT')
    data.energy, data.color, data.shadow_soft_size = watts, color, radius
    ob=link(bpy.data.objects.new(name,data))
    ob.location=xyz
    return ob

def area(name,xyz,target,watts,size,color=(1,.84,.68),shape='DISK',sy=0):
    data=bpy.data.lights.new(name,'AREA')
    data.energy, data.color, data.shape, data.size=watts,color,shape,size
    if sy: data.size_y=sy
    ob = link(bpy.data.objects.new(name,data))
    ob.location=xyz
    ob.rotation_euler=(Vector(target)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
    return ob

def instance(proto,name,pos,ang=0):
    ob=link(bpy.data.objects.new(name,proto.data))
    ob.location=pos
    if ang: ob.rotation_euler.z=ang
    return ob

def array(proto,coords):
    for i,p in enumerate(coords):
        ob=proto if i==0 else instance(proto,proto.name,p)
        ob.location=p

@lru_cache(None)
def circle(n):
    return [(cos(i*tau/n),sin(i*tau/n)) for i in range(n)]

@lru_cache(None)
def box_data(chamfer):
    # 每个角截出三个点，在板材真正的边缘产生窄反光。
    points=[]; sides=[]
    for i in range(8):
        sign=tuple(1 if i & (1<<k) else -1 for k in range(3))
        for j in range(3 if chamfer else 1):
            points.append((sign,j))
    for k in range(3):
        u,v=(k+1)%3,(k+2)%3
        for s in (0,1):
            i=s<<k
            face=[i,i|(1<<u),i|(1<<u)|(1<<v),i|(1<<v)]
            if chamfer: face=[j*3+k for j in face]
            sides.append(face if s else face[::-1])
        if not chamfer: continue
        for a in (0,1):
            for b in (0,1):
                i=((a<<u)|(b<<v))*3
                j=i+(1<<k)*3
                face=[i+u,i+v,j+v,j+u]
                sides.append(face if a==b else face[::-1])
    if chamfer:
        for i in range(8):
            face=[3*i,3*i+1,3*i+2]
            sides.append(face if i.bit_count()%2 else face[::-1])
    return points,sides

class Batch:
    def __init__(self):
        self.v=[]; self.f=[]; self.mat=[]; self.sm=[]
        self.slots={}; self.uv={}
    def slot(self,mat):
        if mat not in self.slots: self.slots[mat]=len(self.slots)
        return self.slots[mat]
    def face(self,points,mat,uv=None,smooth=False):
        i=len(self.v)
        self.v.extend(tuple(p) for p in points)
        if uv is not None: self.uv[len(self.f)]=uv
        self.f.append(tuple(range(i,len(self.v))))
        self.mat.append(self.slot(mat))
        self.sm.append(smooth)
    def mesh(self,verts,faces,mat,smooth=False):
        i=len(self.v)
        self.v.extend(tuple(p) for p in verts)
        first=len(self.f)
        self.f.extend(tuple(i+j for j in f) for f in faces)
        amount=len(self.f)-first
        self.mat.extend([self.slot(mat)]*amount)
        self.sm.extend([smooth]*amount)
    def box(self,center,size,mat,bevel=0):
        x,y,z=center; a,b,c=(abs(float(t))*.5 for t in size)
        w=min(max(bevel,0),.92*min(a,b,c))
        pts,faces=box_data(w>0)
        if w:
            verts=[(x+i*(a-w*(k!=0)),y+j*(b-w*(k!=1)),z+h*(c-w*(k!=2))) for (i,j,h),k in pts]
        else:
            verts=[(x+i*a,y+j*b,z+h*c) for (i,j,h),k in pts]
        self.mesh(verts,faces,mat)
    def grid(self,rows,mat,closed=False,loop=False,smooth=True,reverse=False):
        n=len(rows[0]); m=len(rows); f=[]
        for j in range(m if loop else m-1):
            a=j*n; b=((j+1)%m)*n
            for k in range(n if closed else n-1):
                u=(k+1)%n
                face=(a+k,a+u,b+u,b+k)
                f.append(face[::-1] if reverse else face)
        self.mesh([p for row in rows for p in row],f,mat,smooth)
    def cyl(self,p1,p2,r,mat,n=16,r2=None):
        a,b=Vector(p1),Vector(p2)
        if (b-a).length_squared<1e-15: return
        d=(b-a).normalized(); u=d.orthogonal().normalized(); v=d.cross(u)
        directions=[u*x+v*y for x,y in circle(n)]
        bottom=[a+q*r for q in directions]; top=[b+q*(r if r2 is None else r2) for q in directions]
        self.grid([bottom,top],mat,True)
        self.face(bottom[::-1],mat); self.face(top,mat)
    def ball(self,center,radii,mat,n=16,rings=10):
        x,y,z=center
        a,b,c=(radii,)*3 if isinstance(radii,(int,float)) else radii
        rows=[]
        for j in range(rings+1):
            t=pi*(j/rings-.5); scale=max(.0002,cos(t))
            rows.append([(x+a*scale*u,y+b*scale*v,z+c*sin(t)) for u,v in circle(n)])
        self.grid(rows,mat,True)
    def tube(self,points,r,mat,n=8,closed=False):
        points=[Vector(p) for p in points]
        if len(points)<2: return
        rows=[]; u=None; m=len(points)
        for j,p in enumerate(points):
            prev=points[j-1] if j or closed else p
            nxt=points[(j+1)%m] if closed or j<m-1 else p
            d=(nxt-prev).normalized()
            if d.length_squared<1e-9: d=(nxt-p).normalized()
            if u is None or abs(u.dot(d))>.999:
                u=d.orthogonal().normalized()
            else:
                u=(u-u.dot(d)*d).normalized()
            v=d.cross(u)
            width=r[j] if isinstance(r,(list,tuple)) else r
            rows.append([p+width*(x*u+y*v) for x,y in circle(n)])
        self.grid(rows,mat,True,closed)
        if not closed:
            self.face(rows[0][::-1],mat); self.face(rows[-1],mat)
    def lathe(self,center,profile,mat,n=32,smooth=True,start=0):
        x,y,z=center
        ring=[(cos(start+i*tau/n),sin(start+i*tau/n)) for i in range(n)]
        self.grid([[(x+r*u,y+r*v,z+h) for u,v in ring] for r,h in profile],mat,True,smooth=smooth)
    def torus(self,center,R,r,mat,n=32,k=8):
        x,y,z=center
        self.grid([[(x+(R+r*u)*a,y+(R+r*u)*b,z+r*v) for a,b in circle(n)] for u,v in circle(k)],mat,True,True)
    def finish(self,name):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f,shade_flat=False)
        for key in self.slots:
            me.materials.append(bpy.data.materials[key] if isinstance(key,str) else key)
        me.polygons.foreach_set('material_index',np.array(self.mat,dtype=np.int32))
        me.polygons.foreach_set('use_smooth',np.array(self.sm,dtype=np.bool_))
        if self.uv:
            layer=me.uv_layers.new(name='UVMap')
            arr=np.zeros((len(me.loops),2),dtype=np.float32)
            for i,uv in self.uv.items():
                start=me.polygons[i].loop_start
                arr[start:start+len(uv)]=uv
            layer.data.foreach_set('uv',arr.ravel())
        me.update()
        return link(bpy.data.objects.new(name,me))
