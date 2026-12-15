(() => {
  const section = document.getElementById('one-request');
  const form = section.querySelector('#inquiry');
  const title = section.querySelector('#one-request-title');
  const presetFields = ['mode', 'material', 'option', 'bopp_face', 'bopp_surface'];

  document.querySelector('.one-page-header')?.addEventListener('click', event => {
    const menu = event.currentTarget.querySelector('.purchase-mobile');
    if (menu && event.target.closest('nav a, a.brand')) menu.open = false;
  });

  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const link = event.target.closest('a[href]');
    if (!link) return;
    const target = new URL(link.href);
    const dockSample = link.classList.contains('contact-sample') && link.getAttribute('href') === '#one-request';
    if (!dockSample && (target.origin !== location.origin || target.pathname !== section.dataset.requestPath)) return;
    event.preventDefault();
    if (!dockSample && target.searchParams.has('material')) {
      for (const key of presetFields) {
        const field = form.elements[key];
        if (!field) continue;
        const wanted = target.searchParams.get(key) ?? '';
        if ([...field.options].some(option => option.value === wanted)) field.value = wanted;
      }
    } else if (dockSample || target.searchParams.has('mode')) {
      const mode = dockSample ? 'sample' : target.searchParams.get('mode');
      if ([...form.elements.mode.options].some(option => option.value === mode)) form.elements.mode.value = mode;
    }
    form.dispatchEvent(new Event('change', { bubbles: true }));
    if (location.hash !== '#one-request') location.hash = 'one-request';
    section.scrollIntoView({ block: 'start' });
    title.focus({ preventScroll: true });
  });
})();
