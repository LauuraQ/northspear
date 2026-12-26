// Все отделения ведут в одни и те же разделы сайта.
(() => {
  const nav = document.querySelector('.nav-links');
  const toggle = document.querySelector('.menu-toggle');
  function menu(open) {
    nav.classList.toggle('open', open);
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', open ? 'Закрыть меню' : 'Открыть меню');
  }
  const drops = [...document.querySelectorAll('.drop')];
  function closeOther(except) {
    drops.forEach(d => { if (d !== except) d.open = false; });
  }
  toggle.addEventListener('click', () => menu(!nav.classList.contains('open')));
  document.addEventListener('click', e => {
    closeOther(e.target.closest('a') ? null : e.target.closest('.drop'));
    if (!e.target.closest('.menu-toggle,.nav-links') || e.target.closest('a')) menu(false);
  });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    const opened = drops.find(d => d.open);
    if (opened) {
      opened.open = false;
      opened.querySelector('summary').focus();
    } else if (nav.classList.contains('open')) {
      menu(false);
      toggle.focus();
    }
  });
  document.addEventListener('focusin', e => {
    closeOther(e.target.closest('.drop'));
    if (!e.target.closest('.site-header')) menu(false);
  });
  const picker = document.getElementById('city-picker');
  const cityRows = [...picker.querySelectorAll('.city-row')];
  const current = cityRows.find(row => row.hasAttribute('aria-current'));
  const initialCity = current?.dataset.place || 'Выбрать город';
  const feesLink = nav.querySelector('[data-go="fees"]');
  const timetable = document.querySelector('[data-timetables]');
  const schedules = timetable && JSON.parse(timetable.textContent);
  const cityKey = 'northspear.branch';
  function displayCity() {
    let selected = current;
    try {
      if (current) sessionStorage.setItem(cityKey, current.dataset.place);
      else selected = cityRows.find(row => row.dataset.place === sessionStorage.getItem(cityKey));
    } catch { /* Навигация работает и без хранилища. */ }
    const name = selected?.dataset.place;
    const href = selected?.getAttribute('href').split('#')[0];
    document.querySelectorAll('.city-trigger span').forEach(el => { el.textContent = name || initialCity; });
    document.querySelectorAll('[data-place]').forEach(el => el.classList.toggle('selected-place', el.dataset.place === name));
    if (feesLink) {
      feesLink.toggleAttribute('data-open-cities', !href);
      feesLink.setAttribute('href', href ? href + '#fees' : 'branches.html');
    }
    document.querySelectorAll('[data-local-visit]').forEach(link => {
      link.setAttribute('href', href ? href + '#schedule' : 'branches.html');
      link.toggleAttribute('data-open-cities', !href);
      if (href) {
        link.removeAttribute('aria-haspopup');
        link.removeAttribute('aria-controls');
      } else {
        link.setAttribute('aria-haspopup', 'dialog');
        link.setAttribute('aria-controls', 'city-picker');
      }
      link.textContent = name ? 'Расписание · ' + name : 'Отделения и запись';
    });
    if (!schedules) return;
    const path = href || 'prices.html';
    const variant = schedules[path];
    const section = timetable.closest('.schedule');
    section.querySelector('h2').textContent = variant.title;
    section.querySelector('.table-wrap').setAttribute('aria-label', variant.title);
    section.querySelector('[data-local-note]').hidden = !variant.preliminary;
    section.querySelector('[data-local-fees]').setAttribute('href', path + '#fees');
    const body = section.querySelector('tbody');
    body.replaceChildren();
    variant.rows.forEach(values => {
      const row = body.insertRow();
      values.forEach(value => { row.insertCell().textContent = value; });
    });
  }
  displayCity();
  window.addEventListener('pageshow', event => { if (event.persisted) displayCity(); });
  const normalize = value => value.toLowerCase().replace(/ё/g, 'е').replace(/[\s\-–—]+/g, '');
  document.querySelectorAll('[data-directory]').forEach(directory => {
    const search = directory.querySelector('input');
    const status = directory.querySelector('.city-status');
    const rows = [...directory.querySelectorAll('.city-row')];
    const pins = [...directory.querySelectorAll('.map-pin')];
    const pairs = rows.map(row => [row, pins.find(pin => pin.dataset.place === row.dataset.place)]);
    function filter() {
      const term = normalize(search.value);
      const exact = rows.find(row => normalize(row.dataset.place) === term);
      let count = 0;
      pairs.forEach(([row, pin]) => {
        const match = exact ? row === exact : [row.dataset.place, row.dataset.region].some(s => normalize(s).includes(term));
        row.hidden = pin.hidden = !match;
        if (match) count++;
      });
      status.textContent = !term ? '' : count ? 'Найдено отделений — ' + count : 'Совпадений нет. Попробуйте другой город или регион.';
      directory.querySelector('.city-rows').scrollTop = 0;
    }
    pairs.forEach(pair => pair.forEach(item => {
      const highlight = () => pair.forEach(el => el.classList.toggle('highlight', pair.some(a => a.matches(':focus-visible,:hover'))));
      ['focus', 'blur', 'mouseenter', 'mouseleave'].forEach(type => item.addEventListener(type, highlight));
      if (picker.contains(item)) {
        item.addEventListener('click', e => {
          if (!e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey) picker.close();
        });
      }
    }));
    search.addEventListener('input', filter);
    search.addEventListener('keydown', e => {
      if (e.key !== 'Enter' || e.isComposing) return;
      const visible = rows.filter(row => !row.hidden);
      if (visible.length === 1) visible[0].click();
      else if (visible.length) visible[0].focus();
    });
    filter();
  });
  if (picker && typeof picker.showModal === 'function') {
    let opener;
    const search = picker.querySelector('input');
    const close = picker.querySelector('.picker-close');
    document.addEventListener('click', e => {
      const link = e.target.closest('[data-open-cities]');
      if (!link || e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey || e.button) return;
      e.preventDefault();
      opener = link.getClientRects().length ? link : toggle;
      search.value = '';
      search.dispatchEvent(new Event('input'));
      picker.querySelectorAll('[data-place]').forEach(item => {
        item.hash = link.dataset.go === 'fees' ? 'fees' : '';
        item.classList.remove('highlight');
      });
      picker.showModal();
      picker.scrollTop = 0;
      document.body.classList.add('picking-city');
      if (matchMedia('(pointer:fine)').matches) search.focus({preventScroll:true});
    });
    close.addEventListener('click', () => picker.close());
    picker.addEventListener('click', e => { if (e.target === picker) picker.close(); });
    picker.addEventListener('close', () => {
      document.body.classList.remove('picking-city');
      opener?.focus({preventScroll:true});
    });
  }
  document.querySelectorAll('[data-video]').forEach(button => {
    button.addEventListener('click', () => {
      const frame = document.createElement('iframe');
      frame.src = button.dataset.video + '&autoplay=1';
      frame.allow = 'autoplay; encrypted-media; fullscreen; picture-in-picture';
      frame.allowFullscreen = true;
      frame.title = 'Видео Северного Копья во ВКонтакте';
      button.replaceWith(frame);
      frame.focus();
    });
  });
})();

// Галерея читает автоматически сформированный manifest.json.
async function galleryAlbums() {
  if (location.protocol === 'file:') {
    return new Promise(resolve => {
      const script = document.createElement('script');
      script.src = 'assets/gallery/manifest.js';
      script.onload = () => resolve(window.northspearAlbums || []);
      script.onerror = () => resolve([]);
      document.head.append(script);
    });
  }
  try {
    const response = await fetch('assets/gallery/manifest.json');
    if (response.ok) return await response.json();
  } catch { /* Пустая галерея и скрытые ленты при недоступном манифесте. */ }
  return [];
}
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
document.querySelectorAll('[data-gallery]').forEach(async root=>{
 const albums=await galleryAlbums();
 if (!albums.length) {
   root.innerHTML='<p class="gallery-empty">Пока в галерее нет альбомов. <a href="https://vk.ru/northspear">Смотреть публикации клуба в VK ↗</a></p>';
   return;
 }
 const categories=[...new Set(albums.map(a=>a.category).filter(Boolean))];let current='all';
 root.innerHTML='<div class="filters"><button class="filter active" data-filter="all">Все альбомы</button>'+categories.map(c=>'<button class="filter" data-filter="'+esc(c)+'">'+esc(c)+'</button>').join('')+'</div><div class="gallery" id="gallery-items"></div><dialog class="photo-dialog"><button class="dialog-close" aria-label="Закрыть">×</button><img class="dialog-image" alt=""><p class="dialog-title"></p><div class="dialog-nav"><button data-step="-1">← Назад</button><button data-step="1">Вперёд →</button></div></dialog>';
 const grid=root.querySelector('#gallery-items'),dialog=root.querySelector('dialog');let visible=[],idx=0;
 function render(){visible=albums.filter(a=>current==='all'||a.category===current).flatMap(a=>a.photos.map(ph=>({...ph,album:a.title,category:a.category})));grid.innerHTML=visible.length?visible.map((ph,i)=>'<button class="gallery-item" data-index="'+i+'"><img loading="lazy" decoding="async" src="'+esc(ph.thumb)+'" alt="'+esc(ph.alt||ph.album)+'"><div class="gallery-caption"><small>'+esc(ph.category)+'</small><strong>'+esc(ph.album)+'</strong></div></button>').join(''):'<p class="gallery-empty">В этом альбоме ещё нет снимков.</p>'}
 function show(i){idx=(i+visible.length)%visible.length;const ph=visible[idx];dialog.querySelector('img').src=ph.src;dialog.querySelector('img').alt=ph.alt||ph.album;dialog.querySelector('.dialog-title').textContent=ph.album+' · '+(idx+1)+' / '+visible.length; if(!dialog.open)dialog.showModal()}
 root.querySelector('.filters').addEventListener('click',e=>{const b=e.target.closest('[data-filter]');if(!b)return;current=b.dataset.filter;root.querySelectorAll('.filter').forEach(x=>x.classList.toggle('active',x===b));render()});grid.addEventListener('click',e=>{const b=e.target.closest('[data-index]');if(b)show(Number(b.dataset.index))});dialog.querySelector('.dialog-close').addEventListener('click',()=>dialog.close());dialog.querySelector('.dialog-nav').addEventListener('click',e=>{const b=e.target.closest('[data-step]');if(b)show(idx+Number(b.dataset.step))});dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});render();
});

// Shared, progressive photo sliders for six editorial pages.
// Album manifest is generated by build_gallery.py; no manual HTML updates needed.
const sliderCategories={index:null,hema:['ХЕМА'],isb:['ИСБ'],smb:['СМБ'],reconstruction:['Реконструкция'],maneuvers:['Манёвры','Маневры']};
document.querySelectorAll('[data-photo-slider]').forEach(async root=>{
 const slug=root.dataset.photoSlider;
 const albums=await galleryAlbums();
 const categories=sliderCategories[slug];
 const photos=albums.filter(a=>!categories||categories.includes(a.category)).flatMap(a=>a.photos.map(photo=>({...photo,album:a.title}))).slice(0,32);
 if(!photos.length)return;
 root.closest('.section-slider').hidden=false;
 root.innerHTML='<div class="slider-controls"><button type="button" class="slider-prev" aria-label="Предыдущие фотографии">←</button><button type="button" class="slider-next" aria-label="Следующие фотографии">→</button></div><div class="slider-track" tabindex="0" aria-label="Лента фотографий">'+photos.map(photo=>'<a class="slider-photo" href="gallery.html" aria-label="Открыть галерею: '+esc(photo.album)+'"><img src="'+esc(photo.thumb)+'" alt="'+esc(photo.alt||photo.album)+'" loading="lazy" decoding="async"><span>'+esc(photo.album)+'</span></a>').join('')+'</div>';
 const track=root.querySelector('.slider-track');
 root.querySelector('.slider-prev').addEventListener('click',()=>track.scrollBy({left:-Math.max(280,track.clientWidth*.75),behavior:'smooth'}));
 root.querySelector('.slider-next').addEventListener('click',()=>track.scrollBy({left:Math.max(280,track.clientWidth*.75),behavior:'smooth'}));
});

