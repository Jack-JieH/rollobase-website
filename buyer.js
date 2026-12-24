const searchBox = document.querySelector('#lookup')
if (searchBox) {
  const cards = [...document.querySelectorAll('[data-search]')]
  const normalize = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
  searchBox.addEventListener('input', () => {
    const terms = normalize(searchBox.value.trim()).split(/\s+/)
    for (const card of cards) {
      const content = normalize(card.textContent + ' ' + card.dataset.search)
      card.hidden = !terms.every(term => content.includes(term))
    }
    document.querySelector('#no-results').hidden = cards.some(card => !card.hidden)
  })
}
document.querySelector('.print-sheet')?.addEventListener('click', () => window.print())
const form = document.querySelector('#inquiry')
if (form) {
  const whatsapp = document.querySelector('#send-whatsapp')
  const switcher = form.querySelector('.request-switch')
  const modes = [...form.querySelectorAll('[data-request-mode]')]
  const modeControl = form.elements.mode
  const dock = form.closest('.one-page') ? null : document.querySelector('.contact-whatsapp')
  if (switcher) {
    switcher.hidden = false
    modeControl.labels[0].hidden = true
    for (const button of modes) {
      button.addEventListener('click', () => {
        modeControl.value = button.dataset.requestMode
        update()
      })
    }
  }

  function requestLines() {
    const title = document.getElementById('one-request-title') || document.querySelector('main h1')
    const lines = ['RolloBase', title.textContent, '']
    for (const field of form.querySelectorAll('input,select')) {
      if (field.disabled || !field.value.trim()) continue
      const value = field.selectedOptions ? field.selectedOptions[0].textContent : field.value
      lines.push(field.labels[0].firstChild.textContent.trim() + ': ' + value)
    }
    if (form.dataset.contact) lines.push('', form.dataset.contact)
    return lines
  }
  function updateWhatsapp() {
    if (whatsapp) whatsapp.href = 'https://wa.me/8618588600270?text=' + encodeURIComponent(requestLines().join('\n'))
    if (whatsapp && dock) dock.href = whatsapp.href
  }
  const params = new URLSearchParams(location.search)
  const previous = { woodfree: 'writing', bopp: 'film', 'synthetic-paper': 'film', 'release-paper': 'glassine' }
  if (Object.hasOwn(previous, params.get('material'))) params.set('material', previous[params.get('material')])
  for (const select of form.querySelectorAll('select')) {
    const wanted = params.get(select.name)
    if ([...select.options].some(option => option.value === wanted)) select.value = wanted
  }
  function update() {
    const material = form.elements.material.value
    const choice = form.elements.option
    let available = false
    for (const item of choice.options) {
      if (!item.value) continue
      item.hidden = item.disabled = item.dataset.group !== material
      if (!item.disabled) available = true
    }
    if (choice.selectedOptions[0]?.disabled) choice.value = ''
    choice.disabled = !available
    choice.parentElement.hidden = choice.disabled
    if (choice.disabled) choice.value = ''
    const summary = form.querySelector('.request-selection-summary')
    if (summary) {
      summary.hidden = !choice.value
      summary.textContent = choice.value ? choice.selectedOptions[0].textContent.trim() : ''
    }

    const query = new URLSearchParams()
    for (const key of ['material', 'mode', 'option']) {
      const field = form.elements[key]
      if (field && !field.disabled && field.value) query.set(key, field.value)
    }
    for (const link of document.querySelectorAll('.languages a')) {
      const url = new URL(link.href)
      url.search = query
      link.href = url
    }
    for (const button of modes) {
      button.setAttribute('aria-pressed', String(button.dataset.requestMode === modeControl.value))
    }
    updateWhatsapp()
  }
  update()
  form.addEventListener('change', update)
  form.addEventListener('input', updateWhatsapp)
  form.addEventListener('submit', event => {
    event.preventDefault()
    const lines = requestLines()
    const blob = new Blob(['\uFEFF'+lines.join('\n')+'\n'],{type:'text/plain;charset=utf-8'})
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = ['RolloBase',form.elements.mode.value,form.elements.material.value,form.elements.option.value].filter(Boolean).join('-')+'.txt'
    a.click()
    const status = document.querySelector('#request-status')
    if (status) {
      status.textContent = status.dataset.message
      status.hidden = false
    }
    setTimeout(()=>URL.revokeObjectURL(url),1000)
  })
}

const tools = document.querySelector('.roll-tools')
if (tools) {
  const search = tools.querySelector('input')
  const use = tools.querySelector('select')
  const categories = [...document.querySelectorAll('.roll-index [data-roll]')]
  const normalize = text => text.normalize('NFKC').toLowerCase().replace(/\s+/g, '')
  const families = document.querySelectorAll('.roll-index .roll-family')
  const total = document.querySelectorAll('.roll-index .roll-card li').length
  function filterGrades() {
    const terms = search.value.trim().split(/\s+/).map(normalize)
    let count = 0
    for (const card of categories) {
      const title = card.querySelector('h3').textContent
      const list = card.querySelector('ul')
      let matches = 0
      for (const item of list.children) {
        const text = normalize(title + item.textContent)
        item.hidden = !terms.every(term => text.includes(term)) || !item.textContent.endsWith(use.value)
        if (!item.hidden) matches++
      }
      card.hidden = matches === 0
      list.hidden = !search.value.trim() && !use.value
      count += matches
    }
    for (const family of families) family.hidden = !family.querySelector('.roll-card:not([hidden])')
    tools.querySelector('output').textContent = count + ' / ' + total
    document.querySelector('.roll-empty').hidden = count !== 0
  }
  tools.hidden = false
  search.addEventListener('input', filterGrades)
  use.addEventListener('change', filterGrades)
  function clearFilters() {
    search.value = use.value = ''
    filterGrades()
  }
  tools.querySelector('button').addEventListener('click', () => {
    clearFilters()
    search.focus()
  })
  document.addEventListener('click', e => {
    const link = e.target.closest('.family-title, .family-popup a')
    if (!link || !document.getElementById(link.hash.slice(1))) return
    clearFilters()
    if (matchMedia('(max-width:760px)').matches) document.querySelector('.roll-index .family-tree').open = false
  })
  search.value = new URLSearchParams(location.search).get('q') || ''
  if (document.getElementById(location.hash.slice(1))?.matches('.roll-family')) search.value = ''
  filterGrades()
}

// When a search result targets a grade, carry it into the mobile sample shortcut too.
const gradeTable = document.querySelector('.roll-table')
if (gradeTable) {
  const sampleLink = document.querySelector('.contact-sample')
  const categoryHref = sampleLink?.href
  function syncSample() {
    const grade = document.getElementById(location.hash.slice(1))
    if (sampleLink) sampleLink.href = grade && gradeTable.contains(grade) && grade.matches('tr')
      ? grade.querySelector('a').href : categoryHref
  }
  syncSample()
  window.addEventListener('hashchange', syncSample)
}
