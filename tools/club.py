"""Shared club directory and static page components."""
import json
from html import escape
from math import radians, sin, cos
from pathlib import Path

CITIES = json.loads(Path(__file__).with_name('branches.json').read_text(encoding='utf-8-sig'))
BRANCHES = {c['page']: c['name'] for c in CITIES}
DRAFTS = {c['page'] for c in CITIES if c.get('draft', True)}
for key in ('page', 'name', 'schedule'):
    if len({c[key] for c in CITIES}) != len(CITIES):
        raise ValueError(f'В branches.json повторяется значение поля {key}')
CLUB_NAV = (
    ('team.html', 'Команда'),
    ('history.html', 'История клуба'),
    ('awards.html', 'Достижения'),
    ('branches.html', 'Карта отделений'),
    ('index.html#quiz', 'Подбор направления'),
)
PIN = '<svg width="16" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.7"/></svg>'
PEOPLE = {
    'matetskiy.html': ('Константин Матецкий', 'Командир ростовского отделения', 'prices.html'),
    'karayman.html': ('Александр Карайман', 'Тренер норильского отделения', 'norilsk.html'),
}


def city_link(text, classes=''):
    return f'<a class="{classes}" data-open-cities="" href="branches.html" aria-haspopup="dialog" aria-controls="city-picker">{text}</a>'


def position(city):
    # Same conic projection and viewBox as assets/img/branches-map.svg (Natural Earth).
    angle = radians((city['lon'] - 100 + 180) % 360 - 180) * .86
    radius = (90 - city['lat']) * 11.88832625
    x = (527.01722 + radius * sin(angle)) / 9.6
    y = (-16.4463 + radius * cos(angle)) / 5.6
    if not (0 < x < 100 and 0 < y < 100):
        raise ValueError(f"Координаты за границей карты: {city['name']}")
    return x, y


def directory(key, current=''):
    links, markers = [], []
    for c in sorted(CITIES, key=lambda row: row['name']):
        city, region, url = [escape(c[k]) for k in ('name','region','page')]
        x, y = position(c)
        side = ' from-right' if x > 65 else ''
        here = ' aria-current="page"' if current == url else ''
        links.append(f"""<a class="city-row" href="{url}" data-place="{city}" data-region="{region}"{here}>
        <span><strong>{city}</strong><small>{region}</small></span><span aria-hidden="true">→</span></a>""")
        markers.append(f"""<a href="{url}" data-place="{city}" class="map-pin{side}" style="left:{x:.3f}%;top:{y:.3f}%" aria-label="Открыть отделение — {city}"{here}><span>{city}</span></a>""")
    search_panel = f"""<div class="directory-list"><label for="{key}-query">Поиск по городу или региону</label>
        <input type="search" id="{key}-query" placeholder="Введите название" autocomplete="off" aria-controls="{key}-links"/>
        <div class="city-rows" id="{key}-links">{''.join(links)}</div>
        <p class="city-status" role="status"></p>
      </div>"""
    map_panel = f"""<div class="map-column">
        <div class="club-map" role="group" aria-label="Отделения на карте России">{''.join(markers)}</div>
        <div class="map-caption">Метки показывают города. <a href="https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/">Natural Earth ↗</a></div>
      </div>"""
    panels = (map_panel, search_panel) if key == 'popup' else (search_panel, map_panel)
    return '<div class="directory" data-directory="">' + '\n'.join(panels) + '</div>'


def city_dialog(rel):
    more = '' if rel == 'branches.html' else '<a class="more" href="branches.html">Все отделения на карте →</a>'
    return f"""<dialog id="city-picker" aria-labelledby="city-title">
      <div class="picker-inner">
        <div class="picker-top"><h2 id="city-title">Выберите город</h2>
        <button class="picker-close" type="button" aria-label="Закрыть выбор города">×</button></div>
        {directory('popup', rel)}{more}
      </div>
    </dialog>"""


def new_branch(city):
    name = escape(city['name'])
    return f"""<section class="hero"><div class="container">
    <div class="eyebrow">Отделение клуба</div><h1>Северное Копьё · {name}</h1>
    <p class="lead">Посмотрите расписание групп и стоимость первого занятия. Адрес зала и контакты для записи уточняются.</p>
    <div class="actions"><a href="#schedule" class="btn">Расписание ↓</a><a href="#fees" class="btn secondary">Цены ↓</a>
    {city_link('Другой город', 'btn secondary')}</div></div></section>
    <section class="section"><div class="container"><h2>Перед первым визитом</h2>
    <p class="lead">До поездки в зал уточните, в какой группе занимаются новички и какой инвентарь можно взять на месте. Если пока выбираете дисциплину, пройдите <a class="more" href="index.html#quiz">тест по направлениям</a>.</p>
    <a class="more" href="articles/first-training.html">Памятка новичку →</a></div></section>"""
