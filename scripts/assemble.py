"""云端完成后，在解压目录以 python3 assemble.py review 或 python3 assemble.py uhd 合成 60 秒成片。"""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess


def assemble(profile):
    root = Path(__file__).resolve().parent
    frames = root / 'Frames' / profile
    size = (1920,1080) if profile == 'review' else (3840,2160)
    missing = []
    for n in range(1,1441):
        path = frames / f'{n:04}.png'
        if not path.is_file() or path.stat().st_size < 256:
            missing.append(n)
            continue
        with path.open('rb') as f:
            header = f.read(26)
            f.seek(-8,2)
            end = f.read(8)
        if (not header.startswith(b'\x89PNG\r\n\x1a\n') or struct.unpack('>IIBB',header[16:]) != (*size,16,2)
            or end != b'IEND\xaeB\x60\x82'):
            missing.append(n)
    if missing:
        raise SystemExit(f'{len(missing)} 帧缺少或规格错误。前 20 项 {missing[:20]}')
    name = 'Komsomolskaya_Onetake' if profile == 'review' else 'Komsomolskaya_Onetake_UHD'
    target = root / (name+'.mp4')
    temp = root / ('.'+name+'.writing.mp4')
    if target.exists():
        raise SystemExit(f'已有同名成片，请先另存 {target}')
    ffmpeg = ['ffmpeg','-hide_banner','-xerror','-nostdin','-y','-framerate','24','-start_number','1',
              '-i',str(frames/'%04d.png'),'-i',str(root/'Ambience_48k.wav'),'-map','0:v:0','-map','1:a:0',
              '-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p',
              '-c:v','libx264','-preset','slow','-crf','14','-color_range','tv','-colorspace','bt709',
              '-color_trc','bt709','-color_primaries','bt709','-g','48','-c:a','aac','-b:a','320k',
              '-ar','48000','-movflags','+faststart','-metadata','title=Комсомольская · Кольцевая линия',
              '-metadata','comment=Mosaic photography: Nikolai Bulykin (2023), CC BY-SA 4.0. See accompanying credits.',
              '-t','60',str(temp)]
    subprocess.run(ffmpeg,check=True)
    probe = subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(temp)])
    streams = json.loads(probe)['streams']
    video = next(s for s in streams if s['codec_type']=='video')
    audio = next(s for s in streams if s['codec_type']=='audio')
    assert (video['width'],video['height']) == size and int(video['nb_frames'])==1440
    assert video['avg_frame_rate']=='24/1' and abs(float(video['duration'])-60)<.001
    assert abs(float(audio['duration'])-60)<.023 and int(audio['sample_rate'])==48000
    os.replace(temp,target)
    print('完成',target)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile',choices=('review','uhd'))
    assemble(parser.parse_args().profile)
