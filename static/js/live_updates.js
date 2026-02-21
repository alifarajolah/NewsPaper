(function(){
  const interval = window.NS_POLL_INTERVAL || 3000;
  const sections = document.querySelectorAll('.cat-section');
  if(!sections.length) return;

  function latestUpdatedAt(){
    let latest = null;
    document.querySelectorAll('[data-updated-at]').forEach(el => {
      const v = el.getAttribute('data-updated-at');
      if(!v) return;
      const d = new Date(v);
      if(!isFinite(d)) return;
      if(!latest || d > latest) latest = d;
    });
    return latest ? latest.toISOString() : '';
  }

  function getView(el){
    const vEl = el.querySelector('.view-count');
    if(!vEl) return 0;
    const n = parseInt(vEl.textContent.replace(/,/g,''), 10);
    return Number.isFinite(n) ? n : 0;
  }

  function setView(el, value){
    const vEl = el.querySelector('.view-count');
    if(!vEl) return;
    const prev = getView(el);
    vEl.textContent = String(value);
    if(value !== prev){
      vEl.classList.add('bump');
      setTimeout(()=> vEl.classList.remove('bump'), 380);
    }
  }

  function setTitle(el, title){
    const tEl = el.querySelector('.news-card__title');
    if(!tEl) return;
    if(tEl.textContent.trim() !== title.trim()){
      tEl.classList.add('fade');
      setTimeout(()=>{
        tEl.textContent = title;
        tEl.classList.remove('fade');
      }, 120);
    }
  }

  function reorderCategory(catCode){
    const sec = document.querySelector(`.cat-section[data-cat="${catCode}"]`);
    if(!sec) return;
    const row = sec.querySelector('.card-row');
    if(!row) return;
    const cards = Array.from(row.querySelectorAll('.news-card'));
    cards.sort((a,b) => getView(b) - getView(a));
    // DOM reorder
    const frag = document.createDocumentFragment();
    cards.forEach(c => frag.appendChild(c));
    row.appendChild(frag);
  }

  async function poll(){
    const since = latestUpdatedAt();
    const url = since ? `/api/feed/updates/?since=${encodeURIComponent(since)}` : '/api/feed/updates/';
    try{
      const res = await fetch(url, {headers: {'X-Requested-With':'fetch'}});
      if(!res.ok) throw new Error('bad response');
      const data = await res.json();

      const touchedCats = new Set();
      (data.items || []).forEach(it => {
        const card = document.querySelector(`.news-card[data-news-id="${it.id}"]`);
        if(card){
          setTitle(card, it.title);
          setView(card, it.view_counter);
          card.setAttribute('data-updated-at', it.updated_at);
          touchedCats.add(it.category);
        }
      });

      touchedCats.forEach(code => reorderCategory(code));
    }catch(e){
      // silent
    }finally{
      setTimeout(poll, interval);
    }
  }

  // small animation class for view count
  const style = document.createElement('style');
  style.textContent = `
    .view-count.bump{ display:inline-block; transform: translateY(-1px) scale(1.08); transition: .18s ease; }
    .news-card__title.fade{ opacity:.55; transition: opacity .18s ease; }
  `;
  document.head.appendChild(style);

  setTimeout(poll, interval);
})();
