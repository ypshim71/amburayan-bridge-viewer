import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

// Scene, camera, controls, render loop and click-to-inspect.
export function createViewer(container, pickBox) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  container.prepend(renderer.domElement);
  renderer.domElement.setAttribute('role', 'img');
  renderer.domElement.setAttribute('aria-label',
    '암부라얀교 3D 모델. 끌어서 회전, 휠로 확대, 부재를 누르면 속성 표시. 키보드는 사이드바의 시점 버튼을 사용하세요.');
  pickBox.setAttribute('aria-live', 'polite');

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(40, 1, 0.5, 8000);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;

  scene.add(new THREE.HemisphereLight(0xffffff, 0x888877, 1.6));
  const sun = new THREE.DirectionalLight(0xffffff, 1.6);
  sun.position.set(200, 300, 250);
  scene.add(sun);
  const grid = new THREE.GridHelper(700, 70, 0x999999, 0xbbbbbb);
  grid.position.set(267.5, 15, 0);
  scene.add(grid);

  const pickable = [];

  // Render on demand: only when the camera moves or something calls requestRender().
  // OrbitControls fires 'change' while damping settles, which keeps frames coming until it stops.
  let pending = false;
  function render() {
    pending = false;
    controls.update();
    renderer.render(scene, camera);
  }
  function requestRender() {
    if (pending) return;
    pending = true;
    requestAnimationFrame(render);
  }
  controls.addEventListener('change', requestRender);

  function resize() {
    const w = container.clientWidth, h = container.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    requestRender();
  }
  new ResizeObserver(resize).observe(container);

  function goTo([pos, target]) {
    camera.position.set(...pos);
    controls.target.set(...target);
    controls.update();
    requestRender();
  }

  // click (not drag) shows the hit object's name and glTF extras
  const ray = new THREE.Raycaster(), mv = new THREE.Vector2();
  let down = null;
  renderer.domElement.addEventListener('pointerdown', (e) => (down = [e.clientX, e.clientY]));
  renderer.domElement.addEventListener('pointerup', (e) => {
    if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return;
    const b = renderer.domElement.getBoundingClientRect();
    mv.set(((e.clientX - b.left) / b.width) * 2 - 1, -((e.clientY - b.top) / b.height) * 2 + 1);
    ray.setFromCamera(mv, camera);
    const hit = ray.intersectObjects(pickable.filter((m) => m.visible), false)[0];
    pickBox.textContent = '';
    if (!hit) return;
    const x = Object.assign(document.createElement('button'), { type: 'button', className: 'x', textContent: '×' });
    x.setAttribute('aria-label', '속성 창 닫기');
    x.addEventListener('click', () => (pickBox.textContent = ''));
    const o = hit.object, ud = { ...(o.parent?.userData || {}), ...o.userData };
    const s = document.createElement('strong');
    s.textContent = o.name || o.parent?.name || '';
    pickBox.append(s);
    for (const [k, v] of Object.entries(ud)) {
      if (k === 'name') continue;
      const d = document.createElement('div');
      d.textContent = `${k}: ${typeof v === 'object' ? JSON.stringify(v) : v}`;
      pickBox.append(d);
    }
    const d = document.createElement('div');
    d.textContent = `X ${hit.point.x.toFixed(2)} · 표고 ${hit.point.y.toFixed(2)} m · Z ${hit.point.z.toFixed(2)}`;
    pickBox.append(d, x);
  });
  addEventListener('keydown', (e) => { if (e.key === 'Escape') pickBox.textContent = ''; });

  requestRender();

  return { scene, camera, controls, grid, pickable, goTo, requestRender };
}
