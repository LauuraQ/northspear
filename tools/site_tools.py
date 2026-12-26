from pathlib import Path
from html import escape
from pages import parse, write_page
import json, re
ROOT=Path(__file__).resolve().parent.parent
DB=ROOT/'blog/posts.json'
def slugify(text):
    translit=str.maketrans({'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ё':'e','ж':'zh','з':'z','и':'i','й':'y','к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r','с':'s','т':'t','у':'u','ф':'f','х':'h','ц':'ts','ч':'ch','ш':'sh','щ':'sch','ъ':'','ы':'y','ь':'','э':'e','ю':'yu','я':'ya'})
    s=text.lower().translate(translit)
    return re.sub(r'-+','-',re.sub(r'[^a-z0-9]+','-',s)).strip('-')[:70] or 'post'
def load(): return json.loads(DB.read_text(encoding='utf-8')) if DB.exists() else []
def save(rows): DB.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def shell(title,desc,body,base='../',css='assets/css/articles.css'):
    return f'''<!doctype html><html lang="ru"><head><meta charset="utf-8"><base href="{escape(base)}"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#0c0c0d"><title>{escape(title)} | Северное Копьё</title><meta name="description" content="{escape(desc[:160],quote=True)}"><link rel="stylesheet" href="assets/css/style.css"><link rel="stylesheet" href="{css}"><link rel="stylesheet" href="assets/css/blog.css"><script defer src="assets/js/main.js"></script></head><body><div id="header"></div><main id="main">{body}</main><div id="footer"></div></body></html>'''
def card(row):
    cover=f'<img src="{escape(row["cover"],quote=True)}" alt="" loading="lazy">' if row.get('cover') else '<span class="blog-empty-cover">Северное Копьё · Блог</span>'
    return f'''<a class="blog-card" href="{escape(row['url'],quote=True)}"><div class="blog-cover">{cover}</div><div class="blog-card-body"><span class="blog-date">{escape(row['date'])}</span><h2>{escape(row['title'])}</h2><p>{escape(row['excerpt'])}</p><span class="article-card-more">Читать →</span></div></a>'''
def rebuild_blog():
    rows=sorted(load(),key=lambda r:(r['date'],r['id']),reverse=True)
    pages=[rows[i:i+9] for i in range(0,len(rows),9)] or [[]]
    (ROOT/'blog/page').mkdir(parents=True,exist_ok=True)
    for old in (ROOT/'blog/page').glob('*.html'):
        if old.stem.isdigit() and int(old.stem)>len(pages):old.unlink()
    for idx,items in enumerate(pages,1):
        pag=''.join(f'<strong aria-current="page">{n}</strong>' if n==idx else f'<a href="{("blog.html" if n==1 else "blog/page/"+str(n)+".html")}">{n}</a>' for n in range(1,len(pages)+1))
        if idx<len(pages):pag+=f'<a href="blog/page/{idx+1}.html">Смотреть ещё →</a>'
        body=f'''<section class="section"><div class="container"><nav class="article-breadcrumb"><a href="index.html">Главная</a> / Блог</nav><header class="blog-head"><div class="eyebrow">Дневник клуба</div><h1>Блог «Северного Копья»</h1><p class="lead">Новости, фотографии и заметки о тренировках и жизни исторического движения.</p></header><div class="blog-grid">{''.join(map(card,items)) if items else '<p>Пока здесь нет записей. Загляните в <a href="articles.html">библиотеку клуба</a>.</p>'}</div><nav class="blog-pagination" aria-label="Страницы блога">{pag}</nav></div></section>'''
        target=ROOT/'blog.html' if idx==1 else ROOT/f'blog/page/{idx}.html'
        suffix = f' — страница {idx}' if idx > 1 else ''
        write_page(target, parse(shell('Блог'+suffix, 'Заметки участников, рассказы о тренировках и события клуба «Северное Копьё».'+suffix,body,base='./' if idx==1 else '../../')))
    print('Страницы блога обновлены:',len(pages),'страниц,',len(rows),'публикаций')
if __name__=='__main__':rebuild_blog()
