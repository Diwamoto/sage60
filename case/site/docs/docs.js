// shared by every docs page: the strip of pages under the menu, prev / next, the call-outs on the board pictures, and the 3D model on pages with [data-view] steps
(function(){
const PAGES = [
 [['index.html','概要']],
 [['pcb.html','メイン基板'], ['mx-left.html','MX 左'], ['mx-right.html','MX 右'], ['ec-left.html','EC 左'], ['ec-right.html','EC 右'], ['scan-module.html','読み取りモジュール']],
 [['plate.html','プレート'], ['case.html','ケース'], ['mcu-cover.html','MCU カバー'], ['trackball.html','トラックボール'], ['foam.html','フォームとバッテリー'], ['tent.html','テント'], ['ec.html','EC（東プレ）版']],
 [['assembly.html','組み立て'], ['firmware.html','ファームウェア'], ['production.html','発注データ']],
];
const q = s => document.querySelector(s), all = s => [...document.querySelectorAll(s)];
const here = (location.pathname.split('/').pop() || 'index').replace(/\.html$/, '') + '.html';   // Pages also serves /docs/plate
const flat = PAGES.flat(), at = flat.findIndex(p => p[0] === here), url = f => f === 'index.html' ? './' : f;
q('body > nav').insertAdjacentHTML('afterend', `<div class="strip" role="navigation" aria-label="Docs のページ"><div>${PAGES.map(g => `<span>${g.map(([f, t]) => `<a href="${url(f)}"${f === here ? ' aria-current="page"' : ''}>${t}</a>`).join('')}</span>`).join('')}</div></div>`);
const strip = q('.strip'), cur = q('.strip [aria-current]');
const center = () => { if (cur) strip.scrollLeft = cur.offsetLeft - (strip.clientWidth - cur.offsetWidth) / 2; };
center(); document.fonts?.ready.then(center);   // the web font is wider

const go = (p, k) => p ? `<a href="${url(p[0])}"><small>${k}</small>${p[1]}</a>` : '<span></span>';
q('main').insertAdjacentHTML('beforeend', `<div class="pager">${go(flat[at-1], '前')}${go(flat[at+1], '次')}</div>`);

// call-outs on a board picture: data-at is the place on the board in KiCad's mm (img/boards.json, written by build_figs.py, says what the picture shows)
const figs = all('[data-board]');
if (figs.length) fetch('img/boards.json').then(r => r.json()).then(info => {
 for (const f of figs){
  const b = info[f.dataset.board], pins = [...f.querySelectorAll('[data-at]')];
  // phones have no room for the names: numbered dots, names in a list below (site.css picks)
  if (pins.length) f.insertAdjacentHTML('beforeend', `<ol class="key">${pins.map(p => `<li>${p.lastChild.innerHTML}</li>`).join('')}</ol>`);
  for (const [n, p] of pins.entries()){
   p.firstChild.dataset.n = n + 1;
   const [x, y] = p.dataset.at.split(',').map(Number), u = (x - b.x) / b.w;
   p.style.left = u*100 + '%'; p.style.top = (y - b.y) / b.h*100 + '%'; p.classList.toggle('flip', u > .5); p.hidden = false;
  }
 }
}).catch(console.error);

window.docsStart = () => {   // after viewer.js
 const first = q('[data-view]'); let now = first, shown;
 // the first step wins at the top of the page
 const pick = () => { const s = scrollY < 60 ? first : now; if (s !== shown){ shown = s; setView(s.dataset.view); } };
 startViewer(s => { now = s; shown = null; pick(); });
 addEventListener('scroll', pick, {passive:true});
};
// the strip above the text moved an #anchor that was already scrolled to
if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
})();
