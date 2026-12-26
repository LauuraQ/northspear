#!/usr/bin/env python3
"""Запуск: python build_gallery.py (требуется Pillow: pip install pillow)."""
from pathlib import Path
from PIL import Image,ImageOps
import json,re
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'photos';DEST=ROOT/'assets/gallery';DEST.mkdir(parents=True,exist_ok=True)
EXT={'.jpg','.jpeg','.png','.webp','.tif','.tiff'}
def slug(s):
    import hashlib
    return hashlib.sha1(s.encode()).hexdigest()[:12]
def encode(source,target,max_size,quality):
    with Image.open(source) as im:
        im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail(max_size,Image.Resampling.LANCZOS)
        target.parent.mkdir(parents=True,exist_ok=True);im.save(target,'WEBP',quality=quality,method=5)
albums=[];count=0
for album_dir in sorted(d for d in SOURCE.glob('*/*') if d.is_dir()):
    category=album_dir.parent.name;name=album_dir.name.replace('-',' ');photos=[]
    for f in sorted(album_dir.rglob('*')):
        if not f.is_file() or f.suffix.lower() not in EXT:continue
        key=slug(str(f.relative_to(SOURCE)));full=DEST/'full'/f'{key}.webp';thumb=DEST/'thumb'/f'{key}.webp'
        try:encode(f,full,(1920,1920),84);encode(f,thumb,(600,450),76)
        except Exception as e:print('Пропущено:',f,e);continue
        photos.append({'src':full.relative_to(ROOT).as_posix(),'thumb':thumb.relative_to(ROOT).as_posix(),'alt':f'{category} — {name}, Ростов-на-Дону'});count+=1
    if photos:albums.append({'title':name,'category':category,'photos':photos})
(DEST/'manifest.json').write_text(json.dumps(albums,ensure_ascii=False,indent=2),encoding='utf-8')
# При открытии через file:// браузеры могут запрещать чтение соседнего JSON.
(DEST/'manifest.js').write_text('window.northspearAlbums = '+json.dumps(albums)+';\n',encoding='utf-8')
print(f'Готово: {count} фото, {len(albums)} альбомов. Файл: assets/gallery/manifest.json')
