const panel = document.querySelector('dialog');
document.getElementById('dismiss').onclick = () => panel.close();
document.addEventListener('click', event => {
  const link = event.target.closest('a[href^="#"]');
  if (!link || event.ctrlKey || event.metaKey || event.shiftKey) return;
  const card = document.getElementById(link.getAttribute('href').slice(1));
  if (!card?.matches('article.card')) return;
  event.preventDefault();
  const copy = card.cloneNode(true);
  copy.removeAttribute('id');
  const focus = document.createElement('button');
  focus.textContent = 'Ver na árvore';
  focus.onclick = () => {
    panel.close();
    origin.value = card.id;
    location.hash = 'tree';
    resetTree();
  };
  copy.append(focus);
  panel.querySelector('div').replaceChildren(copy);
  if (!panel.open) panel.showModal();
  panel.scrollTop = 0;
  panel.querySelector('button').focus();
});
for (const atlas of document.querySelectorAll('.atlas')) {
  const rows = [...atlas.querySelectorAll('details')];
  const pins = [...atlas.querySelectorAll('button')];
  function select(index) {
    rows.forEach((row, i) => row.open = i === index);
    pins.forEach(pin => pin.classList.toggle('selected', Number(pin.dataset.town) === index));
    atlas.querySelector('aside').scrollTop = index < 0 ? 0 : rows[index].offsetTop;
  }
  rows.forEach((row, i) => row.querySelector('summary').onclick = event => {
    event.preventDefault();
    select(row.open ? -1 : i);
  });
  for (const pin of pins) pin.onclick = () => select(Number(pin.dataset.town));
  for (const region of atlas.querySelectorAll('[data-region]'))
    region.onclick = () => select(Number(region.dataset.region));
}
const scope = document.getElementById('scope');
if (scope) scope.onclick = () => {
  const [world, local] = document.querySelectorAll('.atlas');
  world.hidden = !world.hidden;
  local.hidden = !world.hidden;
  scope.textContent = world.hidden ? 'Ver o mundo' : 'Concelhos de Portugal';
};

const canvas = document.querySelector('.canvas');
const branches = canvas.querySelector('.branches');
const origin = document.getElementById('origin');
const nodes = new Map([...branches.querySelectorAll('a')].map(a => [a.hash.slice(1), a]));
let scale = 1, expanded = false;
function draw(all = false) {
  const svg = branches.querySelector('svg');
  svg.replaceChildren();
  for (const node of nodes.values()) node.hidden = true;
  let leaves = 0, depth = 0;
  const positions = [];
  function visit(id, level, side) {
    const node = nodes.get(id);
    if (!node || !node.hidden) return null;
    node.hidden = false;
    depth = Math.max(depth, level);
    const parents = node.dataset.parents.split(' ');
    const above = (expanded || level < 3) ? parents.map((pid, i) => visit(pid, level + 1, side || i + 1)).filter(Boolean) : [];
    const x = above.length ? (above[0].x + above.at(-1).x) / 2 : 88 + 176 * leaves++;
    const point = {node, x, level, above};
    node.dataset.side = side;
    positions.push(point);
    return point;
  }
  const root = visit(origin.value, 0, 0);
  branches.style.width = 176 * leaves + 'px';
  branches.style.height = 112 * (depth + 1) + 'px';
  for (const {node, x, level, above} of positions) {
    const y = 56 + (depth - level) * 112;
    node.style.left = x + 'px';
    node.style.top = y + 'px';
    for (const parent of above) {
      const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      path.setAttribute('d', 'M' + x + ' ' + y + 'v-56H' + parent.x + 'v-56');
      svg.append(path);
    }
  }
  if (all) {
    const fit = Math.min(1, canvas.clientWidth / branches.offsetWidth, canvas.clientHeight / branches.offsetHeight);
    scale = expanded ? fit : Math.max(.65, fit);
  }
  branches.style.zoom = scale;
  canvas.scrollLeft = root.x * scale - canvas.clientWidth / 2;
  canvas.scrollTop = canvas.scrollHeight;
}
const fitButton = document.getElementById('fit');
function resetTree() {
  expanded = false;
  fitButton.textContent = 'Ver tudo';
  draw(true);
}
origin.onchange = resetTree;
fitButton.onclick = () => {
  expanded = !expanded;
  fitButton.textContent = expanded ? 'Vista inicial' : 'Ver tudo';
  draw(true);
};
for (const [id, factor] of [['more', 1.4], ['less', 1/1.4]]) {
  document.getElementById(id).onclick = () => {
    scale = Math.max(.04, Math.min(2, scale * factor));
    draw();
  };
}
function enterTree() {
  if (location.hash === '#tree') resetTree();
}
window.addEventListener('hashchange', enterTree);
enterTree();
