"""按八幅画的展开宽度与约 30 万颗镶嵌片估算手工错缝法线。"""
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).resolve().parents[1] / "assets/mosaics"


def fabricate():
    rng=np.random.default_rng(19520130)
    H,Wd=4864,3072
    im=np.zeros((H,Wd,3),np.uint8)
    nu,nv=520.,822.
    rowshift=rng.uniform(-.45,.45,840).astype('float32')
    tilt_u=rng.normal(0,.036,(840,540)).clip(-.105,.105).astype('float32')
    tilt_v=rng.normal(0,.039,(840,540)).clip(-.105,.105).astype('float32')
    chip=rng.uniform(.89,1.1,(840,540)).astype('float32')
    us=np.arange(Wd,dtype='float32')[None,:]
    for k in range(0,H,128):
        rows=np.arange(k,min(k+128,H),dtype='float32')[:,None]
        normal=np.zeros((len(rows),Wd,3),np.float32)
        for ax,ay in [(.25,.25),(.75,.25),(.25,.75),(.75,.75)]:
            x=(us+ax)*(nu/Wd)
            y=(rows+ay)*(nv/H)
            # 长尺度随铺贴方向起伏，短尺度模拟手工切边不齐。
            t=y+.29*np.sin(x*.081+y*.026)+.081*np.cos(x*.49-y*.063)+.026*np.sin(x*2.11-y*.292)
            r=np.floor(t).astype('int32')
            s=x+rowshift[r]+.35*np.sin(y*.087+x*.034)+.058*np.sin(y*.46+x*.921)
            c=np.floor(s).astype('int32')
            v=t-r.astype('float32')-.5;u=s-c.astype('float32')-.5
            tile_d=chip[r,c]
            dx=np.abs(u);dy=np.abs(v)
            # 倒角的斜率在接缝中心回落，不制造亮白连续网格。
            vx=np.exp(-((dx-.443)/.044)**2)*np.sign(u)
            vy=np.exp(-((dy-.443)/.044)**2)*np.sign(v)
            nx=tilt_u[r,c]+.33*vx*tile_d
            ny=tilt_v[r,c]-.33*vy*tile_d
            inv=1/np.sqrt(1+nx*nx+ny*ny)
            normal[:,:,2]+=nx*inv
            normal[:,:,1]+=ny*inv
            normal[:,:,0]+=inv
        im[k:k+len(rows)]=np.uint8(np.clip((normal*.25+1)*127.5+.5,0,255))
    cv2.imencode('.png',im)[1].tofile(OUT/'smalt_normal.png')


if __name__=='__main__':
    fabricate()
