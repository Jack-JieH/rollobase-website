(() => {
  const chooser = document.querySelector('[data-label-selection]');
  if (!chooser) return;

  const choices = [...chooser.querySelectorAll('[data-use-choice]')];
  const groups = [...chooser.querySelectorAll('[data-use-group]')];
  const status = chooser.querySelector('.selection-announcement');
  const request = chooser.querySelector('[data-selection-request]');
  const requestLink = request.querySelector('[data-selection-form]');
  const requestMaterial = request.querySelector('[data-selection-material]');
  let requestTrigger;

  function selectUse(key, announce = true) {
    const active = groups.find(group => group.dataset.useGroup === key);
    choices.forEach(choice => {
      if (choice.dataset.useChoice === key) choice.setAttribute('aria-current', 'true');
      else choice.removeAttribute('aria-current');
    });
    groups.forEach(group => { group.hidden = group !== active; });
    request.hidden = true;
    if (announce) status.textContent = active.querySelector('h3').textContent;
  }

  choices.forEach(choice => {
    choice.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      selectUse(choice.dataset.useChoice);
    });
  });

  chooser.querySelectorAll('[data-selection-compare]').forEach(button => {
    const table = document.getElementById(button.getAttribute('aria-controls'));
    button.hidden = false;
    button.addEventListener('click', () => {
      table.hidden = !table.hidden;
      button.setAttribute('aria-expanded', String(!table.hidden));
      const [expand, close] = button.children;
      expand.hidden = !table.hidden;
      close.hidden = table.hidden;
    });
  });

  chooser.querySelectorAll('.selection-sample').forEach(link => {
    link.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      requestTrigger = link;
      requestMaterial.textContent = link.closest('article').querySelector('[data-selection-name]').textContent;
      requestLink.href = link.href;
      request.hidden = false;
      requestLink.focus({ preventScroll: true });
      request.scrollIntoView({ block: 'nearest' });
    });
  });
  request.querySelector('[data-selection-close]').addEventListener('click', () => {
    request.hidden = true;
    requestTrigger.focus();
  });

  const initial = groups.find(group => '#' + group.id === location.hash) || groups[0];
  selectUse(initial.dataset.useGroup, false);
})();
