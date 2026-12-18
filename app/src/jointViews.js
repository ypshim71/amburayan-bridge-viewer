const stations = { A1: [.7, -.5], P3: [160.5, 160.5], P7: [374.5, 374.5], A2: [534.3, 535.5] };
const components = ['Steel', 'Seal', 'Concrete', 'Anchors', 'Bolts', 'Cover', 'Ribs'];

export function showJoints(model, key, visible) {
  if (!model.ready) return;
  for (const site of Object.keys(stations)) {
    for (const part of components) {
      const node = model.getNode(`EJ_${key.toUpperCase()}_${site}_${part}`);
      if (node) node.show = visible;
    }
  }
}

export function jointViews(after, go, enable) {
  const panel = document.createElement('div');
  panel.className = 'joint-panel';
  panel.innerHTML = `
    <div><strong>신축이음</strong>
      <select aria-label="신축이음 교량"><option>신설교</option><option>구교</option></select>
      <select aria-label="신축이음 위치"><option>A1</option><option selected>P3</option><option>P7</option><option>A2</option></select>
    </div>
    <div><button>이음 확대</button><button>덮개판</button><button>운전자</button><button>양교 비교</button></div>
    <small></small>`;
  after.after(panel);
  const [bridge, site] = panel.querySelectorAll('select');
  function focus(mode = 0) {
    const old = bridge.selectedIndex === 1;
    const x = stations[site.value][bridge.selectedIndex];
    const y = 36.82617639636 + x * (.0184528929944 - .00003377317194 * x);
    const z = old ? 18.37 : -1.625;
    const side = site.value === 'A1' ? 1 : -1;
    const cover = old ? 22.73 : 4.275;
    const views = [
      [[x + side * 1.32, y + 1.65, z + .52], [x, y, z]],
      [[x + side * 1.6, y + 2.1, cover + .2], [x, y, cover]],
      [[x + side * 6, y + 1.55, z + 1.7], [x, y, z + 1.7]],
      [[x - 4, y + 35, 8.65], [x, y, 8.65]],
    ];
    enable(old, mode === 3);
    go(...views[mode]);
  }
  function describe() {
    panel.querySelector('small').textContent = bridge.selectedIndex
      ? '구교 · 고무형 500 mm (추정)' : '신설교 · TC-27 치형 820 mm';
  }
  describe();
  panel.addEventListener('change', () => { describe(); focus(); });
  panel.querySelectorAll('button').forEach((button, i) => button.onclick = () => focus(i));
}
