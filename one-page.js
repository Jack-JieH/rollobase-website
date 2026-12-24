(() => {
  const show = document.querySelector('.rb-show');
  const nav = document.querySelector('.purchase-nav');
  if (!nav) return;
  const links = nav.querySelectorAll(':scope > a, :scope > .family-nav > a');
  const mobile = document.querySelector('.purchase-mobile');
  const tree = document.querySelector('.family-tree');
  const narrow = matchMedia('(max-width: 760px)');
  if (tree) {
    tree.open = !narrow.matches;
    narrow.addEventListener('change', () => { tree.open = !narrow.matches; });
  }
  for (const menu of document.querySelectorAll('.family-nav')) {
    const button = menu.querySelector('button');
    const popup = menu.querySelector('.family-popup');
    const desktop = nav.contains(menu);
    function expand(open) {
      popup.hidden = !open;
      button.setAttribute('aria-expanded', String(open));
    }
    button.hidden = false;
    button.addEventListener('click', () => expand(popup.hidden));
    if (desktop) {
      menu.addEventListener('pointerenter', e => {
        if (e.pointerType === 'mouse') expand(true);
      });
      menu.addEventListener('pointerleave', () => {
        if (!menu.contains(document.activeElement)) expand(false);
      });
    } else {
      mobile.addEventListener('toggle', () => { if (!mobile.open) expand(false); });
    }
    menu.addEventListener('focusout', e => {
      if (!menu.contains(e.relatedTarget)) expand(false);
    });
    document.addEventListener('pointerdown', e => {
      if (!menu.contains(e.target)) expand(false);
    });
    document.addEventListener('keydown', e => {
      if (e.key !== 'Escape' || popup.hidden) return;
      if (menu.contains(document.activeElement)) button.focus();
      expand(false);
    });
    popup.addEventListener('click', () => expand(false));
  }
  mobile?.querySelector('nav').addEventListener('click', e => {
    if (e.target.closest('a')) mobile.open = false;
  });
  // Keep bookmarks to sections of the former scrolling homepage working.
  function followBookmark() {
    if (!show && !document.querySelector('.roll-index')) return;
    const hash = location.hash.slice(1);
    const index = new Map([['company',1],['featured-materials',1],['materials',2],
      ['select-by-use',2],['product-finder',2],['compare',2],['solutions',3],
      ['news',4],['technology',4],['one-request',5]]).get(hash);
    if (!index || !links[index] || document.getElementById(hash)) return;
    const target = new URL(links[index].href);
    if (target.pathname === location.pathname) return;
    if (index === 2 || index === 5) target.search = location.search;
    if (index === 2) target.hash = 'product-finder';
    if (hash === 'technology') target.hash = 'technology';
    location.replace(target);
  }
  followBookmark();
  window.addEventListener('hashchange', followBookmark);
  if (!show) return;
  const slides = [...show.querySelectorAll('.rb-slide')];
  const controls = show.querySelector('.rb-controls');
  const [previous,next,toggle] = controls.querySelectorAll('button');
  const count = controls.querySelector('span');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let playing = !motion.matches, index = 0, timer, start;
  function schedule() {
    clearInterval(timer);
    if (playing && !document.hidden) timer = setInterval(() => step(1), 6000);
    toggle.textContent = playing ? 'Ⅱ' : '▶';
    toggle.setAttribute('aria-label', playing ? toggle.dataset.pause : toggle.dataset.play);
    count.setAttribute('aria-live', playing ? 'off' : 'polite');
  }
  function step(direction) {
    index = (index + direction + slides.length) % slides.length;
    slides.forEach((slide,i) => {
      slide.inert = i !== index;
      slide.setAttribute('aria-hidden', String(i !== index));
    });
    count.textContent = [index+1,slides.length].map(n => String(n).padStart(2,'0')).join(' / ');
  }
  function manual(delta) {
    playing = false;
    schedule();
    step(delta);
  }
  previous.onclick = () => manual(-1);
  next.onclick = () => manual(1);
  toggle.onclick = () => { playing = !playing; schedule(); };
  show.addEventListener('focusin', e => {
    if (e.target.closest('.rb-slide')) { playing = false; schedule(); }
  });
  show.addEventListener('touchstart', e => { start = e.touches[0]; }, {passive:true});
  show.addEventListener('touchend', e => {
    if (!start) return;
    const dx = start.clientX - e.changedTouches[0].clientX;
    const dy = start.clientY - e.changedTouches[0].clientY;
    if (Math.abs(dx) > Math.max(45,Math.abs(dy)*1.5)) manual(Math.sign(dx));
    start = null;
  }, {passive:true});
  motion.addEventListener('change', () => { playing = !motion.matches; schedule(); });
  document.addEventListener('visibilitychange',schedule);
  controls.hidden = false;
  schedule();
})();
