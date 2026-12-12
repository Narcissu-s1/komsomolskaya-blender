"""从交付工程出片。需要 Blender 5.3、NVIDIA OptiX、FFmpeg 与 Python 3。
在项目根目录执行 python scripts/export.py，按奇数帧渲染 1080p 12 fps 审片。
执行 python scripts/export.py --uhd，完整渲染 3840×2160、24 fps。使用 8 位 PNG 作视频中间帧。
另加 --odd-only 可先取得同一批原生 4K 奇数帧的 12 fps 版本。之后重跑 --uhd 时只补偶数帧。
渲染被中断时可重复同一指令，程序复用完整的 PNG。本脚本为一镜到底工程使用独立的 Onetake 帧目录。若自行改过工程，请改用新帧目录。
"""
import argparse
import os
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'delivery'
BLENDER=shutil.which('blender') or r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'

def export(uhd,odd_only=False):
    size,fps,count,threshold,shutter=(3840,24,26,.043,.44) if uhd else (1920,12,20,.049,.86)
    folder=ROOT/'renders'/'Onetake_export'/('4K_24fps' if uhd else '1080p_12fps')
    if odd_only:
        fps=12
    label=f'4K_{fps}fps' if uhd else '1080p_12fps'
    folder.mkdir(parents=True,exist_ok=True)
    cache=ROOT/'work/optixcache'
    cache.mkdir(parents=True,exist_ok=True)
    title='Komsomolskaya_Onetake_'+label
    dest=OUT/(title+'.mp4')
    temp=folder/(title+'.mp4')
    step=24//fps
    project=OUT/'Komsomolskaya.blend'
    invocation=[
        BLENDER,'--background','--factory-startup',str(project),'--python-exit-code','1',
        '--python',str(ROOT/'scripts/render.py'),'--','--width',str(size),'--depth','8' if uhd else '16',
        '--samples',str(count),'--threshold',str(threshold),'--motion',str(shutter),
        '--range','1','1440','--step',str(step),'--resume','--output',str(folder)]
    env=dict(os.environ,OPTIX_CACHE_PATH=str(cache),CUDA_CACHE_PATH=str(cache))
    subprocess.run(invocation,cwd=ROOT,env=env,check=True)
    args=['ffmpeg','-loglevel','error','-stats','-nostdin','-y',
          '-f','image2pipe','-framerate',str(fps),'-c:v','png','-i','pipe:0',
          '-i',str(OUT/'Ambience_48k.wav'),'-map','0:v:0','-map','1:a:0',
          '-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p',
          '-c:v','libx264','-preset','slow','-crf','13','-profile:v','high',
          '-level:v','5.1' if uhd else '4.2','-g',str(fps*2),'-color_range','tv',
          '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
          '-c:a','aac','-ar','48000','-b:a','320k','-movflags','+faststart',
          '-metadata','title=Комсомольская · Кольцевая линия',
          '-metadata','comment=Blender reconstruction. Mosaic photos by Nikolai Bulykin, 2023-12-08, CC BY-SA 4.0. See source notes.',
          '-t','60',str(temp)]
    # 用原始 PNG 的字节流供给编码器。空间尺寸不变，不生成中间帧。
    with subprocess.Popen(args,cwd=ROOT,stdin=subprocess.PIPE) as process:
        for index in range(1,1441,step):
            path=folder/f'{index:04d}.png'
            with path.open('rb') as png:
                shutil.copyfileobj(png,process.stdin,256*1024)
        process.stdin.close()
        if process.wait():raise RuntimeError('FFmpeg 编码中断')
    os.replace(temp,dest)
    print('EXPORTED',dest,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--uhd',action='store_true')
    parser.add_argument('--odd-only',action='store_true')
    options=parser.parse_args()
    if options.odd_only and not options.uhd:
        parser.error('--odd-only 仅用于 4K')
    export(options.uhd,options.odd_only)
