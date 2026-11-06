/* The library is one Streamlit component. Only explicit actions cross into Python. */
const icons = {
  Library: '<rect x="3" y="3" width="7" height="7" rx="1.4"/><rect x="14" y="3" width="7" height="7" rx="1.4"/><rect x="3" y="14" width="7" height="7" rx="1.4"/><rect x="14" y="14" width="7" height="7" rx="1.4"/>',
  Editor: '<path d="m4 20 12-12 3 3L7 23zM4 4v6M1 7h6M18 1v4M16 3h4M18 16v6M15 19h6M12 12l3 3"/>',
  History: '<path d="M3 10a9 9 0 1 1 1.7 7M3 4v6h6M12 7v5l3 2"/>',
  'Prompt lab': '<path d="M8 3h8M10 3v6L4 19q-1 2 2 2h12q3 0 2-2L14 9V3M8 14h8"/>',
  settings: '<path d="M3 7h4m4 0h10M3 17h10m4 0h4"/><circle cx="9" cy="7" r="2.5"/><circle cx="15" cy="17" r="2.5"/>',
  search: '<circle cx="10.5" cy="10.5" r="7"/><path d="m16 16 5 5"/>',
  plus: '<path d="M4 12h16M12 4v16"/>',
  clear: '<path d="m6 6 12 12M6 18 18 6"/>',
  sort: '<path d="M3 6h11M3 11h8M3 16h5M18 5v14m-3-3 3 3 3-3"/>',
  list: '<path d="M8 5h13M8 12h13M8 19h13M3 5h.5M3 12h.5M3 19h.5"/>',
  arrow: '<path d="M5 19 19 5M6 5h13v13"/>',
  stack: '<path d="m2 7 10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5"/>',
  more: '<g fill="currentColor" stroke="none"><circle cx="5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="19" cy="12" r="1.7"/></g>',
};
const icon = name => `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">${icons[name]}</svg>`;
const esc = value => String(value ?? '').replace(/[&<>"']/g, char =>
  ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[char]));
const filters = [
  ['All photos', ''], ['Portraits', 'portrait woman'], ['Beach', 'beach'],
  ['Workspace', 'coffee workspace'], ['Dogs', 'dog'], ['Sunset', 'golden hour sunset'], ['Edited', 'edited']
];

function tile(photo) {
  const label = esc(photo.title);
  const details = `${photo.size} &nbsp;·&nbsp; ${photo.count} version${photo.count === 1 ? '' : 's'}`;
  return `<article data-id="${esc(photo.id)}">
    <button class="open" data-action="Editor" aria-label="Edit ${label}">
      <span class="frame">
        ${photo.url ? `<img src="${photo.url}" alt="" loading="lazy">` : 'Image unavailable'}
        <span class="version">${icon('stack')} v${photo.version}</span>
        <span class="launch">${icon('arrow')}</span>
      </span>
      <span class="meta">
        <strong title="${label}">${label}</strong>
        <span class="details">${details}</span>
        <span class="palette" aria-hidden="true">${photo.palette.map(c=>`<i style="background:#${c}"></i>`).join('')}</span>
        <span class="caption">${esc(photo.caption)}</span>
        <span class="tags">${photo.tags.map(t=>esc(t)).join(' · ')}</span>
        ${photo.match ? `<span class="match" title="${esc(photo.reasons)}">${photo.match}% match</span>` : ''}
      </span>
    </button>
    <button class="more" data-action="options" aria-label="Options for ${label}" title="Photo options">${icon('more')}</button>
  </article>`;
}

function library(d) {
  const query = d.query;
  return `<section>
    <div class="intro">
      <h1>Photo library<sup>${d.total}</sup></h1>
      <form role="search">
        ${icon('search')}
        <input type="text" aria-label="Search photos" placeholder="Search by subject, mood or color…" value="${esc(query)}">
        <button type="button" data-action="clear" aria-label="Clear search">${icon('clear')}</button>
      </form>
      <button class="primary" data-action="import">${icon('plus')} Import photo</button>
    </div>
    <div class="tools">
      <div class="filters" aria-label="Quick searches">
        ${filters.map(([name, value])=>`<button data-action="filter" data-value="${value}" aria-pressed="${query===value}">${name}</button>`).join('')}
      </div>
      <div class="views">
        <label class="sort">${icon('sort')}<select aria-label="Sort photos">
          ${d.sorts.map(s=>`<option ${s===d.sort?'selected':''}>${s}</option>`).join('')}
        </select></label>
        <span class="divider"></span>
        <button data-action="grid" title="Grid view" aria-label="Grid view" aria-pressed="${d.view==='grid'}">${icon('Library')}</button>
        <button data-action="list" title="List view" aria-label="List view" aria-pressed="${d.view==='list'}">${icon('list')}</button>
      </div>
    </div>
    ${d.photos.length ? `<div class="photos ${d.view}">${d.photos.map(tile).join('')}</div>` :
      `<div class="empty"><h2>${query ? 'No matching photos' : 'Your library is empty'}</h2>
       <button data-action="${query?'clear':'import'}">${query?'Clear search':'Import a photo'}</button></div>`}
    <footer><span>${query ? `${d.photos.length} of ` : ''}${d.total} photo${d.total===1?'':'s'} &nbsp; / &nbsp; ${d.versions} versions</span>
    <span>${icon('stack')} Originals preserved</span></footer>
  </section>`;
}

export default function render({parentElement, data:d, setTriggerValue}) {
  const root = parentElement.querySelector('#stillroom');
  root.innerHTML = `<header>
    <button class="brand" data-action="Library" aria-label="Stillroom library">${d.mark}Stillroom</button>
    <nav aria-label="Workspace">${d.pages.map(p=>`<button data-action="${p}" aria-current="${p===d.page?'page':'false'}">${icon(p)} ${p}</button>`).join('')}</nav>
    <button class="settings" data-action="settings" aria-label="Engine settings">
      <span class="state"></span>${esc(d.engine)}<span class="divider"></span>${icon('settings')}
    </button>
  </header>${d.page==='Library'?library(d):''}`;

  const send = (action, value) => setTriggerValue('action',{action, value});
  root.onclick = event => {
    const btn = event.target.closest('button[data-action]');
    if (!btn) return;
    const action = btn.dataset.action;
    if (action === 'filter' || action === 'clear') send('search',btn.dataset.value || '');
    else send(action,btn.closest('article')?.dataset.id || '');
  };
  const form = root.querySelector('form');
  if(form) {
    form.onsubmit = e => {e.preventDefault();send('search',form.querySelector('input').value.trim())};
    root.querySelector('select').onchange = e => send('sort',e.target.value);
  }
}
