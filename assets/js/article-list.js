// Каталог и оглавление остаются доступны без JavaScript.
(() => {
  const input = document.querySelector('#article-search');
  const filters = document.querySelector('#article-filters');
  const cards = [...document.querySelectorAll('#article-grid .article-card')];
  const count = document.querySelector('#search-count');
  const normalize = s => s.toLocaleLowerCase('ru').replace(/ё/g,'е').replace(/hema/g,'хема').trim();
  let category = 'Все';
  function render() {
    const terms = normalize(input.value).split(/\s+/);
    let n = 0;
    for (const card of cards) {
      const cat = card.querySelector('.article-meta span').textContent;
      const text = normalize(card.textContent);
      card.hidden = !(category === 'Все' || cat === category) || !terms.every(q => text.includes(q));
      if (!card.hidden) n++;
    }
    count.textContent = n ? 'Статей найдено — ' + n + ' из ' + cards.length : 'Ничего не найдено. Измените запрос или выберите «Все».';
  }
  input.addEventListener('input', render);
  filters.addEventListener('click', event => {
    const selected = event.target.closest('[data-category]');
    if (!selected) return;
    category = selected.dataset.category;
    filters.querySelectorAll('button').forEach(b => {
      b.classList.toggle('active', b === selected);
      b.setAttribute('aria-pressed', String(b === selected));
    });
    render();
  });
  window.addEventListener('pageshow', render);
  render();
})();
