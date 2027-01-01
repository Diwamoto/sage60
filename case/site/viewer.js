// the 3D model of the gallery and the docs pages: one #stage per page, load three.js first
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const BASE = new URL('.', document.currentScript.src).href;   // case/site/, from any page
const CX = 122.92, CY = -75, RAD = Math.PI / 180;
// how far each part lifts when exploded, mm
const LIFT = {bottom:0, tb:32, ball:70, pcb:26, spring:31, dome:39, plate:52, sw:52, top:90, cover:124, caps:150, tent:0};
// views: focus half (both / L / R), target (production coords of that half, or scene coords for both), azimuth, elevation, distance, explode, hidden parts
const VIEWS = {
 hero:   {f:'both', t:[0,-4,0],      az:-12, el:46, d:620},
 split:  {f:'both', t:[0,-4,0],      az:14,  el:26, d:640},
 ball:   {f:'R', t:[128,-110,8],      az:-24, el:40, d:205},
 tilt:   {f:'R', t:[105,-78,0],       az:-90, el:4,  d:400},
 explode:{f:'L', t:[98,-75,70],       az:22,  el:18, d:560, ex:1},
 cover:  {f:'L', t:[140,-30,2],       az:205, el:32, d:300},
 under:  {f:'L', t:[122,-75,-8],      az:18,  el:-48, d:640},
 stack:  {f:'L', t:[122,-75,0],       az:-30, el:32, d:330, hide:['caps','top','cover','sw']},
 open:   {f:'R', t:[122,-75,-5],      az:-16, el:58, d:340, hide:['caps','top','cover','plate','sw','dome','spring','pcb','tb','ball']},
 floor:  {f:'L', t:[122,-75,-8],      az:12,  el:62, d:320, hide:['caps','top','cover','plate','sw','dome','spring','pcb']},
 switch: {f:'L', t:[190,-52,-2],      az:68,  el:20, d:170},
 ballopen:{f:'R',t:[150,-118,0],      az:40,  el:42, d:240, hide:['top','caps','cover','plate','sw','dome','spring','ball']},
 compare:{f:'R', t:[105,-78,0],       az:-62, el:16, d:420},
 tent:   {f:'both', t:[0,0,22],      az:-14, el:12, d:700, tent:1},
 // docs pages: the part of the page on its own.  only: parts shown; ghost: parts shown as a faint shape around them; lift: mm per part;
 // v: the variant the view needs; pins: call-outs [text, x, y, z] in the coords of that half (docs index: with a link as the fifth)
 docIndex:{f:'L', t:[104,-75,62],     az:24,  el:16, d:590, ex:1, v:'mx', pins:[
  ['キーキャップ',62,-60,162], ['MCU カバー',184,-60,131,'mcu-cover.html'], ['上ケース',52,-90,96,'case.html#top'], ['プレート',57,-100,52,'plate.html'], ['メイン基板',60,-104,21,'pcb.html'], ['下ケース',54,-84,-8,'case.html#bottom']]},
 plate:   {f:'L', t:[123,-78,0],      az:-14, el:52, d:390, v:'mx', only:['plate'], pins:[['タブ',54,-74,0], ['磁石の逃げ',187,-105.8,0], ['MCU の場所',181,-60,0]]},
 plateTab:{f:'L', t:[62,-74,-2],      az:-58, el:24, d:120, v:'mx', only:['plate','bottom'], pins:[['タブ 3.4 mm',54.4,-74,0]]},
 plateHang:{f:'L',t:[118,-75,-3],     az:-24, el:9,  d:330, v:'mx', only:['plate','pcb','sw'], ghost:['bottom','top'], pins:[['プレート',57,-112,0], ['メイン基板',66,-112,-5.8]]},
 plateEc: {f:'L', t:[123,-78,0],      az:-14, el:52, d:390, v:'ec', only:['plate'], pins:[['M2 タップ',75.3,-47.6,0], ['M2 タップ',131.5,-76.2,0], ['読み取りモジュールの窓',180.6,-78,0]]},
 caseHero:{f:'both', t:[0,-4,0],      az:-20, el:40, d:620, v:'mx', only:['top','bottom']},
 caseTop: {f:'L', t:[123,-75,2],      az:-18, el:44, d:350, v:'mx', only:['top'], pins:[['外壁 2 mm',50.5,-90,2], ['ベゼル 約 5.3 mm',105,-19,7], ['MCU カバーが載る所',183,-85,3.9]]},
 caseBottom:{f:'L', t:[123,-75,-8],   az:-18, el:50, d:350, v:'mx', only:['bottom']},
 gasket:  {f:'L', t:[74,-72,-2],      az:-52, el:26, d:230, v:'mx', only:['bottom','plate'], ghost:['top'], pins:[['タブを上下から挟む',54.4,-74,0]]},
 magnets: {f:'L', t:[123,-72,-4],     az:-10, el:56, d:350, v:'mx', only:['bottom'], pins:[['φ6×3',89.35,-23.7,-1.2], ['φ6×3',158.8,-20.9,-1.2], ['φ6×3',92.15,-110.15,-1.2], ['φ6×3',187.06,-105.8,-1.2]]},
 pocket:  {f:'L', t:[150,-58,-12],    az:14,  el:56, d:290, v:'mx', only:['bottom'], pins:[['電池',154,-54,-16.9], ['電池コネクタ',180.5,-55,-19]]},
 usb:     {f:'L', t:[181,-24,-1],     az:200, el:24, d:170, v:'mx', only:['bottom','top'], pins:[['レセプタクルの面',181,-27.3,-2], ['ケーブルが入る溝',181,-17,-4]]},
 scoop:   {f:'L', t:[190,-62,-3],     az:66,  el:24, d:185, v:'mx', only:['bottom','top'], pins:[['指を入れる凹み',197,-55,-4]]},
 caseTilt:{f:'R', t:[105,-78,0],       az:-90, el:4,  d:420, v:'mx'},
 caseLp:  {f:'R', t:[105,-78,0],       az:-90, el:4,  d:420, v:'lp'},
 desk:    {f:'L', t:[123,-75,-10],    az:18,  el:-50, d:520, only:['bottom','top'], v:'mx', pins:[['磁石 4 個',145,-30,-22.9], ['ゴム足',60,-30.5,-25]]},
 coverOn: {f:'L', t:[176,-62,4],      az:34,  el:36, d:330, only:['cover','top','bottom']},
 coverOff:{f:'L', t:[178,-62,16],     az:36,  el:30, d:340, only:['cover','top','bottom'], ghost:['caps'], lift:{cover:34}, pins:[['磁石',190.34,-33.5,3.9], ['磁石',178,-99,3.9], ['ウォルナット 3.0 mm',186,-70,41]]},
 coverLp: {f:'L', t:[176,-62,4],      az:62,  el:16, d:300, v:'lp', only:['cover','top','bottom','caps'], pins:[['+7.3',186,-60,7.3], ['天面 +2.0',120,-18,2]]},
 ballHero:{f:'R', t:[132,-116,6],     az:-24, el:36, d:240, v:'mx'},
 cup:     {f:'R', t:[138,-121,2],     az:-34, el:46, d:150, v:'mx', only:['tb'], pins:[['センサーのフード',153,-122,6], ['磁石の耳',145.8,-131.1,-5]]},
 cupIn:   {f:'R', t:[132,-119,0],     az:-28, el:50, d:250, v:'mx', only:['tb','bottom'], lift:{tb:34}, pins:[['磁石',145.8,-131.1,-9], ['磁石',145.8,-113,-9]]},
 ballPcb: {f:'R', t:[148,-112,-2],    az:34,  el:40, d:210, v:'mx', only:['pcb','tb','ball'], ghost:['bottom'], pins:[['J1',166.64,-122.5,-5]]},
 tentOn:  {f:'both', t:[0,0,20],      az:-14, el:12, d:660, tent:1, v:'mx'},
 tentOnly:{f:'both', t:[14,0,12],     az:-16, el:34, d:760, tent:1, v:'mx', only:['tent']},
 tentLift:{f:'L', t:[123,-75,8],      az:-30, el:14, d:440, tent:1, v:'mx', only:['tent','bottom','top'], ghost:['caps'], lift:{bottom:34,top:34,caps:34}, pins:[['12° のくさび',118,-128,-30]]},
 ecHero:  {f:'both', t:[0,-4,0],      az:-12, el:40, d:620, v:'ec'},
 ecStack: {f:'L', t:[123,-75,28],     az:22,  el:14, d:470, v:'ec', only:['pcb','spring','dome','sw','plate'], lift:{pcb:0,spring:11,dome:27,sw:46,plate:76}, pins:[['プレート',57,-100,76], ['ハウジングとスライダー',70,-86,48], ['ラバードーム',70,-86,25], ['円錐バネ',70,-86,8], ['メイン基板',60,-100,-6]]},
 ecScrew: {f:'L', t:[118,-75,-4],     az:24,  el:-42, d:420, v:'ec', only:['pcb','plate','sw'], pins:[['M2×8',75.3,-47.6,-7.6], ['M2×8',131.5,-76.2,-7.6], ['M2×8',163.4,-110.9,-7.6]]},
 ecCase:  {f:'L', t:[118,-75,6],      az:-22, el:32, d:400, v:'ec', only:['bottom','plate','sw','pcb'], ghost:['top'], pins:[['読み取りモジュール',180.6,-78,0]]},
};
const S = {variant:'mx', view:'hero', tx:0,ty:0,tz:0, az:0,el:40,d:560, ex:0, lx:-84,rx:84, rot:1, ua:0,ue:0, first:true, lift:{}};
const halves = {}; let man, renderer, scene, cam, dirty = true, last = 0;

function woodTexture(){
 const c = document.createElement('canvas'); c.width = c.height = 1024; const g = c.getContext('2d');
 g.fillStyle = '#44291a'; g.fillRect(0,0,1024,1024);
 for (let i = 0; i < 420; i++){
  const y0 = Math.random()*1024, a = Math.random()*14+4, f = Math.random()*.006+.002, p = Math.random()*9;
  g.strokeStyle = `rgba(${Math.random()<.55?'24,12,6':'142,98,62'},${Math.random()*.28+.04})`; g.lineWidth = Math.random()*2.6+.4;
  g.beginPath(); for (let x = 0; x <= 1024; x += 16) g.lineTo(x, y0 + Math.sin(x*f+p)*a); g.stroke();
 }
 const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.encoding = THREE.sRGBEncoding; return t;
}
function initGL(){
 renderer = new THREE.WebGLRenderer({antialias:true, alpha:true});
 renderer.outputEncoding = THREE.sRGBEncoding; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = .95;
 renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
 renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
 $('#stage').prepend(renderer.domElement);
 scene = new THREE.Scene(); scene.up = new THREE.Vector3(0,0,1);
 cam = new THREE.PerspectiveCamera(24, 1, 10, 4000); cam.up.set(0,0,1);
 scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new THREE.RoomEnvironment(), .04).texture;
 const sun = new THREE.DirectionalLight(0xffffff, 1.15); sun.position.set(-160,-120,520); sun.castShadow = true;
 sun.shadow.mapSize.set(2048,2048); Object.assign(sun.shadow.camera, {left:-340,right:340,top:340,bottom:-340,near:50,far:1100}); sun.shadow.bias = -.0006; sun.shadow.radius = 7;
 scene.add(sun);
 scene.add(new THREE.HemisphereLight(0xffffff, 0x9a9a9a, .55));
 const fill = new THREE.DirectionalLight(0xffffff, .7); fill.position.set(100,-200,-300); scene.add(fill);
 const g = new THREE.Mesh(new THREE.PlaneGeometry(4000,4000), new THREE.ShadowMaterial({opacity:.2})); g.receiveShadow = true; g.name = 'ground'; scene.add(g);
 const wood = woodTexture();
 scene.userData.M = {
  bottom:new THREE.MeshStandardMaterial({color:0x1d1f22, metalness:.45, roughness:.44, envMapIntensity:.2, side:THREE.DoubleSide}),
  top:new THREE.MeshStandardMaterial({color:0x1d1f22, metalness:.45, roughness:.44, envMapIntensity:.2, side:THREE.DoubleSide}),
  cover:new THREE.MeshStandardMaterial({map:wood, roughness:.6, envMapIntensity:.14, side:THREE.DoubleSide}),
  plate:new THREE.MeshStandardMaterial({color:0xd4a437, metalness:.9, roughness:.32, envMapIntensity:.7, side:THREE.DoubleSide}),
  pcb:new THREE.MeshStandardMaterial({color:0x0b0c0d, roughness:.55, envMapIntensity:.06}),
  sw:new THREE.MeshStandardMaterial({color:0x101113, roughness:.5, envMapIntensity:.25}),
  dome:new THREE.MeshStandardMaterial({color:0x7d8288, roughness:.85, envMapIntensity:.2}),
  spring:new THREE.MeshStandardMaterial({color:0xc9ced4, metalness:.6, roughness:.35, envMapIntensity:.6}),
  caps:new THREE.MeshStandardMaterial({color:0x121315, roughness:.58, envMapIntensity:.35}),
  tb:new THREE.MeshStandardMaterial({color:0x1b1c1f, roughness:.55, envMapIntensity:.2, side:THREE.DoubleSide}),
  tent:new THREE.MeshStandardMaterial({color:0x3a3d42, roughness:.7, envMapIntensity:.15, side:THREE.DoubleSide}),
  ghost:new THREE.MeshBasicMaterial({color:0x5d636b, transparent:true, opacity:.09, depthWrite:false, side:THREE.DoubleSide}),
  ball:new THREE.MeshPhysicalMaterial({color:0x0b3fb0, roughness:.2, clearcoat:1, clearcoatRoughness:.08, envMapIntensity:.5}),
 };
 new ResizeObserver(resize).observe($('#stage'));
 resize();
 requestAnimationFrame(frame);
}
function resize(){
 const b = $('#stage').getBoundingClientRect(); if (!b.width || !b.height) return;
 renderer.setSize(b.width, b.height, false); cam.aspect = b.width/b.height;
 // on the home page text sits on the left, so the model moves right of centre
 if (b.width > 760 && $('#homePin')?.contains(st)) cam.setViewOffset(b.width, b.height, -b.width*.15, 0, b.width, b.height); else cam.clearViewOffset();
 cam.updateProjectionMatrix(); dirty = true;
}
async function stlPositions({url, at}){
 const r = await fetch(url); if (!r.ok) throw new Error(url+': '+r.status);
 const d = new DataView(await r.arrayBuffer()), p = new Float32Array(d.getUint32(80, true)*9);
 for (let i=0;i<p.length;i++) p[i] = d.getFloat32(84 + 50*Math.floor(i/9) + 12 + 4*(i%9), true) + at[i%3];   // binary STL: 50 bytes a face, normal first
 return p;
}
async function loadVariant(v){
 const out = {};
 for (const [side, k] of [['left','L'],['right','R']]){
  const info = man.parts[v+k]; if (!info) continue;
  const H = new THREE.Group(), T = new THREE.Group(), meshes = {};
  H.add(T);
  const add = (part, pos) => {
   let g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
   g = THREE.BufferGeometryUtils.toCreasedNormals(g, 32*RAD);
   if (part === 'cover'){ const p = g.attributes.position, uv = new Float32Array(p.count*2); for (let i=0;i<p.count;i++){uv[2*i]=p.getY(i)/70; uv[2*i+1]=p.getX(i)/70;} g.setAttribute('uv', new THREE.BufferAttribute(uv,2)); }
   meshes[part] = new THREE.Mesh(g, scene.userData.M[part]);
  };
  await Promise.all([
   ...Object.entries(info.parts).map(async ([part, f]) => add(part, new Float32Array(Uint8Array.from(atob(await (await fetch(BASE+'models/'+f)).text()), c => c.charCodeAt(0)).buffer))),
   // the cup lives in the GPL fork; without it the rest of the model still shows
   info.tb && stlPositions(info.tb).then(p => add('tb', p)).catch(console.error),
  ]);
  if (info.ball){ const [x,y,z,r] = info.ball, b = new THREE.Mesh(new THREE.SphereGeometry(r,64,48), scene.userData.M.ball); b.position.set(x,y,z); b.userData.z0 = z; meshes.ball = b; }
  for (const m of Object.values(meshes)){ m.castShadow = m.receiveShadow = true; T.add(m); }
  // tilt so the desk face (or the tent's) lies flat; height: lowest point of what stands on the desk
  const seat = (n, parts) => {
   T.quaternion.setFromUnitVectors(new THREE.Vector3(...n), new THREE.Vector3(0,0,-1)); H.position.z = 0; H.updateMatrixWorld(true);
   const box = new THREE.Box3(); for (const part of parts) box.expandByObject(meshes[part]);
   return {q:T.quaternion.clone(), z:-box.min.z};
  };
  H.userData = {T, meshes, tent:info.tn && seat(info.tn, ['tent']), desk:seat(info.n, ['bottom','top'])};
  H.position.z = H.userData.desk.z; H.visible = false; scene.add(H);
  out[k] = H;
 }
 halves[v] = out;
}
// local production coords -> offset from the half's centre
const CENTER = new THREE.Vector3(CX, CY, 0);
function layout(){
 const hs = halves[S.variant]; if (!hs) return;
 for (const v in halves) for (const k in halves[v]) halves[v][k].visible = v === S.variant;
 const place = (H, x, rot) => {
  const o = (viewOf(S.view).tent && H.userData.tent) || H.userData.desk;
  H.userData.T.quaternion.copy(o.q); H.position.z = o.z;
  H.rotation.z = rot; H.position.x = x; H.position.y = 0;
  H.updateMatrix(); const c = CENTER.clone().applyQuaternion(H.userData.T.quaternion).applyAxisAngle(new THREE.Vector3(0,0,1), rot);
  H.position.x -= c.x; H.position.y -= c.y;
 };
 if (hs.L) place(hs.L, S.lx, -S.rot*9*RAD); if (hs.R) place(hs.R, S.rx, S.rot*9*RAD);
 const V = viewOf(S.view), hide = V.hide || [], M = scene.userData.M;
 for (const k of ['L','R']) if (hs[k]) for (const [part, m] of Object.entries(hs[k].userData.meshes)){
  const ghost = !!V.ghost?.includes(part), lift = LIFT[part]*S.ex + (S.lift[part] || 0);
  m.visible = (V.only ? V.only.includes(part) || ghost : !hide.includes(part)) && (part !== 'tent' || !!V.tent);
  m.material = ghost ? M.ghost : M[part]; m.castShadow = !ghost; m.renderOrder = ghost ? 1 : 0;
  if (part === 'ball') m.position.z = m.userData.z0 + lift; else m.position.z = lift;
 }
}
const phone = matchMedia('(max-width:760px)');
const C2 = 245.84;
function viewOf(n){
 const V = VIEWS[n], hs = halves[S.variant];
 if (!hs || hs[V.f] || V.f === 'both' || V.f !== 'R') return V;
 return {...V, f:'L', t:[C2 - V.t[0], V.t[1], V.t[2]], az:-V.az, hide:[...(V.hide||[]), 'tb', 'ball']};
}
function targetOf(V){
 const hs = halves[S.variant];
 if (V.f === 'both' || !hs) return new THREE.Vector3(...V.t);
 const H = hs[V.f]; H.updateMatrixWorld(true);
 return H.userData.T.localToWorld(new THREE.Vector3(...V.t));
}
function frame(){
 requestAnimationFrame(frame);
 const now = performance.now(), dt = Math.min(.2, (now-last)/1000); last = now;
 const V = viewOf(S.view), k = S.first || matchMedia('(prefers-reduced-motion:reduce)').matches ? 1 : 1-Math.exp(-dt*6);
 const go = (n, to) => { const d = to - S[n]; if (Math.abs(d) > 1e-3){ S[n] += d*k; dirty = true; } else S[n] = to; };
 go('lx', V.f==='R' ? -520 : V.f==='L' ? 0 : -84); go('rx', V.f==='L' ? 520 : V.f==='R' ? 0 : 84); go('rot', V.f==='both'?1:0);
 go('ex', V.ex||0); for (const p in LIFT){ const to = V.lift?.[p] || 0, d = to - (S.lift[p]||0); if (Math.abs(d) > .02){ S.lift[p] = (S.lift[p]||0) + d*k; dirty = true; } else S.lift[p] = to; } go('az', V.az); go('el', V.el); go('d', V.d);
 go('fit', V.f==='both' ? 3.8 : 2.4); // portrait screens: step back until the width fits
 go('up', phone.matches && S.view!=='hero' && $('#homePin')?.contains(st) ? .06 : 0); // phones: the card comes in from below, so the model sits higher
 if (!dirty || !halves[S.variant]) return;
 layout();
 const t = targetOf(V); go('tx', t.x); go('ty', t.y); go('tz', t.z);
 if (S.first){ S.tx=t.x; S.ty=t.y; S.tz=t.z; S.first=false; }
 const d = (S.uz||1)*S.d*Math.min(S.fit, Math.max(1, 1.75/cam.aspect));
 const a = (S.az+S.ua)*RAD, e = Math.max(-80*RAD, Math.min(82*RAD, (S.el+S.ue)*RAD));
 cam.position.set(S.tx + d*Math.sin(a)*Math.cos(e), S.ty - d*Math.cos(a)*Math.cos(e), S.tz + d*Math.sin(e));
 cam.lookAt(S.tx,S.ty,S.tz);
 if (S.px || S.py || S.up) cam.position.add(new THREE.Vector3((S.px||0)*d, ((S.py||0)-S.up)*d, 0).applyQuaternion(cam.quaternion));
 scene.getObjectByName('ground').visible = cam.position.z > 0;
 renderer.render(scene, cam); placePins();
 dirty = false;
}
// call-outs: a dot on the part and its name, following the camera
let pinsOf = null, pinEls = [];
function placePins(){
 const V = VIEWS[S.view], hs = halves[S.variant], b = st.getBoundingClientRect(), key = S.view + S.variant;
 if (pinsOf !== key){
  pinsOf = key; for (const p of pinEls) p.el.remove();
  pinEls = (V.v && V.v !== S.variant ? [] : V.pins || []).map(([t, x, y, z, href]) => {
   const el = document.createElement(href ? 'a' : 'span'); el.className = 'pin3'; el.innerHTML = '<i></i><b></b>'; el.lastChild.textContent = t; if (href) el.href = href;
   st.append(el); return {el, at:new THREE.Vector3(x, y, z)};
  });
 }
 if (!pinEls.length) return;
 const T = hs[V.f === 'R' ? 'R' : 'L'].userData.T; T.updateWorldMatrix(true, false);
 for (const p of pinEls){
  const q = T.localToWorld(p.at.clone()).project(cam), x = (q.x+1)/2*b.width, y = (1-q.y)/2*b.height;
  p.el.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;
  p.el.classList.toggle('flip', x + p.el.lastChild.offsetWidth + 34 > b.width);   // no room on the right: the name goes to the left of the dot
 }
}
function setView(n){ if (S.view===n || !VIEWS[n]) return; S.view = n; if (VIEWS[n].v && VIEWS[n].v !== S.variant) setVariant(VIEWS[n].v); S.ua = S.ue = S.px = S.py = 0; S.uz = 1; dirty = true; }

// drag to look around; the next view resets it
let drag = null;
const st = $('#stage');
st.addEventListener('pointerdown', e => { if (e.target.closest('.ctl,.tov,.evnote,.pin3')) return; drag = [e.clientX, e.clientY]; st.setPointerCapture(e.pointerId); });
const inViewer = () => !!$('#viewer')?.contains(st);
// pan: right-drag or shift-drag, in screen units relative to the camera distance
const pan = (dx, dy) => { const h = st.clientHeight || 1; S.px = (S.px||0) - dx/h; S.py = (S.py||0) + dy/h; dirty = true; };
st.addEventListener('contextmenu', e => { if (inViewer()) e.preventDefault(); });
st.addEventListener('pointermove', e => { if (!drag) return; if (inViewer() && (e.buttons & 2 || e.shiftKey)){ pan(e.clientX-drag[0], e.clientY-drag[1]); drag = [e.clientX,e.clientY]; return; } S.ua -= (e.clientX-drag[0])*.35; S.ue += (e.clientY-drag[1])*.25; if (!inViewer() && $('.tov')) $('.tov').hidden = false; drag = [e.clientX,e.clientY]; dirty = true; });
for (const n of ['pointerup','pointercancel']) st.addEventListener(n, e => { drag = null; pts.delete(e.pointerId); pinch = 0; mid = null; });
// zoom in the viewer only, so the gallery keeps scrolling: wheel, or pinch with two fingers
const zoom = f => { S.uz = Math.max(.3, Math.min(3, (S.uz||1)*f)); dirty = true; };
const pts = new Map(); let pinch = 0, mid = null;
st.addEventListener('wheel', e => { if (!inViewer()) return; e.preventDefault(); zoom(Math.exp(e.deltaY*.0015)); }, {passive:false});
st.addEventListener('pointerdown', e => pts.set(e.pointerId, [e.clientX, e.clientY]));
st.addEventListener('pointermove', e => {
 if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, [e.clientX, e.clientY]);
 if (pts.size !== 2 || !inViewer()) return;
 const [a, b] = [...pts.values()], dd = Math.hypot(a[0]-b[0], a[1]-b[1]);
 const m = [(a[0]+b[0])/2, (a[1]+b[1])/2];
 if (pinch){ zoom(pinch/dd); pan(m[0]-mid[0], m[1]-mid[1]); } pinch = dd; mid = m; drag = null;
});

// variant buttons
async function setVariant(v){
 S.variant = v; for (const b of $$('.ctl button')) b.setAttribute('aria-pressed', b.dataset.v===v);
 window.onVariant?.(v);   // the gallery changes its captions with the variant
 if (renderer && man && !halves[v]) await loadVariant(v);
 dirty = true;
}
$('.ctl')?.addEventListener('click', e => { const b = e.target.closest('button'); if (b) setVariant(b.dataset.v); });

// scrolling picks the view: call after the page's [data-view] sections exist
function startViewer(onSection){
 const io = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting){ setView(e.target.dataset.view); onSection?.(e.target); } }, {rootMargin: phone.matches ? '-80% 0px -12% 0px' : '-46% 0px -46% 0px'});
 $$('[data-view]').forEach(s => io.observe(s));
 for (const b of $$('.ctl button')) b.setAttribute('aria-pressed', b.dataset.v===S.variant);
 (async () => {
  try {
   initGL();
   man = await (await fetch(BASE+'models/manifest.json')).json();
   const qv = new URLSearchParams(location.search).get('v');   // ?v=ec opens that variant
   if (['lp','ec'].includes(qv)) S.variant = qv; await loadVariant(S.variant); await setVariant(S.variant); S.first = true; dirty = true;
  } catch (e) {
   console.error(e);
   st.insertAdjacentHTML('beforeend','<div id="fail">3D モデルを表示できませんでした。このブラウザで WebGL が使えるか確認してください。</div>');
  }
 })();
}
