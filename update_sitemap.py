from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import quote
import html, sys
root=Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'tools'))
from pages import DRAFTS, refresh, site_url, pages
base=site_url()
if not base:
 print('Укажите HTTPS-адрес сайта в site-url.txt');sys.exit(1)
refresh()
files=[p for p in pages() if p.relative_to(root).as_posix() not in DRAFTS]
rows=[]
for p in files:
 rel=p.relative_to(root).as_posix()
 loc=base+('' if rel=='index.html' else quote(rel,safe='/'))
 date=datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).strftime('%Y-%m-%d')
 rows.append(f'  <url><loc>{html.escape(loc)}</loc><lastmod>{date}</lastmod></url>')
xml='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+'\n'.join(rows)+'\n</urlset>\n'
(root/'sitemap.xml').write_text(xml,encoding='utf-8')
print(f'Готово: sitemap.xml, {len(rows)} страниц')
