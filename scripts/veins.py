"""按站名墙和柱身样片的纹理方向，在米制尺度生成浅色变质石材与矿脉。"""
from pathlib import Path
import numpy as np
import cv2

OUT=Path(__file__).resolve().parents[1]/'assets/stone'
N=2048
rng=np.random.default_rng(1949)

def field(n,m=None):
    base=rng.normal(size=(n,m or n)).astype('f')
    return cv2.resize(base,(N,N),interpolation=cv2.INTER_CUBIC)

def warped(x,y,n,m):
    seed=rng.standard_normal((n,m),dtype='f')
    return cv2.remap(seed, m*(x%1),n*(y%1),cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)

def make(sample):
    # 约 2.3 米见方。多次弯折的层理被第二组矿脉斜切。
    y,x=np.mgrid[0:N,0:N].astype('f')/N
    theta=(.16,1.67,-.31,1.02)[sample]
    u=x*np.cos(theta).astype('f')-y*np.sin(theta).astype('f')
    v=x*np.sin(theta).astype('f')+y*np.cos(theta).astype('f')
    distortion=field(5)*.018+field(11)*.008+field(32)*.0021+field(105)*.00093+field(650)*.00022
    v+=distortion*(1.36 if sample>1 else .59)
    u+=field(6)*.013+field(27)*.002
    fine=warped(u,v,390,60)*.71+warped(u,v,670,235)*.37+field(205)*.32
    body=warped(u,v,11,6)*.84+warped(u,v,27,6)*.46+warped(u,v,64,13)*.33+warped(u,v,136,33)*.29
    pale=warped(u,v,12,9)*.39+warped(u,v,21,8)*.31+field(9)*.39
    low=field(7)*.62+field(35)*.24+field(113)*.085+field(390)*.045
    grain=rng.standard_normal((N,N),dtype='f')
    # 铁锰浸染沿裂隙不连续分布。带状矿物边缘保留少量浅色钙质细线。
    stain=np.clip((1.3*body+.36*fine+.41*low+.087*grain)-1.22,0,2.3)
    crack=np.sin(21*v+1.87*low+warped(u,v,27,6)*.17+.37*body)+.021*fine
    rim=np.exp(-np.abs(crack)*38)*np.clip(1.3+pale+.9*body,0,1.5)
    vein=np.exp(-np.abs(crack+.07)*22)*np.clip(.51+pale+.68*body,0,1.7)
    chips=np.clip(1.65*field(165,197)+field(427)+.25*grain-3.61,0,1)
    growth=(np.tanh(.8*body)*6+fine*2.7+grain*3.2+low*4+rim*19-23*vein-9*chips)
    intensity=(.42,.55,.81,.70)[sample]
    base=[187,179,160] if sample!=1 else [183,182,172]
    def component(k):
        return (base[k]+growth+pale*(5,3,1)[k]-intensity*stain*(12,19,24)[k]).clip(0,255).astype(np.uint8)
    bgr=cv2.merge([component(2),component(1),component(0)])
    wear=(59+1.48*stain+5.22*grain+4.5*fine+5.9*vein+7.8*low+7*chips+field(43)*4).clip(0,255).astype('uint8')
    for tail,buf in [('Color',bgr),('Roughness',wear)]:
        cv2.imencode('.jpg',buf,[cv2.IMWRITE_JPEG_QUALITY,95])[1].tofile(OUT/f'Seamed{sample}_2K-JPG_{tail}.jpg')

if __name__=='__main__':
    for sample in range(4):make(sample)
