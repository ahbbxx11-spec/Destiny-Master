const views = document.querySelectorAll('article');
const tabs = document.querySelectorAll('[data-view]');
function show(id) {
  views.forEach(view => view.hidden = view.id !== id);
  tabs.forEach(tab => tab.setAttribute('aria-pressed', String(tab.dataset.view === id)));
}
tabs.forEach(tab => tab.onclick = () => show(tab.dataset.view));
show('main');
const dialog = document.querySelector('dialog');
for (const view of views) {
  const controls = view.querySelectorAll('[data-filter]');
  for (const btn of controls) {
    btn.onclick = () => {
      const target = btn.dataset.filter;
      controls.forEach(c => c.setAttribute('aria-pressed', String(c.dataset.filter === target)));
      view.querySelectorAll('[data-angle]').forEach(node => {
        node.style.display = target === 'all' || node.dataset.angle === target ? '' : 'none';
      });
    };
  }
  view.querySelector('.empty').hidden = !!view.querySelector('.aspect tbody tr');
  view.querySelector('.zoom').onclick = () => {
    dialog.querySelector('div').replaceChildren(view.querySelector('svg').cloneNode(true));
    dialog.showModal();
    dialog.scrollTo(0, 0);
  };
}
dialog.onclick = e => { if (e.target === dialog) dialog.close(); };
document.querySelector('#print').onclick = () => window.print();
