// shared by every docs page: page list, menu, prev / next, and (pages with [data-view] sections) the 3D model from ../viewer.js
(function(){
const PAGES = [
 ['', [['index.html','概要']]],
 ['部品', [['pcb.html','メイン基板'], ['plate.html','プレート'], ['case.html','ケース'], ['mcu-cover.html','MCU カバー'], ['trackball.html','トラックボール'], ['foam.html','フォームとバッテリー'], ['tent.html','テント']]],
 ['EC（設計中）', [['ec.html','EC（東プレ）版'], ['scan-module.html','読み取りモジュール']]],
 ['作る', [['assembly.html','組み立て'], ['firmware.html','ファームウェア'], ['production.html','発注データ']]],
];
const q = s => document.querySelector(s), all = s => [...document.querySelectorAll(s)];
const here = (location.pathname.split('/').pop() || 'index').replace(/\.html$/, '');   // Pages also serves /docs/plate
const flat = PAGES.flatMap(g => g[1]), at = flat.findIndex(p => p[0] === here + '.html');
const link = ([f, t]) => `<a href="${f === 'index.html' ? './' : f}"${f === here + '.html' ? ' aria-current="page"' : ''}>${t}</a>`;
const docs = q('#docs'), art = q('#art'), model = q('[data-view]');

// contents: every page, and the sections of this one under it
const subs = all('#art section[id]').map(s => `<a class="sub" href="#${s.id}" data-t="${s.id}">${s.querySelector('h2').firstChild.textContent}</a>`).join('');
const toc = PAGES.map(([g, ps]) => (g ? `<b>${g}</b>` : '') + ps.map(p => link(p) + (p[0] === here + '.html' ? subs : '')).join('')).join('');
docs.insertAdjacentHTML('afterbegin', `<details class="menu"><summary>Docs の目次</summary><div>${flat.map(link).join('')}</div></details><div class="toc">${toc}</div>`);
const go = (p, a, b) => p ? `<a href="${p[0] === 'index.html' ? './' : p[0]}">${a}${p[1]}${b}</a>` : '';
art.insertAdjacentHTML('beforeend', `<div class="pager">${go(flat[at-1], '← ', '')}${go(flat[at+1], '', ' →')}</div>`);

const mark = id => all('.toc a.sub').forEach(a => a.classList.toggle('on', a.dataset.t === id));
if (!model){
 docs.classList.add('plain');
 const io = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) mark(e.target.id); }, {rootMargin:'-20% 0px -70% 0px'});
 all('#art section[id]').forEach(s => io.observe(s));
}
window.docsStart = () => {   // after viewer.js
 // the intro is often shorter than half a screen: at the top of the page it wins over the section in the middle
 let cur = model, shown;
 const pick = () => { const s = scrollY < 60 ? model : cur; if (s !== shown){ shown = s; setView(s.dataset.view); mark(s.id); } };
 startViewer(s => { cur = s; shown = null; pick(); });
 addEventListener('scroll', pick, {passive:true});
 const st = q('#stage'), v = q('#viewer');
 const show = on => { v.hidden = !on; q('.tov').hidden = true; (on ? v : q('#docPin')).append(st); if (renderer) resize(); };
 q('.tov').addEventListener('click', e => { e.preventDefault(); show(true); });
 q('.back').addEventListener('click', e => { e.preventDefault(); show(false); });
};
if (model) docs.insertAdjacentHTML('beforeend', `<div class="docpin" id="docPin"><div id="stage" aria-label="sage60 の 3D モデル。ドラッグで回転">
 <div class="ctl" role="group" aria-label="モデルの切り替え"><button type="button" data-v="mx">MX</button><button type="button" data-v="lp">ロープロ</button></div>
 <span class="hint">ドラッグで回転</span><a class="tov" href="#" hidden>ビュアーで見る</a></div></div>
 <div id="viewer" hidden><a class="back" href="#">← Docs に戻る</a></div>`);
// the menu and the model above the text moved an #anchor that was already scrolled to
if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
})();
