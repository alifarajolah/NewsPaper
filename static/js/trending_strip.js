// Trending strip for the feed (compact cards)
(function(){
  const el = document.getElementById('trendingStrip');
  if(!el) return;

  function escapeHtml(s){
    return String(s || '')
      .replaceAll('&','&amp;')
      .replaceAll('<','&lt;')
      .replaceAll('>','&gt;')
      .replaceAll('"','&quot;')
      .replaceAll("'",'&#039;');
  }

  function render(items){
    if(!items || !items.length){
      el.innerHTML = '<span class="muted">ترندی یافت نشد.</span>';
      return;
    }
    el.innerHTML = items.map(it => `
      <a class="trend-pill" href="${it.url}">
        <span class="trend-cat">${escapeHtml(it.cat)}</span>
        <span class="trend-title">${escapeHtml(it.title)}</span>
        <span class="trend-score">▲ ${it.score}</span>
      </a>
    `).join('');
  }

  async function poll(){
    try{
      const res = await fetch('/api/trending/', {headers:{'X-Requested-With':'fetch'}});
      if(!res.ok) throw new Error('bad');
      const data = await res.json();
      render(data.items || []);
    }catch(e){
      // ignore
    }finally{
      setTimeout(poll, 7000);
    }
  }
  poll();
})();
