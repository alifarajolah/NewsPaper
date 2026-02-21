// NewsSphere 3D - Breaking ticker
(function(){
  const bar = document.getElementById('tickerBar');
  if(!bar) return;

  // Only show on pages that opt-in
  const enabled = document.body.classList.contains('has-ticker');
  if(!enabled) return;

  const state = { items: [], lastHash: '' };

  function hashItems(items){
    return (items || []).map(it => `${it.id}:${it.views}`).join('|');
  }

  function render(items){
    if(!items || !items.length){
      bar.classList.add('is-hidden');
      return;
    }
    bar.classList.remove('is-hidden');

    const html = `
      <div class="ticker-inner">
        <div class="ticker-badge">خبر فوری</div>
        <div class="ticker-track" aria-label="Breaking news">
          <div class="ticker-marquee">
            ${items.concat(items).map(it => `
              <a class="ticker-item" href="${it.url}">
                <span class="ticker-cat">${it.cat}</span>
                <span class="ticker-title">${escapeHtml(it.title)}</span>
                <span class="ticker-views">👁 ${it.views}</span>
              </a>
            `).join('')}
          </div>
        </div>
        <button class="ticker-close" title="بستن" aria-label="Close ticker">✕</button>
      </div>
    `;
    bar.innerHTML = html;

    const close = bar.querySelector('.ticker-close');
    if(close){
      close.addEventListener('click', () => {
        bar.classList.add('is-hidden');
        localStorage.setItem('ns_ticker_off','1');
      });
    }
  }

  function escapeHtml(s){
    return String(s || '')
      .replaceAll('&','&amp;')
      .replaceAll('<','&lt;')
      .replaceAll('>','&gt;')
      .replaceAll('"','&quot;')
      .replaceAll("'",'&#039;');
  }

  async function poll(){
    if(localStorage.getItem('ns_ticker_off') === '1'){
      bar.classList.add('is-hidden');
      return;
    }
    try{
      const res = await fetch('/api/ticker/', {headers:{'X-Requested-With':'fetch'}});
      if(!res.ok) throw new Error('bad');
      const data = await res.json();
      const items = data.items || [];
      const h = hashItems(items);
      if(h !== state.lastHash){
        state.lastHash = h;
        state.items = items;
        render(items);
      }
    }catch(e){
      // ignore
    }finally{
      setTimeout(poll, 5000);
    }
  }

  poll();
})();
