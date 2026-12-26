"""Common static navigation, catalogue and metadata. Also run after hand edits."""
import json
import math
import re
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
BRAND = 'Северное Копьё'
INDEXABLE = False
from club import BRANCHES, DRAFTS, CLUB_NAV, PIN, PEOPLE, CITIES, city_link, city_dialog, directory, new_branch
import timetable
import topics
NAV = (
    ('index.html', 'Главная'), ('hema.html', 'ХЕМА'), ('isb.html', 'ИСБ'),
    ('smb.html', 'СМБ'), ('reconstruction.html', 'Реконструкция'),
    ('maneuvers.html', 'Манёвры'), ('gallery.html', 'Галерея'),
    ('articles.html', 'Статьи'), ('blog.html', 'Блог'),
    ('glossary.html', 'Словарь'), ('prices.html', 'Цены'), ('faq.html', 'FAQ'),
)


def robots_for(rel):
    if not INDEXABLE:
        return 'noindex, nofollow'
    return 'noindex, follow' if rel in DRAFTS else 'index, follow'


def site_url():
    path = ROOT / 'site-url.txt'
    if not path.exists():
        return ''
    base = path.read_text(encoding='utf-8-sig').strip().rstrip('/')
    parts = urlsplit(base)
    if (parts.scheme != 'https' or not parts.hostname or parts.username or parts.query
            or parts.fragment or any(c.isspace() for c in base)
            or any(x in parts.hostname for x in ('example.', 'your-domain', 'localhost'))):
        raise ValueError('Укажите HTTPS-адрес сайта без параметров в site-url.txt')
    return base + '/'


def pages():
    for folder in ('', 'articles', 'blog/posts', 'blog/page'):
        yield from sorted((ROOT / folder).glob('*.html'))


def parse(markup):
    return BeautifulSoup(markup, 'html.parser')


def read(path):
    return parse(path.read_text(encoding='utf-8'))


def label(tag):
    return ' '.join(tag.get_text(' ', strip=True).split())


def header_footer(rel):
    def link(url, name):
        here = ' aria-current="page"' if rel == url else ''
        return f'<a href="{url}"{here}>{name}</a>'

    club_menu = ''.join(link(url, name) for url, name in CLUB_NAV)
    club = f'<details class="drop club-links"><summary>Клуб</summary><div class="dropdown">{club_menu}</div></details>'
    links = [link(url, name) for url, name in NAV]
    price_target = rel + '#fees' if rel in BRANCHES else 'branches.html'
    links[-2] = (link(price_target, 'Цены') if rel in BRANCHES else
                 '<a data-open-cities="" data-go="fees" href="branches.html">Цены</a>')
    menu = links[0] + club + ''.join(links[1:])
    trigger = city_link(PIN + '<span>' + escape(BRANCHES.get(rel, 'Выбрать город')) + '</span>', 'city-trigger')
    head = f"""
    <a class="skip" href="{rel}#main">К содержанию</a>
    <header class="site-header">
      <div class="container nav">
        <div class="wordmark">
          <a class="brand" href="index.html">СЕВЕРНОЕ <span>КОПЬЁ</span></a>
          {trigger}
        </div>
        <button class="menu-toggle" type="button" aria-label="Открыть меню" aria-controls="site-links" aria-expanded="false"><span></span></button>
        <nav class="nav-links" id="site-links" aria-label="Основное меню">{menu}</nav>
      </div>
    </header>"""
    foot = f"""
    <footer class="footer"><div class="container footer-inner">
      <div><a class="brand" href="index.html"><span>Северное<br/>Копьё</span></a>
      <p>Клуб исторического фехтования</p>{city_link('Выбрать город →','more')}</div>
      <div><strong>О клубе</strong>{club_menu}</div>
      <div><strong>Библиотека</strong><a href="articles.html">Статьи</a><a href="glossary.html">Словарь</a><a href="blog.html">Блог</a><a href="faq.html">Частые вопросы</a></div>
      <div><strong>Ростов-на-Дону</strong><a href="https://vk.ru/northspear">Северное Копьё · VK ↗</a>
      <a href="https://vk.ru/sablezubyye">Саблезубые · VK ↗</a>
      <a href="matetskiy.html">Константин Матецкий →</a></div>
    </div></footer>{city_dialog(rel)}"""
    return head, foot


def reading_time(soup):
    content = soup.select_one('.article-content')
    words = sum(len(label(p).split()) for p in content.select('p, li, td')
                if not p.find_parent('nav') and not p.find_parent(class_='article-related'))
    return f'{max(1, math.ceil(words / 180))} мин чтения'


def category(soup):
    return label(soup.select_one('.article-header .eyebrow')).split('·')[0].strip()


def article_card(path):
    doc = read(path)
    title = escape(label(doc.h1))
    desc = escape(label(doc.select_one('.article-header .lead')))
    photo = doc.select_one('article img[src]:not(.article-photo), .article-header img[src]')
    cover = f'<img loading="lazy" class="article-photo" src="{escape(photo["src"])}" alt=""/>' if photo else ''
    return f"""<a class="article-card" href="articles/{path.name}">{cover}<div class="article-card-body">
    <div class="article-meta"><span>{escape(category(doc))}</span><span>{reading_time(doc)}</span></div>
    <h2>{title}</h2><p>{desc}</p><span class="article-card-more">Читать статью →</span></div></a>"""


def update_catalog():
    path = ROOT / 'articles.html'
    doc = read(path)
    grid = doc.select_one('#article-grid')
    files = {p.name: p for p in (ROOT / 'articles').glob('*.html')}
    order = [Path(a['href']).name for a in grid.select('a.article-card')]
    new = sorted(files.keys() - set(order), reverse=True)
    grid.clear()
    filters = doc.select_one('#article-filters')
    filters.clear()
    cats = ['Все']
    for name in dict.fromkeys(new + order):
        if name in files:
            card = parse(article_card(files[name]))
            cats.append(label(card.select_one('.article-meta span')))
            grid.append(card)
    for i, cat in enumerate(dict.fromkeys(cats)):
        button = doc.new_tag('button', type='button')
        button['class'] = 'article-filter' if i else 'article-filter active'
        button['data-category'] = button.string = cat
        button['aria-pressed'] = 'false' if i else 'true'
        filters.append(button)
    write_page(path, doc)


def metadata(doc, rel):
    title = label(doc.title)
    desc = doc.select_one('meta[name="description"]')['content']
    headline = label(doc.h1)
    base = site_url()
    url = base + ('' if rel == 'index.html' else quote(rel))
    article = rel.startswith('articles/')
    post = rel.startswith('blog/posts/')
    reading = article or post
    listing = rel in ('articles.html', 'blog.html', 'glossary.html', 'gallery.html') or rel.startswith('blog/page/')
    page_type = 'CollectionPage' if listing else 'WebPage'
    org = {'@type': 'SportsOrganization', 'name': BRAND}
    if base:
        org['url'] = base
    if rel == 'faq.html':
        page_type = 'FAQPage'
    elif article:
        page_type = 'Article'
    elif post:
        page_type = 'BlogPosting'
    page = {'@type': page_type, 'name': headline, 'description': desc, 'inLanguage': 'ru-RU', 'publisher': org}
    if base:
        page['url'] = url
    image = 'assets/img/club-banner.png'
    if reading:
        page.update({'headline': headline, 'author': org})
        if article:
            page['articleSection'] = category(doc)
        if base:
            page['mainEntityOfPage'] = {'@type': 'WebPage', '@id': url}
        if doc.select_one('.article-header time[datetime]'):
            page['datePublished'] = doc.select_one('.article-header time')['datetime']
        photo = doc.select_one('.article-content img[src]:not(.article-photo), .article-header img[src]')
        if photo and photo['src'].startswith('assets/'):
            image = photo['src']
            if base:
                page['image'] = base + quote(image)
    if rel == 'articles.html':
        cards = doc.select('#article-grid a.article-card')
        items = [{'@type': 'ListItem', 'position': n, 'name': label(a.h2),
                  **({'url': base+a['href']} if base else {})} for n, a in enumerate(cards, 1)]
        page['mainEntity'] = {'@type': 'ItemList', 'numberOfItems': len(items), 'itemListElement': items}
    if rel == 'faq.html':
        page['mainEntity'] = [{'@type': 'Question', 'name': label(item.summary),
            'acceptedAnswer': {'@type': 'Answer', 'text': label(item.p)}} for item in doc.select('.faq-item')]
    if rel == 'index.html':
        page['about'] = {**org, 'areaServed': [
            {'@type': 'City', 'name': city} for city in BRANCHES.values()]}
        page['hasPart'] = {'@type':'Quiz', 'name':'Подбор направления', 'inLanguage':'ru-RU',
                           **({'url':base+'index.html#quiz'} if base else {})}
    elif rel in BRANCHES:
        city = BRANCHES[rel]
        branch = {'@type': 'SportsOrganization', 'name': BRAND + ' — ' + city,
                  'areaServed': {'@type': 'City', 'name': city}, 'parentOrganization': org}
        if base:
            branch['url'] = url
        if rel == 'prices.html':
            branch['member'] = {'@type': 'Person', 'name': 'Константин Матецкий',
                                'jobTitle': 'Командир ростовского отделения'}
        page['mainEntity'] = branch
    if rel in PEOPLE:
        person, role, location = PEOPLE[rel]
        page['@type'] = 'ProfilePage'
        page['mainEntity'] = {'@type': 'Person', 'name': person, 'jobTitle': role,
                              'memberOf': {'@type':'SportsOrganization','name':BRAND+' — '+BRANCHES[location]}}
        if portrait := doc.select_one('.bio-top .portrait'):
            image = portrait['src']
            if base:
                page['mainEntity']['image'] = base + image
    if rel in ('team.html','branches.html','awards.html'):
        page['@type'] = 'CollectionPage'
    if rel == 'branches.html':
        page['mainEntity'] = {'@type':'ItemList','itemListElement': [
            {'@type':'ListItem','position':i,'name':name, **({'url':base+path} if base else {})}
            for i,(path,name) in enumerate(sorted(BRANCHES.items(), key=lambda branch: branch[1]),1)]}
    if rel == 'history.html':
        page['@type'] = 'AboutPage'
        page['about'] = org
    guide = doc.select_one('.guide-title')
    if guide:
        page['hasPart'] = {'@type': 'Article', 'headline': label(guide),
                           'author': org, 'inLanguage': 'ru-RU',
                           'articleSection': [label(h) for h in doc.select('.seo-chapter h2')]}
    graph = [page]
    if base and reading:
        crumbs = [('Главная', ''), ('Статьи', 'articles.html') if article else ('Блог', 'blog.html'), (headline, rel)]
        graph.append({'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': n, 'name': name, 'item': base + quote(path)}
            for n, (name, path) in enumerate(crumbs, 1)]})
    data = json.dumps({'@context': 'https://schema.org', '@graph': graph}, indent=2, ensure_ascii=False)
    for old in doc.head.select('meta[name="robots"], meta[property^="og:"], meta[name^="twitter:"], link[rel="canonical"], link[rel="icon"], script[type="application/ld+json"]'):
        old.decompose()
    def meta(key, value):
        attr = 'property' if key.startswith('og:') else 'name'
        doc.head.append(doc.new_tag('meta', attrs={attr:key, 'content':value}))
    meta('robots', robots_for(rel))
    meta('og:locale', 'ru_RU')
    meta('og:site_name', BRAND)
    meta('og:type', 'article' if reading else 'website')
    meta('og:title', title)
    meta('og:description', desc)
    meta('twitter:card', 'summary_large_image' if base else 'summary')
    if base:
        doc.head.append(doc.new_tag('link', rel='canonical', href=url))
        meta('og:url', url)
        meta('og:image', base + quote(image))
    doc.head.append(doc.new_tag('link', rel='icon', href='assets/img/mark.svg', type='image/svg+xml'))
    script = doc.new_tag('script', type='application/ld+json')
    script.string = data.replace('<', r'\u003c')
    doc.head.append(script)


def optional_photos(path, doc):
    """Add pre-named WebP files only when available on disk."""
    for node in doc.select('[data-optional-photo]'):
        node.decompose()
    slots = []
    if doc.select_one('.guide-body'):
        for n, section in enumerate((2, 5, 8, 11), 1):
            slots.append((f'#guide-{section}', f'editorial/{path.stem}-{n}'))
    originals = {'first-training': ('first-training', ['before','technique','gear']),
                 'hema-isb-smb': ('directions', ['hema','isb','choice'])}
    if path.stem in originals:
        key, sections = originals[path.stem]
        slots.append(('.article-header', f'articles/{key}-cover'))
        slots.extend((f'#{section}', f'articles/{key}-{i:02}') for i, section in enumerate(sections, 1))
    for selector, stem in slots:
        src = f'assets/img/{stem}.webp'
        if (ROOT / src).is_file() and (anchor := doc.select_one(selector)):
            figure = parse(f'<figure data-optional-photo=""><img src="{src}" alt="" loading="lazy"/></figure>')
            if selector == '.article-header':
                anchor.append(figure)
            else:
                anchor.insert_after(figure)


def write_page(path, doc):
    rel = path.relative_to(ROOT).as_posix()
    doc.html.attrs.pop('data-city', None)
    doc.html.attrs.pop('data-shared', None)
    doc.main['id'] = 'main'
    if not doc.head.select_one('link[href="assets/css/club.css"]'):
        doc.head.append(doc.new_tag('link', rel='stylesheet', href='assets/css/club.css'))
    for target in doc.select('[data-branch-directory]'):
        target.clear()
        target.append(parse(directory('directory')))
    topics.render(doc, rel, parse)
    timetable.render(doc, rel, parse)
    for faq in doc.select('[data-faq]'):
        questions = json.loads((ROOT / 'tools/faq.json').read_text(encoding='utf-8'))
        faq.clear()
        for q, a in questions[:4] if faq['data-faq'] == 'short' else questions:
            a = a.replace('{cities}', ', '.join(BRANCHES.values()))
            faq.append(parse(f'<details class="faq-item"><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'))
    head, foot = header_footer(rel)
    for selector, html in (('#header',head), ('#footer',foot)):
        target = doc.select_one(selector)
        target.clear()
        target.append(parse(html))
    for table in doc.select('table'):
        if table.find('th') and label(table.find('th')) == 'День':
            table.find_parent('section')['class'] = ['section', 'alt', 'schedule']
        if not table.find_parent(class_='table-wrap'):
            table.wrap(doc.new_tag('div', attrs={'class': 'table-wrap'}))
        table.parent['tabindex'] = '0'
        table.parent['role'] = 'region'
        caption = table.find('caption') or table.find_previous(['h2','h3'])
        table.parent['aria-label'] = label(caption) if caption else 'Таблица'
    optional_photos(path, doc)
    if rel.startswith('articles/'):
        doc.select_one('.article-header .eyebrow').string = category(doc) + ' · ' + reading_time(doc)
        stamp = doc.select_one('.article-header time[datetime]')
        if stamp:
            months = 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()
            day = date.fromisoformat(stamp['datetime'][:10])
            stamp.string = f'{day.day} {months[day.month - 1]} {day.year}'
    metadata(doc, rel)
    for el in list(doc.head.contents):
        if not getattr(el, 'name') and not el.strip():
            el.extract()
    for tag in doc.head.find_all(recursive=False):
        tag.insert_before('\n')
    doc.head.append('\n')
    output = str(doc).strip() + '\n'
    output = re.sub(r'(?<=</section>)(?=<section)', '\n', output)
    if not path.exists() or path.read_text(encoding='utf-8') != output:
        path.write_text(output, encoding='utf-8')


def refresh():
    for city in CITIES:
        path = ROOT / city['page']
        if not path.exists():
            from site_tools import shell
            body = new_branch(city)
            title = 'Историческое фехтование · ' + city['name']
            desc = 'Отделение «Северного Копья» · ' + city['name'] + '. Расписание, цены и информация для новичков.'
            write_page(path, parse(shell(title, desc, body, base='./').replace('<base href="./">', '')))
    for path in pages():
        if path.name != 'articles.html':
            write_page(path, read(path))
    update_catalog()


if __name__ == '__main__':
    refresh()
    print('Готово. Страниц:', len(list(pages())))
