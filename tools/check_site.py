"""Offline checks for generated pages, links, metadata and article catalogue."""
import json
import re
from urllib.parse import urljoin, urlsplit, unquote
from pages import BRANCHES, CLUB_NAV, PEOPLE, NAV, ROOT, label, pages, read, robots_for, site_url
from timetable import CITIES, GROUPS, load, money
from topics import TOPICS

def check():
    docs = {p.relative_to(ROOT).as_posix(): read(p) for p in pages()}
    titles = set()
    descriptions = set()
    local = 'https://local.invalid/'
    base = site_url()
    errors = []
    links = 0

    def expect(condition, msg):
        if not condition:
            errors.append(f'{rel}: {msg}')

    for rel, doc in docs.items():
        expect(len(doc.select('h1')) == 1, 'один заголовок H1')
        expect(len(doc.select('meta[name="viewport"]')) == 1, 'viewport')
        ids = [tag['id'] for tag in doc.select('[id]')]
        expect(len(ids) == len(set(ids)), 'повторяющийся id')
        title = label(doc.title)
        desc = doc.select_one('meta[name="description"]')['content']
        expect(title and title not in titles, 'пустой или повторяющийся title')
        expect(desc and desc not in descriptions, 'пустой или повторяющийся description')
        titles.add(title)
        descriptions.add(desc)
        robots = doc.select('meta[name="robots"]')
        policy = robots_for(rel)
        expect(len(robots) == 1 and robots[0]['content'] == policy, 'robots')
        menu = [(a['href'], label(a)) for a in doc.select('#site-links > a')]
        expected = list(NAV)
        expected[-2] = (rel + '#fees' if rel in BRANCHES else 'branches.html', 'Цены')
        expect(menu == expected, 'неполное основное меню')
        brand = doc.select('.site-header .brand')
        expect(len(brand) == 1 and label(brand[0]) == 'СЕВЕРНОЕ КОПЬЁ'
               and not brand[0].select('img, svg, br'), 'название клуба в шапке')
        expect(len(doc.select('.site-header .city-trigger')) == 1, 'выбор города в шапке')
        expect(not doc.select('.footer .brand img') and len(doc.select('.footer .brand br')) == 1, 'подпись в подвале')
        if rel in TOPICS:
            expect(len(doc.select('main > .topic-hero + .topic-overview .topic-link')) == 3, 'типовая страница')
            expect(doc.select_one('.topic-hero [href="#guide"]') and doc.select_one('.guide-section#guide'), 'переход к гиду')
        if rel == 'index.html':
            expect(len(doc.select('main #quiz [data-quiz]')) == 1 and
                   len(doc.select('script[src="assets/js/quiz.js"]')) == 1, 'тест на главной')
        expect([(a['href'], label(a)) for a in doc.select('#site-links .club-links a')] == list(CLUB_NAV), 'меню клуба')
        expect(len(doc.select('[data-directory]')) == 1 + (rel == 'branches.html'), 'выбор города')
        expect(doc.select_one('#city-picker .map-column + .directory-list input'), 'карта над поиском в окне выбора города')
        for section in doc.select('.city-rows, .club-map'):
            branches = {a['href']:a['data-place'] for a in section.select('a')}
            expect(branches == BRANCHES, 'ссылки на отделения')
        expect(not doc.select('a[href*="?city="]'), 'параметр города в ссылке')
        scripts = doc.select('script[type="application/ld+json"]')
        expect(len(scripts) == 1, 'JSON-LD')
        data = json.loads(scripts[0].string)
        expect(data['@context'] == 'https://schema.org', 'контекст Schema.org')
        page = data['@graph'][0]
        expect(page['description'] == desc, 'описание в JSON-LD')
        if base:
            canonical = doc.select('link[rel="canonical"]')
            expect(len(canonical) == 1 and canonical[0]['href'] == page['url']
                   and unquote(page['url']) == base + ('' if rel == 'index.html' else rel), 'canonical')
        if rel in BRANCHES:
            expect(page['mainEntity']['areaServed']['name'] == BRANCHES[rel], 'город в JSON-LD')
            data = load(next(c for c in CITIES if c['page'] == rel))
            rows = [[label(td) for td in tr.select('td')] for tr in doc.select('#schedule tbody tr')]
            expect(rows == [row for group in GROUPS for row in data[group]], 'расписание')
            fees = {label(card.h3):label(card.select_one('.price')) for card in doc.select('#fees .card')}
            expect(fees == {k:money(v) for k,v in data['цены'].items()}, 'стоимость')
        if rel in ('hema.html', 'isb.html', 'smb.html'):
            variants = json.loads(doc.select_one('script[data-timetables]').string)
            group = GROUPS[int(rel == 'hema.html')]
            for city in CITIES:
                data = load(city)
                variant = variants[city['page']]
                expect(variant['rows'] == data[group], 'группы и время в ' + city['page'])
                expect(variant['preliminary'] == data['предварительно'], 'статус ' + city['page'])
        if rel in PEOPLE:
            expect(page['@type'] == 'ProfilePage' and page['mainEntity']['name'] == label(doc.h1), 'профиль')
        if rel.startswith(('articles/', 'blog/posts/')):
            expect(page['@type'] == ('Article' if rel.startswith('articles/') else 'BlogPosting'), 'тип публикации')
            expect(page['headline'] == label(doc.h1), 'заголовок JSON-LD')
            expect(page['author'].get('name'), 'автор')
        if rel == 'norilsk.html':
            expect('Иван Иванович' not in scripts[0].string, 'временные имена в JSON-LD')
        if rel == 'faq.html':
            expect(len(page['mainEntity']) == len(doc.select('.faq-item')) > 0, 'FAQ')
        here = urljoin(local, rel)
        if doc.base:
            here = urljoin(here, doc.base['href'])
        for tag in doc.select('a[href], link[href], img[src], script[src]'):
            url = tag.get('href', tag.get('src'))
            full = urlsplit(urljoin(here, url))
            if full.netloc != 'local.invalid':
                continue
            links += 1
            path = unquote(full.path.lstrip('/')) or 'index.html'
            expect((ROOT / path).is_file(), f'файл {path} не найден')
            if full.fragment:
                expect(path in docs and docs[path].find(id=unquote(full.fragment)), f'нет якоря {url}')
    rel = 'articles.html'
    cards = docs[rel].select('#article-grid .article-card')
    articles = {url for url in docs if url.startswith('articles/')}
    expect(len(cards) == len(articles) and {a['href'] for a in cards} == articles, 'состав каталога')
    cats = {b['data-category'] for b in docs[rel].select('#article-filters button')}
    expect(cats == {'Все'} | {label(a.select_one('.article-meta span')) for a in cards}, 'категории')
    for css in (ROOT / 'assets/css').glob('*.css'):
        for url in re.findall(r'url\([\'"]?([^"\')]+)', css.read_text(encoding='utf-8')):
            if not url.startswith(('data:', 'https:')):
                expect((css.parent / url).is_file(), f'{css.name} — файл {url} не найден')
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'Проверено страниц: {len(docs)}, статей: {len(articles)}, внутренних ссылок и ресурсов: {links}. Ошибок нет.')

if __name__ == '__main__':
    check()
