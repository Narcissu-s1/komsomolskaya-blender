"""生成跨平台云端目录，不存用户路径或账号信息。"""
import hashlib
from pathlib import Path
import os
from zipfile import ZipFile,ZIP_STORED

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'delivery'
SOURCE=ROOT/'scripts'
FILES={
    'Komsomolskaya.blend': OUT/'Komsomolskaya.blend',
    'Ambience_48k.wav': OUT/'Ambience_48k.wav',
    'cloud.py': SOURCE/'cloud.py',
    'assemble.py': SOURCE/'assemble.py',
    'README.md': SOURCE/'cloud_readme.md',
    'LICENSE': ROOT/'LICENSE',
    'CREDITS.md': ROOT/'CREDITS.md',
}


def build():
    dest=OUT/'云端渲染包.zip'
    stage=dest.with_suffix('.part')
    hashes=[]
    with ZipFile(stage,'w',compression=ZIP_STORED) as archive:
        for key,path in FILES.items():
            with path.open('rb') as f:
                hashes.append(hashlib.file_digest(f,'sha256').hexdigest()+'  '+key)
            archive.write(path,key)
        archive.writestr('SHA256.txt','\n'.join(hashes)+'\n')
    with ZipFile(stage) as archive:
        assert archive.testzip() is None
        for line in hashes:
            digest,key=line.split('  ',1)
            with archive.open(key) as data:
                assert hashlib.file_digest(data,'sha256').hexdigest()==digest
    os.replace(stage,dest)
    print(dest,dest.stat().st_size,hashes[0])


if __name__=='__main__':
    build()
