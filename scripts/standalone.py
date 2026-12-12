from pathlib import Path
from hashlib import sha256
import csv
import bpy

root=Path.cwd()
rows=[]
for image in bpy.data.images:
    if image.source!='FILE' or not image.users:continue
    raw=image.packed_file
    assert raw
    assert image.size[0]>0 and image.size[1]>0
    original=Path(bpy.path.abspath(image.filepath))
    rows.append([image.name,'图片',*image.size,raw.size,sha256(raw.data).hexdigest(),original.is_file()])
    assert image.pixels[0]>=0
for sound in bpy.data.sounds:
    raw=sound.packed_file
    assert raw
    rows.append([sound.name,'环境声','','',raw.size,sha256(raw.data).hexdigest(),Path(bpy.path.abspath(sound.filepath)).is_file()])
assets={}
for folder in [root/'assets',root/'delivery']:
    for path in folder.rglob('*') if folder.name=='assets' else folder.iterdir():
        if path.is_file() and path.suffix.lower() in ('.jpeg','.jpg','.png','.wav'):
            assets[sha256(path.read_bytes()).hexdigest()]=str(path.relative_to(root))
for entry in rows:
    assert entry[5] in assets,entry
    entry.append(assets[entry[5]])
print('DECODED',len(rows),'external existing?',sum(row[-2] for row in rows),'unpacked',len(bpy.data.libraries))
dst=root/'delivery/Checks'
dst.mkdir(exist_ok=True)
with (dst/'资源校验.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['资源名','类型','宽','高','字节','SHA256','副本能找到原相对路径','来源文件'])
    w.writerows(rows)
print('VERIFIED',sum(row[4] for row in rows),'source bytes')
