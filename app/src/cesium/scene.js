// 위치도 > Cesium 3D. ion용 GLB(data/*_ion.glb)를 직접 읽어 ion 자산과 같은 배치값으로 놓는다.
// 모델을 다시 만들면 새로고침만으로 반영된다(ion 재업로드·Story 갱신 불필요).
// CESIUM_BASE_URL은 이 모듈을 import하기 전에 nav.js가 정한다.
import { jointViews, showJoints } from '../jointViews.js';
import * as Cesium from 'cesium';
import 'cesium/Build/Cesium/Widgets/widgets.css';
import { CESIUM as C } from '../config.js';

const BASE = import.meta.env.BASE_URL;
const TOKEN = import.meta.env.VITE_CESIUM_ION_TOKEN || '';
const D = Cesium.Math.toRadians;

export function createCesium(root) {
  root.innerHTML = `
<div class="ces-view"></div>
<div class="ces-ui" role="group" aria-label="Cesium 3D 설정">
  <h2>Cesium 3D</h2>
  <div class="ces-row" id="ces-models"><label><input type="checkbox" id="ces-joints" checked> 신축이음</label></div>
  <label class="ces-f">배경 <select id="ces-bg"></select></label>
  <label class="ces-f">높이 <select id="ces-h">
    <option value="${C.height}">${C.height.toFixed(2)} m (ion과 같음)</option>
    <option value="${C.heightBM}">${C.heightBM.toFixed(2)} m (도면 표고 −9.46 m)</option>
  </select></label>
  <div class="ces-row" id="ces-views"></div>
  <p class="ces-note" id="ces-msg" role="status"></p>
  <p class="ces-note">경도 ${C.lon}, 위도 ${C.lat}, Heading ${C.heading}°. 모델: data/*_ion.glb 직접 로드.</p>
</div>`;
  const $ = (s) => root.querySelector(s);
  const msg = (t) => ($('#ces-msg').textContent = t);

  if (TOKEN) Cesium.Ion.defaultAccessToken = TOKEN;
  const viewer = new Cesium.Viewer($('.ces-view'), {
    baseLayer: TOKEN ? Cesium.ImageryLayer.fromWorldImagery() : false,
    terrain: TOKEN ? Cesium.Terrain.fromWorldTerrain() : undefined,
    animation: false, timeline: false, geocoder: false, baseLayerPicker: false, homeButton: false,
    sceneModePicker: false, navigationHelpButton: false, fullscreenButton: false,
    infoBox: false, selectionIndicator: false,
  });
  const scene = viewer.scene;
  scene.globe.baseColor = Cesium.Color.fromCssColorString('#5b5e58');
  scene.globe.depthTestAgainstTerrain = true;

  // 모델 행렬: ENU(원점, Heading). GLB는 Y-up이며, +X → 동, +Z → 남으로 놓는다(ion 3D Tiles 변환과 같음).
  let height = C.height;
  const frame = () => Cesium.Transforms.headingPitchRollToFixedFrame(
    Cesium.Cartesian3.fromDegrees(C.lon, C.lat, height), new Cesium.HeadingPitchRoll(D(C.heading), 0, 0));
  // 교량 좌표(X 측점 거리, Y 표고, Z 교축 직각) → 지구 고정 좌표
  const th = D(90 - C.glbBearing);
  const world = ([x, y, z]) => {
    const lx = x - 267.5;
    const gx = lx * Math.cos(th) + z * Math.sin(th);
    const gz = -lx * Math.sin(th) + z * Math.cos(th);
    return Cesium.Matrix4.multiplyByPoint(frame(), new Cesium.Cartesian3(gx, -gz, y), new Cesium.Cartesian3());
  };

  const models = {};
  let google = null;
  let apronMask = null;
  const syncMask = () => {
    if (apronMask) apronMask.enabled = !!models.old?.show;
  };
  async function maskOldApron(tiles) {
    if (!Cesium.ClippingPolygonCollection.isSupported(scene)) return;
    // 구교 A1·A2 앞성토 자리(build_old_bridge.py --ion 이 만든 old_a1/a2_mask.json). 없는 파일은 건너뛴다.
    const rings = await Promise.all(['old_a1_mask.json', 'old_a2_mask.json'].map((f) =>
      fetch(BASE + f).then((r) => (r.ok ? r.json() : null)).catch(() => null)));
    if (viewer.isDestroyed() || tiles.isDestroyed()) return;
    const polygons = rings.filter(Boolean).map((ring) =>
      new Cesium.ClippingPolygon({ positions: ring.map(([x, z]) => world([x, 0, z])) }));
    if (!polygons.length) return;
    apronMask = new Cesium.ClippingPolygonCollection({ polygons });
    tiles.clippingPolygons = apronMask;
    syncMask();
  }
  const box = $('#ces-models');
  for (const m of C.models) {
    box.insertAdjacentHTML('beforeend', `<label><input type="checkbox" data-k="${m.k}" checked> ${m.n}</label>`);
    Cesium.Model.fromGltfAsync({
      url: BASE + m.url.replace(/^\//, ''), modelMatrix: frame(),
      upAxis: Cesium.Axis.Y, forwardAxis: Cesium.Axis.X,
    }).then((model) => {
      model.show = box.querySelector(`[data-k="${m.k}"]`).checked;
      models[m.k] = scene.primitives.add(model);
      const syncJoints = () => showJoints(model, m.k, $('#ces-joints').checked);
      if (model.ready) syncJoints();
      else model.readyEvent.addEventListener(syncJoints);
      $('#ces-joints').addEventListener('change', syncJoints);
      syncMask();
    }).catch((e) => { console.error(e); msg(`${m.n} 모델을 불러오지 못했습니다: ${m.url}`); });
  }
  box.addEventListener('change', (e) => {
    const mdl = models[e.target.dataset.k];
    if (mdl) mdl.show = e.target.checked;
    syncMask();
  });

  $('#ces-h').addEventListener('change', (e) => {
    height = +e.target.value;
    for (const mdl of Object.values(models)) mdl.modelMatrix = frame();
  });

  // 배경: Google 실사 3D(지구 숨김) / 지형 + 위성 영상. 토큰이 없으면 배경 없이 모델만.
  const bg = $('#ces-bg');
  if (!TOKEN) {
    bg.innerHTML = '<option>없음 (토큰 미설정)</option>';
    bg.disabled = true;
    msg('배경을 보려면 app/.env.local 에 VITE_CESIUM_ION_TOKEN(읽기 전용 토큰)을 넣고 개발 서버를 다시 시작하세요.');
  } else {
    bg.innerHTML = '<option value="google">Google 실사 3D</option><option value="terrain">지형 + 위성 영상</option>';
    const setBg = async (v) => {
      if (v === 'google' && !google) {
        try {
          google = scene.primitives.add(await Cesium.createGooglePhotorealistic3DTileset({ onlyUsingWithGoogleGeocoder: true }));
          maskOldApron(google).catch(() => console.warn("A1 terrain mask unavailable"));
        } catch (e) { console.error(e); msg('Google 실사 3D를 불러오지 못했습니다. 지형 + 위성 영상으로 바꿉니다.'); bg.value = 'terrain'; v = 'terrain'; }
      }
      if (google) google.show = v === 'google';
      scene.globe.show = v !== 'google';
    };
    bg.addEventListener('change', () => setBg(bg.value));
    setBg('google');
  }

  // 시점
  const fly = (v, dur = 1.5) => {
    const eye = world(v.eye);
    const dir = Cesium.Cartesian3.normalize(Cesium.Cartesian3.subtract(world(v.at), eye, new Cesium.Cartesian3()), new Cesium.Cartesian3());
    const n = scene.globe.ellipsoid.geodeticSurfaceNormal(eye, new Cesium.Cartesian3());
    const right = Cesium.Cartesian3.normalize(Cesium.Cartesian3.cross(dir, n, new Cesium.Cartesian3()), new Cesium.Cartesian3());
    const up = Cesium.Cartesian3.cross(right, dir, new Cesium.Cartesian3());
    viewer.camera.flyTo({ destination: eye, orientation: { direction: dir, up }, duration: dur });
  };
  const vb = $('#ces-views');
  C.views.forEach((v, i) => vb.insertAdjacentHTML('beforeend', `<button type="button" data-i="${i}">${v.n}</button>`));
  vb.addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) fly(C.views[+b.dataset.i]); });
  jointViews(vb, (eye, at) => fly({ eye, at }, .6), (old, both) => {
    if (!$('#ces-joints').checked) $('#ces-joints').click();
    for (const el of box.querySelectorAll('[data-k]')) {
      if ((both || el.dataset.k === (old ? 'old' : 'new')) && !el.checked) el.click();
    }
  });
  fly(C.views[0], 0);

  return { viewer, world };
}
