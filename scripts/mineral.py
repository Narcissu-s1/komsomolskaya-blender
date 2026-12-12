"""合成花岗岩矿物斑晶、磨耗和清洁反光分布。运行 python scripts/mineral.py 。"""
import cv2
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'assets'/'stone'
rng=np.random.default_rng(19520130)
N=3072

def noise(scale,stretch=1):
    x=rng.standard_normal((int(scale),max(int(scale*stretch),2)),dtype='f')
    return cv2.resize(x,(N,N),interpolation=cv2.INTER_CUBIC)

def save(name,a):
    cv2.imencode('.png',np.clip(a,0,255).astype('uint8'),[cv2.IMWRITE_PNG_COMPRESSION,4])[1].tofile(root/(name+'.png'))

def grains():
    # 一张约 2.4 米见方。色阶表达长石、云母及石英颗粒。
    large=noise(175,.85)*.78+noise(334)*.4+noise(719)*.3+noise(1244)*.15
    inclusions=noise(520)+.65*noise(1270)+.36*large
    mica=np.minimum((inclusions-.85)*1.7,1).clip(0)
    feld=np.clip((-inclusions-.55)*1.2,0,.95)
    mineral=(np.tanh(1.6*large)*11+noise(30)*3+noise(85)*2+noise(9)*2+noise(N)*8)
    color=np.stack([105+mineral,81+mineral*.94,71+mineral*.89],axis=2)
    color+=np.stack([6*large,-4*large,-6*large],axis=2)
    color+=feld[:,:,None]*np.array([39,41,43],dtype='f')
    color-=mica[:,:,None]*np.array([58,46,40],dtype='f')
    save('Kuznechnoye',color[:,:,::-1])
    polish=114+noise(8)*11+noise(32)*10+noise(110)*7+noise(405)*9+mica*22+feld*8+noise(82,.18)*4
    # 随机的洗地机弧痕和鞋底短划痕削弱均匀镜面。
    for k in range(360):
        x,y=rng.integers(N,size=2).tolist()
        r=int(rng.integers(100,380)); a=int(rng.integers(360))
        for s in range(5):
            rad=r+int(rng.integers(-10,11))
            cv2.ellipse(polish,(x,y),(rad,rad),0,a,a+int(rng.integers(4,53)),int(rng.integers(130,178)),1)
    save('Polish',polish)
    save('Grain',129+9*mineral/12+15*inclusions-18*mica+noise(30)*7+noise(320)*5)
if __name__=='__main__':
    grains()
