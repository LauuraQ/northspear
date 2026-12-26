"""Render each city from its own editable file, including shared Rostov snippets."""
from html import escape
from pathlib import Path
import json
from club import CITIES

DATA = Path(__file__).with_name('schedules')
ROSTOV = 'prices.html'
GROUPS = ('ИСБ и СМБ', 'ХЕМА')


def load(city):
    path = DATA / city['schedule']
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if type(data['предварительно']) is not bool:
        raise ValueError(f'{path}: укажите true или false в поле «предварительно»')
    for group in GROUPS:
        for row in data[group]:
            if len(row) != 3 or not all(isinstance(i, str) and i.strip() for i in row):
                raise ValueError(f'{path}: укажите день, время и занятие')
    if not data['цены'] or not all(type(price) is int and price >= 0 for price in data['цены'].values()):
        raise ValueError(f'{path}: стоимость указывается целым числом рублей')
    return data


def money(value):
    return f'{value:,}'.replace(',', ' ') + ' ₽'


def rows(data, group):
    return ''.join('<tr>' + ''.join(f'<td>{escape(value)}</td>' for value in row) +
                   '</tr>' for row in data[group])


def blocks(city):
    data = load(city)
    local = city['page'] == ROSTOV
    warning = ('<p class="notice">Предварительные данные. Расписание и цены взяты из ростовского отделения. '
               'Уточните местные условия перед визитом.</p>' if data['предварительно']
               else '<p>Перед визитом уточните время и адрес тренировок у организаторов.</p>')
    tables = ''
    for group, prefix in zip(GROUPS, ('Северное Копьё · ', 'Саблезубые · ')):
        tables += f"""<h3>{prefix if local else ''}{group}</h3>
        <div class="table-wrap"><table><thead><tr><th>День</th><th>Время</th><th>Направление</th></tr></thead>
        <tbody>{rows(data, group)}</tbody></table></div>"""
    price_cards = ''.join(f"""<div class="card"><span class="num">{'Занятие' if i < 2 else 'Абонемент'}</span>
        <h3>{escape(name)}</h3><div class="price">{money(price)}</div></div>"""
        for i, (name, price) in enumerate(data['цены'].items()))
    note = ('<p class="notice">Взносы за занятия идут на аренду зала. Безлимитный абонемент действует '
            'в обоих объединениях.</p>' if local else '')
    return f"""<section class="section alt schedule" id="schedule"><div class="container">
        <div class="eyebrow">{escape(city['name'])} · местное время</div><h2>Расписание тренировок</h2>
        {warning}<a class="more" href="#fees">Перейти к ценам ↓</a>{tables}
        </div></section><section class="section" id="fees"><div class="container">
        <div class="eyebrow">{escape(city['name'])}</div><h2>Стоимость тренировок</h2>
        {warning if data['предварительно'] else ''}<div class="grid">{price_cards}</div>{note}</div></section>"""


def render(doc, rel, parse):
    for city in CITIES:
        if rel == city['page'] and city.get('schedule'):
            for old in doc.select('main > #fees, main > #schedule'):
                gap = old.next_sibling
                if gap is not None and not getattr(gap, 'name', None) and not gap.strip():
                    gap.extract()
                old.decompose()
            doc.select_one('main > .hero').insert_after(parse(blocks(city)))
    if rel in ('isb.html', 'hema.html', 'smb.html'):
        group = GROUPS[int(rel == 'hema.html')]
        variants = {}
        for city in CITIES:
            data = load(city)
            variants[city['page']] = {'title': group + ' · ' + city['name'], 'rows': data[group],
                                      'preliminary': data['предварительно']}
        section = doc.select_one('main .schedule .container')
        section.h2.string = variants[ROSTOV]['title']
        section.tbody.clear()
        section.tbody.append(parse(rows(load(next(c for c in CITIES if c['page'] == ROSTOV)), group)))
        for node in section.select('[data-timetables], [data-local-note], .timetable-links'):
            node.decompose()
        section.h2.insert_after(parse('<p class="notice" data-local-note hidden>Предварительные данные по образцу ростовского отделения. Уточните время перед визитом.</p>'))
        section.append(parse('<div class="timetable-links"><a href="prices.html#fees" class="more" data-local-fees>Цены в отделении →</a>'
                             '<a href="branches.html" class="more" data-open-cities aria-haspopup="dialog" aria-controls="city-picker">Другой город →</a></div>'))
        payload = doc.new_tag('script', type='application/json', attrs={'data-timetables':''})
        payload.string = json.dumps(variants, ensure_ascii=False).replace('<', r'\u003c')
        section.append(payload)
    for tag in doc.select('[data-rostov-trial]'):
        data = load(next(c for c in CITIES if c['page'] == ROSTOV))
        tag.string = money(data['цены']['Пробная тренировка'])
