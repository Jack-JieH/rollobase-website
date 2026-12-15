(() => {
  const faq = document.querySelector('.guide-faq');
  if (!faq) return;
  const controls = faq.querySelector('.faq-switch');
  const buttons = [...controls.querySelectorAll('button')];
  const groups = buttons.map(button => document.getElementById(button.getAttribute('aria-controls')));
  function show(group) {
    groups.forEach((item, i) => {
      item.hidden = item !== group;
      buttons[i].setAttribute('aria-pressed', String(item === group));
    });
  }
  function reveal() {
    const item = document.getElementById(location.hash.slice(1));
    if (!item || !faq.contains(item)) return;
    const group = item.closest('.faq-group');
    if (!group) return;
    show(group);
    if (item.matches('details')) item.open = true;
    item.scrollIntoView({block:'start'});
  }
  buttons.forEach((button,i) => button.addEventListener('click', () => show(groups[i])));
  show(groups[0]);
  controls.hidden = false;
  faq.classList.add('faq-ready');
  window.addEventListener('hashchange',reveal);
  reveal();
})();
