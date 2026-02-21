(function(){
  const root = document.body;

  function setThemeColor(theme){
    const meta = document.querySelector('meta[name="theme-color"]');
    if(!meta) return;
    meta.setAttribute('content', theme === 'light' ? '#f6f8ff' : '#0b1020');
  }

  function applyTheme(theme){
    root.classList.remove('theme-dark','theme-light');
    if(theme === 'light') root.classList.add('theme-light');
    else root.classList.add('theme-dark');
    setThemeColor(theme);
  }

  const savedTheme = localStorage.getItem('ns_theme') || 'dark';
  applyTheme(savedTheme);

  const themeToggle = document.getElementById('themeToggle');
  if(themeToggle){
    const iconEl = themeToggle.querySelector('.icon');
    const syncIcon = () => {
      const theme = localStorage.getItem('ns_theme') || 'dark';
      if(iconEl) iconEl.textContent = theme === 'dark' ? '☾' : '☀';
    };
    syncIcon();
    themeToggle.addEventListener('click', () => {
      const now = (localStorage.getItem('ns_theme') || 'dark') === 'dark' ? 'light' : 'dark';
      localStorage.setItem('ns_theme', now);
      applyTheme(now);
      syncIcon();
    });
  }

  function applyMode(key, cls, btnId, onIcon, offIcon){
    const btn = document.getElementById(btnId);
    const saved = localStorage.getItem(key) === '1';
    if(saved) root.classList.add(cls);

    const sync = () => {
      if(!btn) return;
      const iconEl = btn.querySelector('.icon');
      const isOn = root.classList.contains(cls);
      btn.classList.toggle('is-on', isOn);
      if(iconEl) iconEl.textContent = isOn ? onIcon : offIcon;
    };

    if(btn){
      sync();
      btn.addEventListener('click', () => {
        root.classList.toggle(cls);
        localStorage.setItem(key, root.classList.contains(cls) ? '1' : '0');
        sync();
        window.dispatchEvent(new CustomEvent('ns-mode-change', {detail:{mode:cls, enabled:root.classList.contains(cls)}}));
      });
    }
  }

  // 🔥 Hype mode (more intense animations)
  applyMode('ns_hype', 'hype', 'hypeToggle', '🔥', '🔥');

  // 🎯 Focus mode (reduces FX / more readable)
  applyMode('ns_focus', 'focus', 'focusToggle', '🎯', '🎯');

  // Active state for mobile nav
  function markActiveNav(){
    const path = location.pathname || '/';
    document.querySelectorAll('.mnav-link, .nav-link').forEach(a => {
      try{
        const href = a.getAttribute('href') || '';
        const isActive = href && (href === path || (href !== '/' && path.startsWith(href)));
        a.classList.toggle('is-active', isActive);
      }catch(e){}
    });
  }
  markActiveNav();

  // Subtle tilt for cards on desktop
  function enableTilt(selector){
    const els = document.querySelectorAll(selector);
    els.forEach(el => {
      let raf = null;
      el.addEventListener('mousemove', (e) => {
        if(window.matchMedia('(max-width: 820px)').matches) return;
        const r = el.getBoundingClientRect();
        const px = (e.clientX - r.left) / r.width;
        const py = (e.clientY - r.top) / r.height;
        const rx = (py - 0.5) * -10;
        const ry = (px - 0.5) * 12;
        if(raf) cancelAnimationFrame(raf);
        raf = requestAnimationFrame(() => {
          el.style.transform = `rotateX(${rx}deg) rotateY(${ry}deg) translateY(-2px)`;
        });
      });
      el.addEventListener('mouseleave', () => {
        el.style.transform = '';
      });
    });
  }
  enableTilt('.news-card');
  enableTilt('.feature-card');
})();