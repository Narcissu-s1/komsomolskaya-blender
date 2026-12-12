"""将球面全景、首视角缩略图和本地交互查看器封装为一份离线 HTML。
在根目录运行 python scripts/walkthrough.py。使用 --test 先看小尺寸检查版。
"""
from pathlib import Path
import base64
import io
import json
import math
import csv
import sys
import numpy as np
from PIL import Image
from panoramas import ROOT,VIEWS

def first_view(im,yaw,pitch,w=326,h=184,fov=76):
    # 相机水平正向为 +Y。横向视场与网页打开时一致。
    y,x=np.mgrid[0:h,0:w].astype(float)
    scale=math.tan(math.radians(fov/2))*2/w
    x=(x+.5-w/2)*scale
    y=(h/2-y-.5)*scale
    p=math.radians(pitch)
    z=math.sin(p)+y*math.cos(p)
    f=math.cos(p)-y*math.sin(p)
    lng=(np.arctan2(x,f)+math.radians(yaw))/(2*math.pi)+.5
    lat=.5-np.arctan2(z,np.hypot(x,f))/math.pi
    source=np.asarray(im)
    iu=np.floor(lng*im.width).astype(int)%im.width
    iv=np.minimum(im.height-1,np.floor(lat*im.height).astype(int))
    return Image.fromarray(source[iv,iu])

def jpeg(image,q):
    memory=io.BytesIO()
    image.save(memory,'JPEG',quality=q,subsampling=0)
    return 'data:image/jpeg;base64,'+base64.b64encode(memory.getvalue()).decode('ascii')

def main(test):
    folder=ROOT/('work/pano-test' if test else 'renders/Panoramas')
    dest=ROOT/('work/环视试片.html' if test else 'delivery/十二处环视.html')
    check=ROOT/('work/pano-test' if test else 'delivery/Checks')
    check.mkdir(parents=True,exist_ok=True)
    entries=[];rows=[]
    expected=(1536,768) if test else (5120,2560)
    for i,(key,title,place,caption,loc,yaw,pitch) in enumerate(VIEWS):
        file=folder/(key+'.png')
        if test and not file.exists():continue
        with Image.open(file) as img:
            assert img.mode=='RGBA' and img.size==expected,(file,img.mode,img.size)
            a=np.array(img.getchannel('A'))
            alpha_min=int(a.min())
            transparent=int(np.sum(a<128))
            partial=int(np.sum((a>=128)&(a<255)))
            rgb=img.convert('RGB')
        thumb=first_view(rgb,yaw,pitch,592,334,100 if key=='mosaics' else 76)
        if test:
            thumb.save(folder/(key+'.jpg'),quality=92)
        mini=thumb.resize((296,167),Image.Resampling.LANCZOS)
        entries.append(dict(number=i+1,id=key,name=title,zone=place,caption=caption,
                            yaw=yaw,pitch=pitch,position=loc,thumbnail=jpeg(mini,86),url=jpeg(rgb,95)))
        print(i+1,key,expected,'min',alpha_min,'transparent',transparent,'partial',partial,flush=True)
        rows.append([i+1,key,title,*loc,*expected,alpha_min,transparent,partial])
    if not rows: raise RuntimeError('还没有完成的球面渲染')
    with (check/'环视检查.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['序号','编号','机位','X','Y','Z','宽','高','最小 Alpha','Alpha < 128','128 ≤ Alpha < 255'])
        w.writerows(rows)
    template=Path(__file__).with_suffix('.html').read_text(encoding='utf-8-sig')
    page=template.replace('__PANORAMAS__',json.dumps(entries,separators=(',',':'),ensure_ascii=False))
    page=page.replace('__SIZE__',str(expected[0])+' × '+str(expected[1]))
    credits=base64.b64encode((ROOT/'CREDITS.md').read_bytes()).decode('ascii')
    page=page.replace('__CREDITS__','data:text/markdown;base64,'+credits)
    dest.write_text(page,encoding='utf8')
    print(dest,dest.stat().st_size,flush=True)

if __name__=='__main__':
    main('--test' in sys.argv)
