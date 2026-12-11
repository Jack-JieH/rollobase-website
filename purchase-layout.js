const modeButtons = [...document.querySelectorAll('[data-filter-mode]')]
if (modeButtons.length) {
  const form = modeButtons[0].closest('form')
  const url = new URL(location.href)
  const fields = [form.elements.family, form.elements.use]
  function selectMode(mode, resetOther) {
    form.dataset.activeFilter = mode
    for (const field of fields) {
      field.labels[0].hidden = field.name !== mode
      if (resetOther && field.name !== mode && field.value !== 'all') {
        field.value = 'all'
        field.dispatchEvent(new Event('change', { bubbles: true }))
      }
    }
    for (const button of modeButtons) {
      button.setAttribute('aria-pressed', String(button.dataset.filterMode === mode))
    }
  }
  selectMode(url.searchParams.get('use') && url.searchParams.get('use') !== 'all' ? 'use' : 'family', false)
  for (const button of modeButtons) {
    button.addEventListener('click', () => selectMode(button.dataset.filterMode, true))
  }
}

const faces = [...document.querySelectorAll('button[data-bopp-variant]')]
if (faces.length) {
  const summary = document.querySelector('[data-selected-face]')
  const inquiryLinks = [...document.querySelectorAll('main a[href], .contact-sample')].filter(link => {
    return new URL(link.href).searchParams.get('material') === 'bopp'
  })
  const languageLinks = [...document.querySelectorAll('.language-picker a')]
  function selectFace(selection, writeHistory) {
    if (!selection) return
    const value = selection.dataset.boppVariant
    for (const button of faces) {
      button.setAttribute('aria-pressed', String(button === selection))
    }
    summary.textContent = selection.textContent
    document.querySelector('.product-lead').classList.toggle('bopp-variant-white', value === 'white')
    for (const link of [...inquiryLinks, ...languageLinks]) {
      const url = new URL(link.href)
      url.searchParams.set('bopp_face', value)
      link.href = url.href
    }
    if (writeHistory) {
      const url = new URL(location.href)
      url.searchParams.set('bopp_face', value)
      history.replaceState(null, '', url)
    }
  }
  const currentFace = new URL(location.href).searchParams.get('bopp_face')
  selectFace(faces.find(button => button.dataset.boppVariant === currentFace), false)
  for (const button of faces) {
    button.addEventListener('click', () => selectFace(button, true))
  }
}
