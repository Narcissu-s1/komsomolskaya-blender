"""共青团站闭站声景。全部由噪声、分音及延迟生成，未使用采样录音。
运行 python scripts/acoustics.py。输出 48 kHz 双声道 24 位 PCM。
"""
from pathlib import Path
import wave
import subprocess
import re
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

ROOT=Path(__file__).resolve().parents[1]
rng=np.random.default_rng(19520130)
FS=48000
DURATION=60
N=FS*DURATION
t=np.arange(N,dtype='f')/FS

def filter_band(s,lo,hi):
    filt=butter(3,(lo,hi),fs=FS,btype='bandpass',output='sos').astype('f')
    return sosfilt(filt,s.astype('f')).astype('f')

def band(lo,hi,n=N):
    y=filter_band(rng.standard_normal(n,dtype='f'),lo,hi)
    return y/np.sqrt(np.mean(y*y))

def drift(sec):
    from scipy.interpolate import CubicSpline
    knots=np.arange(-2*sec,DURATION+3*sec,sec)
    return CubicSpline(knots,rng.standard_normal(len(knots)))(t).astype('f')

def motor(f,variation=0):
    phase=np.cumsum((f+variation)*np.full(N,2*np.pi/FS),dtype=np.float64)
    return np.sin(rng.uniform(-np.pi,np.pi)+phase).astype('f')

def window(start,peak,end):
    idx=np.where(t<peak,(t-start)/(peak-start),(end-t)/(end-peak))
    return .5-.5*np.cos(np.pi*np.clip(idx,0,1))

def room(channel):
    # 早期反射按站台宽度、柱距、拱顶高度选择传播路程。
    # 后段分频衰减。低频的混响比语音频段多保留约 1 秒。
    n=int(FS*3.75)
    ir=np.zeros(n,dtype='f')
    ray_meters=[(3.28,.13),(5.65,-.21),(8.67,.19),(11.55,.14),(15.2,-.12),(19.52,.114),(26.62,.1),(32.12,-.077),(40.02,.065)]
    for i,(d,gain) in enumerate(ray_meters):
        delay=(d+channel*float(rng.uniform(-.38,.38)))/343
        ir[round(delay*FS)]=gain
    seconds=np.arange(n,dtype='f')/FS
    tail=np.zeros(n,dtype='f')
    for lo,hi,decay,gain in [(44,195,3.58,.44),(178,1600,2.66,.83),(1350,8500,1.78,.52)]:
        tail+=gain*band(lo,hi,n)*np.exp(-6.908*seconds/decay)
    tail*=np.clip((seconds-.017)/.046,0,1)
    return ir+.52*tail/np.linalg.norm(tail)

def make_audio():
    # 斜道进入大厅时，主风机和中央厅之间的石墙遮蔽逐渐减少。
    fan=drift(2.2)
    vents=(.276*band(47,183)+.191*band(168,441)+.096*band(440,1270)+.043*band(1250,4000)+.02*band(3560,7600))
    vents*=1+.058*fan+.146*window(3,12,20)+.092*window(29,39,56)
    rotor=motor(48.75,.061*fan)*.089+motor(97.5,.12*fan)*.057+motor(146.25,.182*fan)*.041
    hum=(motor(100,.008*drift(4))*.056+motor(200,.014*drift(3))*.027
            +.019*motor(299.96,.018*drift(4))+.012*motor(419.5,.31*drift(1.8)))
    machinery=(.152*band(100,296)+.064*band(460,834)+.026*band(1320,2130))
    machinery+=(.063*motor(74.29,.11*drift(.79))+.036*motor(223,.28*drift(.86)))
    machinery*=.089+window(15,20,27)*.5+window(32,40,46)*.73+window(50,58,69)*.41

    # 远处的轮轨低鸣，在站台镜头中偏到近轨一侧。无列车驶入画面。
    ramp=window(10,30,49)**1.3
    shade=window(18,32,44)
    train=(.48*band(35,103)+.30*band(85,196)+.136*band(200,540)+.049*band(487,1345))
    train*=.87+.085*drift(.72)+.044*drift(.215)
    drift_speed=2.61*window(8,27,45)+.1*drift(.8)-.24*(t-31)
    train+=.087*motor(73,drift_speed)+.034*motor(184,drift_speed*2.5)
    train+=.024*motor(351.8,drift_speed*4.8+drift(.38))*shade
    train+=.043*band(615,729)*shade+.037*band(920,1380)*shade
    # 远处接缝的成组脉冲，先低通，再交给大厅的反射场。
    joint=np.zeros(N,dtype='f')
    s=17.
    while s<43:
        for offset,level in [(0,.45),(.211,.28),(.887,.42),(1.09,.29)]:
            a=int((s+offset)*FS);j=min(N-a,int(.49*FS))
            h=np.arange(j,dtype='f')/FS
            joint[a:a+j]+=level*band(49,416,j)*np.exp(-h*17)*np.clip(h*200,0,1)
        s+=float(rng.uniform(1.52,1.64))
    train=(train+.36*joint)*ramp
    ambience=vents+rotor+hum
    dry=(ambience+machinery+train)
    channels=[]
    for ear in [-1,1]:
        base=.87*ambience+.49*band(72,404)*.17+.031*band(370,1560)+.022*band(1530,6100)
        early=fftconvolve(dry,room(ear))[:N]
        channel=base+(.86-.155*ear)*machinery+(.844+ear*.213)*np.roll(train,6-6*ear)+.715*early
        channels.append(filter_band(channel,28,10400))
    fade=np.sin(np.clip(t/.52,0,1)*np.pi/2)**2*np.sin(np.clip((60-t)/1.22,0,1)*np.pi/2)**2
    return np.stack(channels,axis=-1)*fade[:,None]

def save(buf):
    (ROOT/'work').mkdir(exist_ok=True)
    (ROOT/'delivery').mkdir(exist_ok=True)
    preview=ROOT/'work/acoustic_mix.wav'
    wavfile.write(preview,FS,buf.astype('f'))
    stats=subprocess.run(['ffmpeg','-hide_banner','-i',str(preview),'-filter:a','ebur128=peak=true','-f','null','-'],capture_output=True).stderr.decode('utf8','replace')
    integrated=float(re.findall(r'I:\s*(-?[.\d]+) LUFS',stats)[-1])
    gain=min(.76/np.max(np.abs(buf)),10**((-27.2-integrated)/20))
    audio=buf*gain
    data=np.rint(audio*(2**23-1)+rng.triangular(-1,0,1,size=audio.shape)).astype('<i4')
    with wave.open(str(ROOT/'delivery/Ambience_48k.wav'),'wb') as output:
        output.setnchannels(2);output.setframerate(FS);output.setsampwidth(3)
        output.writeframes(data.view(np.uint8).reshape(-1,4)[:,:3].tobytes())
    print('48 kHz / 24 bit', len(audio),round(integrated+20*np.log10(gain),2),'LUFS')

if __name__=='__main__':
    save(make_audio())
