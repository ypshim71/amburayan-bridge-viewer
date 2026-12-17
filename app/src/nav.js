// 상단 탭: 3D 모델 → 도면(일반도·제공받은 도면) → 위치도 → 핵심 쟁점사항 → TPF 4(TPF 4·TOR).
// 3D 모델이 아닌 탭은 처음 열 때 내용을 불러온다(작도 모델·TOR 문서가 커서).
// 위치도 > Cesium 3D(#mces)는 CesiumJS가 커서 따로 처음 열 때만 불러온다.
const SUBN = { mgd: '일반도', mdwg: '제공받은 도면', mloc: '위치도', mces: 'Cesium 3D', mtpf: 'TPF 4', mtor: 'TOR' };

export function setupNav({ onShow3d }) {
  const main = document.getElementById('m3d');
  const root = document.getElementById('tproot');
  const ces = document.getElementById('mces');
  let cesium = null;
  const subsw = document.getElementById('subsw');
  const tabs = [...document.querySelectorAll('.modetab button')];
  const last = {};
  let showPane = null;

  async function show(id) {
    const is3d = id === 'm3d';
    const isCes = id === 'mces';
    main.hidden = !is3d;
    root.hidden = is3d || isCes;
    ces.hidden = !isCes;
    for (const x of subsw.querySelectorAll('button')) {
      const on = x.dataset.p === id;
      x.classList.toggle('on', on);
      x.setAttribute('aria-selected', on);
    }
    if (is3d) return onShow3d?.();
    if (isCes) {
      if (!cesium) {
        ces.innerHTML = '<p class="tp-msg" role="status">Cesium 불러오는 중…</p>';
        cesium = (async () => {
          window.CESIUM_BASE_URL = import.meta.env.BASE_URL + 'cesium/';
          const { createCesium } = await import('./cesium/scene.js');
          return createCesium(ces);
        })().catch((err) => {
          console.error(err);
          cesium = null;
          ces.innerHTML = '<p class="tp-msg" role="alert">Cesium 화면을 불러오지 못했습니다. 페이지를 새로고침(F5)해 주세요.</p>';
        });
      }
      return;
    }
    if (!showPane) {
      const wrap = document.getElementById('tpwrap');
      wrap.innerHTML = '<p class="tp-msg" role="status">불러오는 중…</p>';
      try {
        const { createTabs } = await import('./tabs/tabs.js');
        showPane = createTabs(wrap);
      } catch (err) {
        // 브라우저는 실패한 동적 import를 다시 시도하지 않으므로 새로고침을 안내한다.
        console.error(err);
        wrap.innerHTML = '<p class="tp-msg" role="alert">탭 내용을 불러오지 못했습니다. 페이지를 새로고침(F5)해 주세요.</p>';
        return;
      }
    }
    showPane(id);
    // Cesium ion Story 카드(config.js STORIES)를 위치도 정보란의 자리(#locstoryslot)로 옮긴다
    const slot = document.getElementById('locstoryslot');
    const st = document.getElementById('locstories');
    if (slot && st.parentElement !== slot) { slot.append(st); st.hidden = false; }
    root.scrollTop = 0;
  }

  for (const b of tabs) {
    b.addEventListener('click', () => {
      for (const x of tabs) {
        const on = x === b;
        x.classList.toggle('on', on);
        x.setAttribute('aria-selected', on);
      }
      const g = (b.dataset.g || b.dataset.m).split(',');
      subsw.hidden = g.length < 2;
      subsw.innerHTML = g.length < 2 ? '' : g.map((p) => `<button type="button" role="tab" data-p="${p}">${SUBN[p]}</button>`).join('');
      show(last[b.dataset.m] || g[0]);
    });
  }
  subsw.addEventListener('click', (e) => {
    const x = e.target.closest('button[data-p]');
    if (!x) return;
    last[tabs.find((t) => t.classList.contains('on')).dataset.m] = x.dataset.p;
    show(x.dataset.p);
  });
}
