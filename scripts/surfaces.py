"""按车站实景的材质分区组织节点。石材纹理以世界坐标米制投射。"""
from kit import *
from random import Random

def node(mat,kind,pos):
    n=mat.node_tree.nodes.new('ShaderNode'+kind)
    n.location=pos
    return n

def wire(mat,src,inp):
    if isinstance(src,bpy.types.NodeSocket):
        mat.node_tree.links.new(src,inp)
    else: inp.default_value=src

def image_node(mat,path,coords,pos=(-720,160),box=True,data=False):
    img=bpy.data.images.load(str(path),check_existing=True)
    if data: img.colorspace_settings.name='Non-Color'
    tex=node(mat,'TexImage',pos)
    tex.image=img
    if box:
        tex.projection='BOX'
        tex.projection_blend=.12
    if coords is not None: wire(mat,coords,tex.inputs[0])
    return tex.outputs[0]

def multiply(m,source,color,xy):
    n=node(m,'VectorMath',xy); n.operation='MULTIPLY'
    wire(m,source,n.inputs[0]); wire(m,color,n.inputs[1])
    return n.outputs[0]

def scale_add(m,source,a,b,xy):
    n=node(m,'Math',xy); n.operation='MULTIPLY_ADD'
    for i,x in enumerate([source,a,b]): wire(m,x,n.inputs[i])
    return n.outputs[0]

def noise(m,loc,scale,detail=3,rough=.6,coords=None):
    n=node(m,'TexNoise',loc)
    if coords is None: coords=node(m,'NewGeometry',(loc[0]-220,loc[1])).outputs['Position']
    wire(m,coords,n.inputs[0])
    n.inputs['Scale'].default_value=scale
    n.inputs['Detail'].default_value=detail
    n.inputs['Roughness'].default_value=rough
    return n.outputs[0]

def bump(m,src,dist,strength=.32):
    n=node(m,'Bump',(-300,-370))
    n.inputs['Distance'].default_value=dist
    n.inputs['Strength'].default_value=strength
    wire(m,src,n.inputs['Height'])
    wire(m,n.outputs['Normal'],m.node_tree.nodes['Principled BSDF'].inputs['Normal'])
    return n

def crevices(m,src,distance,amount):
    # 灰尘只沉积在檐线、花叶、卷轴内的凹角。保留原有的间接照明。
    ao=node(m,'AmbientOcclusion',(-810,810))
    ao.samples=2
    ao.inputs['Distance'].default_value=distance
    factor=scale_add(m,ao.outputs['AO'],amount,1-amount,(-540,790))
    return multiply(m,src,factor,(-273,480))

def stone(name,file,tint,rough,scale,offset):
    floor=file=='Kuznechnoye'
    m=material(name,'#876752' if floor else '#c8b9a9',rough)
    bs=m.node_tree.nodes['Principled BSDF']
    geometry=node(m,'NewGeometry',(-2130,110))
    p=geometry.outputs['Position']
    vec=multiply(m,p,scale,(-1870,140))
    slice_offset=multiply(m,geometry.outputs['Random Per Island'],(.62,1.337,2.51),(-1860,-155))
    tile=node(m,'VectorMath',(-1610,90));tile.operation='ADD'
    wire(m,slice_offset,tile.inputs[0]);wire(m,vec,tile.inputs[1])
    shift=node(m,'VectorMath',(-1335,150));shift.operation='ADD'
    wire(m,tile.outputs[0],shift.inputs[0]); shift.inputs[1].default_value=offset
    vec=shift.outputs[0]
    folder=ROOT/'assets/stone'
    albedo=image_node(m,folder/(file+'.png' if floor else file+'_2K-JPG_Color.jpg'),vec,(-900,480))
    albedo=multiply(m,albedo,tint,(-530,490))
    if name=='cream':
        albedo=crevices(m,albedo,.162,.79)
        # 老石材有不规则浅蚀斑。将斑点限制在少数区域，保留压板和旋涡的大面光泽。
        flecks=noise(m,(-1540,1020),53,5,.716,p)
        stops=node(m,'ValToRGB',(-1180,1020))
        stops.color_ramp.elements[0].position=.245
        stops.color_ramp.elements[0].color=(.645,.623,.579,1)
        stops.color_ramp.elements[1].position=.495
        stops.color_ramp.elements[1].color=(1.051,1.04,1.01,1)
        wire(m,flecks,stops.inputs['Fac'])
        albedo=multiply(m,albedo,stops.outputs['Color'],(-370,760))
    wire(m,albedo,bs.inputs['Base Color'])
    wear=image_node(m,folder/('Polish.png' if floor else file+'_2K-JPG_Roughness.jpg'),vec,(-900,120),data=True)
    gloss=scale_add(m,wear,.52 if floor else .28,rough-(.256 if floor else .05),(-550,160))
    if name=='marble' or name.startswith('石材 '):
        gloss.node.inputs[1].default_value=.12
        gloss.node.inputs[2].default_value=.024+max(0,rough-.085)*.58
    wire(m,gloss,bs.inputs['Roughness'])
    relief=image_node(m,folder/'Grain.png',vec,(-900,-320),data=True) if floor else wear
    small=bump(m,relief,.00115 if floor else .00032,.39 if floor else .12)
    if floor:
        # 中等尺度表面波纹使抛光痕迹在低视点下切断长条反光。
        soft=node(m,'Bump',(-240,-630))
        soft.inputs['Distance'].default_value=.0032
        soft.inputs['Strength'].default_value=.27
        wire(m,noise(m,(-860,-630),10.5,3,.58,p),soft.inputs['Height'])
        wire(m,soft.outputs['Normal'],small.inputs['Normal'])
    bs.inputs['IOR'].default_value=1.515
    m.diffuse_color=(.18,.09,.06,1) if floor else tuple(min(.98,t*.63) for t in tint)+(1,)
    return m

def patina(key,base,low,high,scale,amplitude,metal=0,displace=.0003):
    m=material(key,base,low,metal)
    bs=m.node_tree.nodes['Principled BSDF']
    p=node(m,'NewGeometry',(-1360,150)).outputs['Position']
    v=noise(m,(-1070,380),scale,4,.59,p)
    ramp=node(m,'ValToRGB',(-700,400))
    ramp.color_ramp.elements[0].position=.18
    ramp.color_ramp.elements[1].position=.82
    for i,sign in enumerate([-1,1]):
        ramp.color_ramp.elements[i].color=tuple(min(1,c*(1+sign*amplitude)) for c in srgb(base)[:3])+(1,)
    wire(m,v,ramp.inputs[0])
    color=ramp.outputs[0]
    if key in ['粉饰','plaster','yellow']:
        color=crevices(m,color,.206,.68 if key=='粉饰' else .53)
    wire(m,color,bs.inputs['Base Color'])
    wire(m,scale_add(m,v,high-low,low,(-490,110)),bs.inputs['Roughness'])
    if displace: bump(m,noise(m,(-795,-260),170,2,.63,p),displace,.33)
    return m

def prepare():
    basic_materials()
    rng=Random(311)
    # 石板纹理交替沿层理方向和横向切割。两排石面按实景分为灰、奶黄和棕红花色。
    profiles=[
        ('Seamed0',(.93,.938,.992)),('Seamed1',(.897,.841,.759)),
        ('Marble018',(.899,.869,.748)),('Seamed3',(.937,.944,.921)),
        ('Marble024',(1.622,1.71,1.665)),('Seamed2',(.985,.93,.911)),
        ('Marble007',(1.591,1.918,2.121)),('Seamed0',(.925,.953,.999)),
        ('Marble024',(1.621,1.734,1.623)),('Seamed1',(.879,.858,.826)),
        ('Marble014',(.742,.789,.827)),('Seamed2',(.835,.873,.971))]
    for j,(src,rgb) in enumerate(profiles):
        stone('marble' if j==0 else '石材 %02d'%j,src,rgb,rng.uniform(.063,.108),(.399,.423,rng.uniform(.33,.57)),tuple(rng.random() for _ in range(3)))
    stone('black','Marble007',(.155,.19,.217),.165,(.56,.61,.65),(.3,.1,.2))
    stone('cream','Seamed1',(.982,1.01,.943),.238,(.49,.41,.56),(.12,.78,.4))
    for j in range(9):
        a=rng.uniform(.86,1.16) if j else 1
        stone('granite' if j==0 else '铺地 %02d'%j,'Kuznechnoye',(a*.834,a*rng.uniform(.802,.918),a*rng.uniform(.716,.837)),rng.uniform(.165,.249),(.43,.43,.43),tuple(rng.random() for _ in range(3)))
    stone('月台红石','Kuznechnoye',(.734,.86,.818),.239,(.54,.52,.57),(.2,.37,.09))
    stone('浅色安全带','Kuznechnoye',(2.96,3.74,3.33),.32,(.48,.48,.48),(.5,.22,.21))
    patina('plaster','#ede8dc',.63,.77,1.8,.123,displace=.00074)
    patina('yellow','#e9c153',.63,.74,1.14,.086,displace=.001)
    patina('粉饰','#faf8f0',.49,.69,2.9,.06,displace=.00054)
    patina('bronze','#4a3e30',.176,.42,12,.38,.93)
    patina('brass','#b09564',.154,.357,13,.28,.93)
    patina('铜锈','#493b31',.3,.59,12,.51,.77)
    patina('steel','#bcb7ae',.19,.39,8,.15,.86)
    patina('iron','#534b40',.285,.53,9,.36,.82)
    patina('wood','#7a4a2c',.24,.42,7,.29)
    patina('混凝土','#4d443b',.57,.92,4,.42,displace=.006)
    patina('旧枕木','#372a23',.57,.8,6,.48,displace=.004)
    material('瓷白','#fff4e1',.28)
    material('檐槽','#4b3a2a',.59)
    material('阴缝','#716353',.67)
    material('绝缘黑','#161617',.54)
    material('检修红','#813328',.38,.28)
    material('玻璃灯壁','#ffebc6',.28,0,11)
    material('压花玻璃','#ffefcf',.24,0,3.6)
    material('灯芯','#fff2d6',.22,0,26)
    material('沿口光','#fcf6e9',.28,0,6)
    # 玻璃与光源分离。关闭灯罩的间接采样以控制移动镜头的亮点。
    for key in ['玻璃灯壁','压花玻璃','灯芯','沿口光','opal']:
        m=bpy.data.materials[key]
        if hasattr(m.cycles,'emission_sampling'): m.cycles.emission_sampling='NONE'
        tree=m.node_tree
        bs=tree.nodes['Principled BSDF']
        lp=node(m,'LightPath',(-650,60))
        v=scale_add(m,lp.outputs['Is Camera Ray'],bs.inputs['Emission Strength'].default_value*.87,.32,(-390,160))
        wire(m,v,bs.inputs['Emission Strength'])
        if key!='沿口光':
            n=node(m,'Math',(-410,-230));n.operation='MAXIMUM'
            wire(m,lp.outputs['Is Camera Ray'],n.inputs[0])
            wire(m,lp.outputs['Is Glossy Ray'],n.inputs[1])
            # 富有方向性的亮度由实体面光源承担，保留灯筒倒影。
            tree.links.remove(bs.inputs['Emission Strength'].links[0])
            if key=='玻璃灯壁':
                bs.inputs['Transmission Weight'].default_value=.65
                bs.inputs['Roughness'].default_value=.17
                bs.inputs['Base Color'].default_value=(.432,.36,.29,1)
                facing=node(m,'LayerWeight',(-760,-490))
                facing.inputs['Blend'].default_value=.314
                factor=scale_add(m,facing.outputs['Facing'],-.656,.83,(-475,-540))
                mix=node(m,'Math',(-240,-304)); mix.operation='MULTIPLY'
                wire(m,n.outputs[0],mix.inputs[0]);wire(m,factor,mix.inputs[1])
                val=mix.outputs[0]
            elif key=='灯芯':
                val=scale_add(m,lp.outputs['Is Transmission Ray'],6.3,1.55,(-210,-120))
            else:
                if key=='压花玻璃':
                    bs.inputs['Base Color'].default_value=(.23,.173,.14,1)
                val=scale_add(m,n.outputs[0],.55 if key=='压花玻璃' else 5.8,.12,(-210,-120))
            wire(m,val,bs.inputs['Emission Strength'])
    return True
