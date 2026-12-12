"""使用 OptiX 持续缓存拍摄指定相机或动画帧。示例见交付说明。"""
import sys, time, argparse, os
from math import pi, radians
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]

def gpu(sc):
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX'
    pref.refresh_devices()
    for d in pref.devices: d.use=d.type=='OPTIX'
    print('OPTIX',[(d.name,d.use) for d in pref.devices],flush=True)
    if not any(d.use for d in pref.devices): raise RuntimeError('OptiX 设备不可用')
    sc.cycles.device='GPU'

def still_camera(sc,view):
    # 仅用作资料配准。按实拍视场反求的超广角不参与游览片的连续运镜。
    archive={
        'check35':((-.6712,-35.1555,1.6505),(108.3012,1.829,-6.4695),14.8413),
        'check33':((-5.2158,-36.6453,1.6489),(117.2681,-.5848,5.8509),49.5237),
        'check32':((-.0072,-12.0918,1.5301),(66.2222,-.8046,180.1506),51.5831),
        'check29':((.0632,-10.8321,1.609),(147.5405,-1.9551,.8042),16.9398),
        'check31':((.007,66.625,1.532),(90.351,-.006,180.247),16.417),
        'check47':((.054,-39.693,1.556),(93.405,.018,.336),18.078),
        'check25':((-5.368,-44.979,1.275),(96.509,0,-89.892),15.657)}
    views={
        'axis':((0,-58.9,1.56),(0,-46.9,3.61),22),
        'reverse':((-.49,49,1.62),(0,38,3.49),23),
        'platform':((6.62,-46.6,1.57),(8.07,-35,1.98),24),
        'side':((1.66,-42.1,1.55),(6.9,-37.15,2.27),22),
        'profile':((-.33,-45.0,1.6),(5.51,-45,2.78),22),
        'capital':((3.51,-40.8,1.61),(5.47,-38.25,2.65),46),
        'lamp':((1.22,-51.73,1.62),(0,-45.15,6.36),33),
        'ceiling':((-.2,-46.3,1.62),(0,-36.2,8.13),29),
        'picture':((0,-36.08,1.65),(0,-36,9),24),
        'art':((.15,-37.9,1.6),(-4.09,-44.84,6.97),40),
        'medal':((.4,-43.2,1.62),(4.07,-45,6.96),28),
        'arm':((-.04,12.7,1.62),(-4.07,9,6.96),29),
        'seal':((.3,65.8,1.62),(4.04,63,6.96),28),
        'wing':((.12,-35.48,1.58),(-4.27,-36,6.36),27),
        'escalator':((2.99,-31.5,1.55),(0,-20,2.37),24),
        'vestibule':((0,-87,3.31),(0,-70,3.6),24),
        'foyer':((0,-93,5.6),(0,-99,7.25),20),
        'lenin':((-.55,65,1.55),(0,78,3.25),26),
        'name':((7.31,-35.65,1.59),(11.92,-36,1.53),32)}
    views.update({
        'star':((-.06,-94.81,5.339),(0,-98.41,8.291),20),
        'vault':((-.36,-52.4,1.58),(0,-41.95,6.42),23),
        'galerie':((-.22,-39.4,1.58),(4.48,-32.45,3.11),23),
        'counter':((.32,-32.2,1.61),(0,-47.6,4.56),24),
        'hero':((0,-40.51,1.6),(0,-30.5,3.54),23),
        'gallery':((1.72,-38.08,1.58),(-3.55,-29.63,3.74),21.5),
        'rail':((7.093,-38.16,1.585),(7.54,-28.21,2.832),24.5),
        'stairs':((-.41,-92.94,5.296),(0,-79,3.94),25),
        'corbel':((7.041,-39.27,1.57),(11.92,-38.22,2.75),68),
        'lampclose':((0,39.21,1.63),(0,45,5.88),45),
        'hallway':((13.2,.82,-4.77),(32.3,.82,-4.14),25),
        'transfer':((8.3,3.1,-4.76),(-3.7,3.10,-4.05),25),
        'lower':((54.85,-14.202,-4.78),(65.57,-14.419,-3.61),26),
        'bank':((61.45,-13.869,-4.71),(46.66,-18.289,-3.23),25),
        'incline':((40.588,-21.88,.10),(51.014,-18.601,-4.44),24),
        'upper':((-18.534,-40.473,33.12),(-27.597,-43.323,32.88),23.8),
        'turn':((-27.339,-38.608,32.984),(-26.858,-44.517,33.09),19.7),
        'fit100':((-27.573,-39.699,32.786),(-26.719,-45.435,33.148),15.03),
        'service':((-22.927,-41.205,32.986),(-20.854,-42.66,32.794),18.6),
        'upperback':((-24.993,-41.602,33.22),(-15.453,-38.603,33.0),23)})
    painting=view.startswith('artwork')
    if view in archive:
        pos,rotation,f=archive[view]
    elif painting:
        number=int(view.removeprefix('artwork'))
        y=54-18*(number-1)
        pos,target,f=(0,y,1.62),(0,y,9),20.2
    else:
        pos,target,f=views[view]
    obj=bpy.data.objects.new('复核机位 • '+view,bpy.data.cameras.new('取景器'))
    sc.collection.objects.link(obj)
    sc.camera=obj
    obj.location=pos
    if view in archive:
        obj.rotation_euler=tuple(radians(a) for a in rotation)
        if view in {'check25','check31','check47'}:
            sc.render.resolution_y=round(sc.render.resolution_x*(.5 if view=='check25' else 2/3))
    elif painting:
        obj.rotation_euler=(pi,0,0)
        obj.data.sensor_fit='VERTICAL'
        obj.data.sensor_height=36
        sc.render.resolution_x,sc.render.resolution_y=round(sc.render.resolution_x*2/3),sc.render.resolution_x
    else:
        obj.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    obj.data.lens=f
    obj.data.clip_end=500
    obj.data.display_size=.16
    return obj

def main():
    pa=argparse.ArgumentParser()
    pa.add_argument('--samples',type=int,default=12)
    pa.add_argument('--width',type=int,default=1152)
    pa.add_argument('--output',default='work/review')
    pa.add_argument('--views',nargs='+',default=[])
    pa.add_argument('--frames',nargs='+',type=int,default=[])
    pa.add_argument('--range',nargs=2,type=int)
    pa.add_argument('--step',type=int,default=1)
    pa.add_argument('--exposure',type=float)
    pa.add_argument('--prefix',default='')
    pa.add_argument('--resume',action='store_true')
    pa.add_argument('--denoise',default='OPENIMAGEDENOISE')
    pa.add_argument('--threshold',type=float,default=.0)
    pa.add_argument('--jpeg',type=int,default=0)
    pa.add_argument('--depth',default='8')
    pa.add_argument('--bounces',type=int,default=3)
    pa.add_argument('--motion',type=float,default=0)
    pa.add_argument('--cpu',action='store_true',help='在无 OptiX 设备时使用 CPU 渲染并降噪')
    args=pa.parse_args(sys.argv[sys.argv.index('--')+1:])
    sc=bpy.context.scene
    if args.cpu:
        sc.cycles.device='CPU'
        sc.render.compositor_device='CPU'
    else:
        gpu(sc)
    sc.render.resolution_x=args.width
    sc.render.resolution_y=round(args.width*9/16)
    sc.render.resolution_percentage=100
    sc.cycles.samples=args.samples
    sc.cycles.use_adaptive_sampling=bool(args.threshold)
    sc.cycles.diffuse_bounces=args.bounces
    sc.cycles.adaptive_threshold=args.threshold
    sc.cycles.denoiser=args.denoise
    sc.cycles.denoising_use_gpu=not args.cpu
    sc.render.use_motion_blur=args.motion>0
    if args.motion: sc.render.motion_blur_shutter=args.motion
    if args.exposure is not None: sc.view_settings.exposure=args.exposure
    if args.jpeg:
        sc.render.image_settings.file_format='JPEG'
        sc.render.image_settings.quality=args.jpeg
    else:
        sc.render.image_settings.file_format='PNG'
        sc.render.image_settings.color_depth=args.depth
    sc.render.use_persistent_data=True
    dest=ROOT/args.output
    dest.mkdir(exist_ok=True,parents=True)
    def photograph(label):
        filename=dest/(args.prefix+label+('.jpg' if args.jpeg else '.png'))
        if args.resume and filename.is_file() and filename.stat().st_size>1024:
            with filename.open('rb') as existing:
                existing.seek(-12,2)
                tail=existing.read()
            signature=b'\xff\xd9' if args.jpeg else b'IEND\xaeB\x60\x82'
            if tail.endswith(signature):
                return
        start=time.monotonic()
        raw=filename.with_name('.writing_'+filename.name)
        sc.render.filepath=str(raw)
        bpy.ops.render.render(write_still=True)
        os.replace(raw,filename)
        print('RENDERED',filename.name,round(time.monotonic()-start,3),'s',flush=True)
    if args.range: args.frames=range(args.range[0],args.range[1]+1,args.step)
    for frame in args.frames:
        sc.frame_set(frame)
        photograph(f'{frame:04d}')
    if args.views:
        # 清除本次后台会话的时间线绑定，静帧换机位时不再被动画相机接管。
        sc.timeline_markers.clear()
        sc.render.use_motion_blur=False
    for view in args.views:
        sc.render.resolution_x=args.width
        sc.render.resolution_y=round(args.width*9/16)
        still_camera(sc,view)
        photograph(view)

if __name__=='__main__':main()
