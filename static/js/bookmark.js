(function(){
  function getCSRF(){
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
  }
  const token = getCSRF();

  async function toggle(id, el){
    const url = `/api/news/${id}/bookmark/`;
    const res = await fetch(url, {
      method: 'POST',
      headers: {
        'X-CSRFToken': token,
        'X-Requested-With': 'fetch'
      }
    });
    if(!res.ok) return null;
    return await res.json();
  }

  // Generic buttons
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-bookmark]');
    if(!btn) return;
    e.preventDefault();

    const id = btn.getAttribute('data-bookmark');
    btn.disabled = true;
    const out = await toggle(id, btn);
    btn.disabled = false;

    if(!out || !out.ok) return;

    const on = out.bookmarked;
    btn.classList.toggle('is-on', on);

    // star icons
    if(btn.classList.contains('bookmark-btn')){
      btn.textContent = on ? '★' : '☆';
    } else if(btn.id === 'bookmarkBtn'){
      btn.textContent = on ? '★ بوکمارک شد' : '☆ بوکمارک';
      btn.setAttribute('data-state', on ? 'on' : 'off');
    }
  });
})();
