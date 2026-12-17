// Project file: camera view + every display control in the sidebar, saved as JSON.
const FORMAT = 'amburayan-project';
const VERSION = 1;

const controlsIn = (root) => [...root.querySelectorAll('input[id]')].filter((i) => i.type === 'checkbox' || i.type === 'range');

export function collect(viewer, root, assets) {
  const r = (v) => v.toArray().map((n) => +n.toFixed(3));
  const inputs = {};
  for (const i of controlsIn(root)) inputs[i.id] = i.type === 'checkbox' ? i.checked : +i.value;
  return {
    format: FORMAT,
    version: VERSION,
    saved: new Date().toISOString(),
    assets: { bridge: assets.bridge, oldBridge: assets.oldBridge, terrain: assets.terrain },
    camera: { position: r(viewer.camera.position), target: r(viewer.controls.target) },
    inputs,
  };
}

// Returns a list of warnings; throws if the file is not a project file.
export function apply(data, viewer, root, assets) {
  if (data?.format !== FORMAT || typeof data.version !== 'number') throw new Error('프로젝트 파일 형식이 아닙니다.');
  if (data.version > VERSION) throw new Error(`더 새 버전(v${data.version})의 파일입니다.`);
  const warn = [];
  for (const k of ['bridge', 'oldBridge', 'terrain'])
    if (data.assets?.[k] && data.assets[k] !== assets[k]) warn.push(`모델 파일이 다릅니다: ${data.assets[k]} → ${assets[k]}`);

  for (const i of controlsIn(root)) {
    if (!(i.id in (data.inputs || {}))) continue;
    const v = data.inputs[i.id];
    if (i.type === 'checkbox') {
      if (i.checked === !!v) continue;
      i.checked = !!v;
      i.dispatchEvent(new Event('change'));
    } else if (Number.isFinite(+v)) {
      i.value = v;
      i.dispatchEvent(new Event('input'));
    }
  }
  const c = data.camera;
  const ok = (a) => Array.isArray(a) && a.length === 3 && a.every(Number.isFinite);
  if (ok(c?.position) && ok(c?.target)) viewer.goTo([c.position, c.target]);
  else warn.push('카메라 시점이 없어 현재 시점을 유지합니다.');
  return warn;
}

export function download(data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const a = Object.assign(document.createElement('a'), {
    href: URL.createObjectURL(blob),
    download: `amburayan_${data.saved.slice(0, 10)}.amburayan.json`,
  });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
