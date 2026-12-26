# Import a public VK wall post through the official API (token required).
import argparse, json, os, re, sys, urllib.parse, urllib.request
from pathlib import Path
from html import escape
from datetime import datetime, timezone
from site_tools import ROOT, load, save, slugify, shell, rebuild_blog
from pages import parse, write_page

def api(method,params,token):
    params={**params,'access_token':token,'v':'5.199'}
    url='https://api.vk.com/method/'+method+'?'+urllib.parse.urlencode(params)
    with urllib.request.urlopen(url,timeout=20) as r:result=json.load(r)
    if 'error' in result:raise RuntimeError('VK API: '+result['error'].get('error_msg','неизвестная ошибка'))
    return result['response']
def parse_link(link):
    match=re.search(r'(?:vk\.com|vk\.ru)/(?:wall)(-?\d+)_(\d+)',link)
    if not match:raise ValueError('Ожидается ссылка вида https://vk.com/wall-123_456 или https://vk.ru/wall-123_456')
    return int(match.group(1)),int(match.group(2))
def import_post(link,token):
    owner,postid=parse_link(link);key=f'{owner}_{postid}'
    rows=load()
    if any(row['id']==key for row in rows):raise ValueError('Этот пост уже импортирован')
    response=api('wall.getById',{'posts':key},token)
    posts=response.get('items',[]) if isinstance(response,dict) else response
    if not posts:raise ValueError('Пост не найден или недоступен через VK API')
    post=posts[0];body=post.get('text','').strip();dt=datetime.fromtimestamp(post['date'],timezone.utc).date().isoformat()
    title=next((x.strip(' #–—:') for x in body.splitlines() if x.strip()),'Публикация клуба')[:110]
    excerpt=re.sub(r'\s+',' ',body)[:185] or 'Фотографии и новости клуба.'
    slug=f'vk-{abs(owner)}-{postid}'
    photos=[]
    (ROOT/'assets/img/blog').mkdir(parents=True,exist_ok=True)
    for item in post.get('attachments',[]):
        if item.get('type')!='photo':continue
        sizes=item['photo'].get('sizes',[])
        candidates=[x for x in sizes if x.get('url')]
        if not candidates:continue
        best=max(candidates,key=lambda x:x.get('width',0)*x.get('height',0))
        # VK CDN images; download at import time so site remains fully static
        dest=ROOT/'assets/img/blog'/f'{slug}-{len(photos)+1}.jpg'
        req=urllib.request.Request(best['url'],headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req,timeout=30) as r:
            content=r.read(15_000_001)
            if len(content)>15_000_000:raise ValueError('Слишком большой файл изображения')
            mime=r.headers.get('Content-Type','')
        if 'image/' not in mime:continue
        ext='.png' if 'png' in mime else '.webp' if 'webp' in mime else '.jpg'
        dest=dest.with_suffix(ext);dest.write_bytes(content)
        photos.append('assets/img/blog/'+dest.name)
    paragraphs=''.join(f'<p>{escape(p).replace(chr(10),"<br>")}</p>' for p in re.split(r'\n\s*\n',body) if p.strip())
    gallery=''.join(f'<figure><img src="{escape(p)}" loading="lazy" alt="Фотография из публикации ВКонтакте"><figcaption>Фото из публикации клуба</figcaption></figure>' for p in photos)
    url=f'https://vk.com/wall{key}'
    article=f'''<div class="container blog-post"><nav class="article-breadcrumb"><a href="index.html">Главная</a> / <a href="blog.html">Блог</a> / Публикация</nav><header class="article-header"><div class="eyebrow">Из ВКонтакте · {dt}</div><h1>{escape(title)}</h1></header><article class="article-content">{paragraphs}{gallery}<p class="blog-source"><a class="btn secondary" href="{escape(url)}" target="_blank" rel="noopener noreferrer">Оригинал публикации в VK ↗</a></p><a href="blog.html">← Все записи блога</a></article></div>'''
    out=ROOT/'blog/posts'/f'{slug}.html'
    doc=parse(shell(title,excerpt,article,base='../../'))
    doc.select_one('.article-header .eyebrow').string = 'Из ВКонтакте · '
    stamp = doc.new_tag('time', datetime=dt)
    stamp.string = dt
    doc.select_one('.article-header .eyebrow').append(stamp)
    write_page(out, doc)
    rows.append({'id':key,'date':dt,'title':title,'excerpt':excerpt,'cover':photos[0] if photos else '', 'url':f'blog/posts/{slug}.html'})
    save(rows);rebuild_blog()
    print('Импортировано:',out.relative_to(ROOT),'фото:',len(photos))
if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Импорт публичного поста VK в статический блог')
    parser.add_argument('url',nargs='?',help='Ссылка на пост VK')
    args=parser.parse_args();url=args.url or input('Ссылка на пост VK: ').strip()
    token=os.environ.get('VK_ACCESS_TOKEN','').strip()
    if not token:
        path=ROOT/'vk-token.txt'
        if path.exists():token=path.read_text(encoding='utf-8-sig').strip()
    if not token:sys.exit('Не задан VK_ACCESS_TOKEN или локальный vk-token.txt (не добавляйте токен в Git)')
    try:import_post(url,token)
    except Exception as e:sys.exit('Ошибка импорта: '+str(e))
