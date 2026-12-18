import { jointViews } from './jointViews.js';
import { ASSETS, GROUPS, VIEWS, STORIES, STORY, FACTS } from './config.js';
import { createViewer } from './viewer.js';
import { loadBridge, loadOldBridge, loadTerrain } from './layers.js';
import { collect, apply, download } from './project.js';
import { setupNav } from './nav.js';
import './style.css';

const $ = (i) => document.getElementById(i);

// 제원·위치: config.js FACTS(탭 공통)에서 채움
{
  const f = FACTS, row = (t, d, mm) => `<dt>${t}</dt><dd>${d}${mm ? `<span class="mm">⚠ ${mm}</span>` : ''}</dd>`;
  $('facts').innerHTML = [
    row('위치', f.site),
    row('중심', `${f.center.lat}N, ${f.center.lon}E`),
    row('교축 방위', `A→B 약 ${f.bearing}° (ion Heading −1.7°)`),
    row('방향', `A ${f.endA} / B ${f.endB}`, f.directionNote),
    row('구교 간격', `중심간 ${f.spacing} m · 순간격 ${f.gap} m (구교가 하류)`, f.spacingBasis),
    row('표고 기준', `도면 표고 (지형 DEM +${f.datumShift} m 이동)`, '도면 BM 미확인'),
  ].join('');
}

$('groups').innerHTML = GROUPS.map(
  (g) => `<label><input type="checkbox" id="g-${g.k}" checked><span class="sw" style="background:${g.c}"></span>${g.n}</label>`
).join('');
for (const [k, [label]] of Object.entries(VIEWS)) {
  const b = document.createElement('button');
  b.textContent = label;
  b.addEventListener('click', () => viewer.goTo(VIEWS[k].slice(1)));
  $('views').append(b);
}

jointViews($('views'), (eye, at) => viewer.goTo([eye, at]), (old, both) => {
  for (const id of old || both ? ['g-joint', 'g-old'] : ['g-joint']) {
    if (!$(id).checked) $(id).click();
  }
});

for (const s of STORIES) {
  const card = document.createElement(s.url ? 'a' : 'div');
  card.className = 'story' + (s.url ? '' : ' off');
  if (s.url) Object.assign(card, { href: s.url, target: '_blank', rel: 'noopener' });
  if (s.img) card.append(Object.assign(document.createElement('img'), { src: s.img, alt: '', loading: 'lazy' }));
  const t = document.createElement('div');
  t.innerHTML = `<b></b><span></span>`;
  t.firstChild.textContent = s.n;
  if (s.url) t.firstChild.insertAdjacentHTML('beforeend',
    '<svg viewBox="0 0 12 12" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M4.5 2.5H9.5V7.5M9.5 2.5L3 9"/></svg><span class="sr">(새 탭에서 열림)</span>');
  t.lastChild.textContent = s.url ? s.d : `${s.d} · 링크 미설정`;
  card.append(t);
  $('stories').append(card);
}
$('story-note').textContent = `모델: ${STORY.model}. 배치: ${STORY.placement}. 모델을 고치면 ion 재업로드와 Story 갱신이 필요합니다.`;

const viewer = createViewer($('view'), $('pick'));
setupNav({ onShow3d: () => viewer.requestRender() });
// Sidebar toggles/sliders change the scene in their own listeners; redraw after them (bubbling runs later).
for (const ev of ['change', 'input']) document.querySelector('aside').addEventListener(ev, () => viewer.requestRender());

const pBridge = loadBridge(viewer, ASSETS.bridge, GROUPS)
  .then(() => { $('load').remove(); viewer.goTo(VIEWS.iso.slice(1)); })
  .catch((e) => { console.error(e); $('load').textContent = '모델을 불러오지 못했습니다.'; });

const pOld = loadOldBridge(viewer, ASSETS.oldBridge).catch((e) => console.error('old bridge', e));

const pTerrain = loadTerrain(viewer, ASSETS.terrain, ASSETS.terrainImage);
// Project open/save. Applying waits for all layers so the toggle listeners exist.
const ready = Promise.allSettled([pBridge, pOld, pTerrain]);
const aside = document.querySelector('aside');
const msg = (t) => Object.assign($('p-msg'), { textContent: t, title: t });
$('p-save').addEventListener('click', () => {
  const data = collect(viewer, aside, ASSETS);
  download(data);
  msg(`저장함 (${data.saved.slice(0, 16).replace('T', ' ')} UTC)`);
});
$('p-open').addEventListener('click', () => $('p-file').click());
$('p-file').addEventListener('change', async (e) => {
  const f = e.target.files[0];
  e.target.value = '';
  if (!f) return;
  try {
    const data = JSON.parse(await f.text());
    document.querySelector('.modetab [data-m="m3d"]').click(); // 불러온 3D 상태가 보이도록
    msg('모델을 다 불러오면 적용합니다…');
    await ready;
    const warn = apply(data, viewer, aside, ASSETS);
    msg([`열었음: ${f.name}`, ...warn].join(' · '));
  } catch (err) {
    msg(`열지 못했습니다: ${err instanceof SyntaxError ? 'JSON 형식 오류' : err.message}`);
  }
});

pTerrain
  .then((d) => {
    $('t-info').textContent = `DEM을 도면 기초 상단 표고 평균에 맞춰 ${d.shift_m > 0 ? '+' : ''}${d.shift_m.toFixed(2)} m 옮김. 지표면(DSM) 자료라 수목·수면이 섞여 있습니다. 영상: Contains modified Copernicus Sentinel data 2026 (S2C, 2026-04-29). 지형: Copernicus DEM GLO-30.`;
    const t = $('t-tab'), hd = t.insertRow();
    for (const s of ['위치', '도면 기초', '지형(보정)', '차이']) hd.appendChild(document.createElement('th')).textContent = s;
    for (const r of d.supports) {
      const tr = t.insertRow();
      for (const v of [r.support, r.drawing_footing_top.toFixed(2), r.dem_shifted.toFixed(2), (r.residual > 0 ? '+' : '') + r.residual.toFixed(2)])
        tr.insertCell().textContent = v;
    }
  })
  .catch(() => ($('t-info').textContent = '지형을 불러오지 못했습니다.'));
