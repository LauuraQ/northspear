# Local HTML article authoring UI; trusted HTML input only.
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from html import escape
from bs4 import BeautifulSoup
from site_tools import ROOT, slugify, shell
from pages import write_page, update_catalog
from datetime import date
import shutil
import uuid

def create_article(title,description,category,raw,*,slug=None,update=True):
    title=title.strip();description=description.strip();category=category.strip() or 'Статьи'
    if not title or not raw.strip():raise ValueError('Нужны заголовок и HTML-текст')
    if category.casefold()=='все':raise ValueError('Выберите конкретную категорию статьи')
    soup=BeautifulSoup(raw,'html.parser')
    for x in soup(['script','style','iframe','form','object','embed']):x.decompose()
    for x in soup.find_all(True):
        for key in list(x.attrs):
            if key.lower().startswith('on') or key in ('style','srcdoc'):del x[key]
        if x.name=='a' and x.get('href','').lower().startswith(('javascript:','data:')):del x['href']
    # allow headings, paragraphs, lists, figures, images, quotes and simple tables
    allowed={'h2','h3','h4','p','ul','ol','li','strong','em','b','i','a','figure','figcaption','img','blockquote','table','thead','tbody','tr','td','th','hr','br'}
    for x in list(soup.find_all(True)):
        if x.name not in allowed:x.unwrap()
    if not soup.get_text(strip=True):raise ValueError('В статье нет текста')
    if not description:
        description = (soup.find('p') or soup).get_text(' ', strip=True)[:155] or title
    slug = slugify(slug or title)
    for i,h in enumerate(soup.find_all('h2'),1):
        h['id']='section-'+str(i)
    toc=''.join(f'<li><a href="articles/{slug}.html#section-{i}">{escape(h.get_text(" ",strip=True))}</a></li>' for i,h in enumerate(soup.find_all('h2'),1))
    if toc:toc='<nav class="article-toc" aria-label="Оглавление"><strong>В статье</strong><ol>'+toc+'</ol></nav>'
    for fig in soup.find_all('figure'):fig['class']='article-figure'
    for quote in soup.find_all('blockquote'):quote['class']='article-quote'
    dest=ROOT/'articles'/f'{slug}.html'
    today = date.today().isoformat()
    if dest.exists():raise FileExistsError('Статья уже существует: '+dest.name)
    body=f'''<div class="container"><nav class="article-breadcrumb"><a href="index.html">Главная</a> / <a href="articles.html">Статьи</a> / {escape(category)}</nav><header class="article-header"><div class="eyebrow">{escape(category)}</div><h1>{escape(title)}</h1><time datetime="{today}">{today}</time><p class="lead">{escape(description)}</p></header><div class="article-layout"><article class="article-content">{toc}{soup.decode_contents()}<div class="article-bottom"><a class="btn secondary" href="articles.html">← Все статьи</a></div></article></div></div>'''
    doc = BeautifulSoup(shell(title,description,body,base='../'),'html.parser')
    write_page(dest, doc)
    if update:
        update_catalog()
    return dest

def app():
    win=tk.Tk();win.title('Северное Копьё — редактор статей');win.geometry('960x760')
    fields={}
    for name,label in [('title','Заголовок статьи'),('description','Краткое описание'),('category','Категория')]:
        ttk.Label(win,text=label).pack(anchor='w',padx=15,pady=(10,2))
        ent=ttk.Entry(win);ent.pack(fill='x',padx=15);fields[name]=ent
    fields['category'].insert(0,'Новичкам')
    ttk.Label(win,text='HTML-содержимое (h2, p, ul, figure, img, blockquote, таблицы и т. д.)').pack(anchor='w',padx=15,pady=(14,4))
    editor=tk.Text(win,wrap='word',undo=True);editor.pack(fill='both',expand=True,padx=15)
    editor.insert('1.0','<h2>Первый раздел</h2>\n<p>Текст раздела...</p>\n<h2>Второй раздел</h2>\n<p>Продолжение...</p>')
    def insert_photos():
        paths=filedialog.askopenfilenames(parent=win,title='Выберите фотографии',filetypes=[('Изображения','*.jpg *.jpeg *.png *.webp *.gif'),('Все файлы','*.*')])
        if not paths:return
        directory=ROOT/'assets'/'img'/'articles';directory.mkdir(parents=True,exist_ok=True)
        blocks=[]
        for src in paths:
            source=Path(src)
            if source.suffix.lower() not in {'.jpg','.jpeg','.png','.webp','.gif'}:
                continue
            filename='article-'+uuid.uuid4().hex[:12]+source.suffix.lower()
            shutil.copy2(source,directory/filename)
            blocks.append(f'<figure><img src="assets/img/articles/{filename}" alt="" loading="lazy"><figcaption>Подпись к фотографии</figcaption></figure>')
        if blocks:
            editor.insert('insert','\n'+'\n'.join(blocks)+'\n')
            editor.focus_set()
            messagebox.showinfo('Фотографии добавлены',f'Добавлено: {len(blocks)}. Изображения скопированы в assets/img/articles/.\nУкажите подписи и alt-текст перед публикацией.')
    ttk.Button(win,text='Добавить фотографии из проводника',command=insert_photos).pack(pady=(8,0))
    def save():
        try:
            dest=create_article(fields['title'].get(),fields['description'].get(),fields['category'].get(),editor.get('1.0','end'))
            messagebox.showinfo('Готово','Создан файл: '+str(dest.relative_to(ROOT))+'\nКарточка добавлена в articles.html. Обновите sitemap перед публикацией.')
        except Exception as e:messagebox.showerror('Ошибка',str(e))
    ttk.Button(win,text='Создать HTML-статью и карточку',command=save).pack(pady=15)
    win.mainloop()
if __name__=='__main__':app()
