import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const loader = new GLTFLoader();

function meshesOf(root) {
  const out = [];
  root.traverse((o) => {
    if (o.isMesh) {
      o.material.side = THREE.DoubleSide;
      out.push(o);
    }
  });
  return out;
}

const typeOf = (m) => m.userData.type || m.parent?.userData?.type;

// New bridge: one checkbox per group of element types.
export async function loadBridge(viewer, url, groups) {
  const gltf = await loader.loadAsync(url);
  const meshes = meshesOf(gltf.scene);
  viewer.pickable.push(...meshes);
  viewer.scene.add(gltf.scene);
  viewer.requestRender();
  for (const g of groups) {
    document.getElementById('g-' + g.k).addEventListener('change', (e) => {
      for (const m of meshes) if (g.t.includes(typeOf(m))) m.visible = e.target.checked;
    });
  }
  return meshes;
}

// Existing (2009) bridge: whole-bridge toggle + street-light toggle.
export async function loadOldBridge(viewer, url) {
  const gltf = await loader.loadAsync(url);
  const lights = [], body = [];
  for (const m of meshesOf(gltf.scene)) {
    (/StreetLight|Luminaire|SolarPanel/.test(typeOf(m) + m.name) ? lights : body).push(m);
    if (typeOf(m) === 'Luminaire') {
      m.material.emissive = new THREE.Color(0xfff2c0);
      m.material.emissiveIntensity = 0.8;
    }
  }
  viewer.pickable.push(...lights, ...body);
  viewer.scene.add(gltf.scene);
  viewer.requestRender();
  const $ = (i) => document.getElementById(i);
  const sync = () => {
    const on = $('g-old').checked;
    body.forEach((m) => (m.visible = on && (typeOf(m) !== 'ExpansionJoint' || $('g-joint').checked)));
    lights.forEach((m) => (m.visible = on && $('g-light').checked));
  };
  $('g-joint').addEventListener('change', sync);
  $('g-old').addEventListener('change', sync);
  $('g-light').addEventListener('change', sync);
}

// Terrain: regular grid from terrain.json (h indexed i*nz+j), Sentinel-2 texture, contour lines.
export async function loadTerrain(viewer, url, imageUrl) {
  const d = await (await fetch(url)).json();
  const { nx, nz, x0, z0, step, h } = d;
  const pos = new Float32Array(nx * nz * 3), uv = new Float32Array(nx * nz * 2);
  for (let i = 0; i < nx; i++)
    for (let j = 0; j < nz; j++) {
      const k = i * nz + j;
      pos.set([x0 + i * step, h[k], z0 + j * step], k * 3);
      uv.set([i / (nx - 1), j / (nz - 1)], k * 2);
    }
  const idx = [];
  for (let i = 0; i < nx - 1; i++)
    for (let j = 0; j < nz - 1; j++) {
      const a = i * nz + j, b = a + nz;
      idx.push(a, a + 1, b + 1, a, b + 1, b);
    }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  geo.setIndex(idx);
  geo.computeVertexNormals();

  const mat = new THREE.MeshLambertMaterial({
    color: 0xffffff, side: THREE.DoubleSide, transparent: true, opacity: 0.85,
    polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1,
  });
  new THREE.TextureLoader().load(imageUrl, (tx) => {
    tx.flipY = false;
    tx.colorSpace = THREE.SRGBColorSpace;
    tx.anisotropy = 8;
    mat.map = tx;
    mat.needsUpdate = true;
    viewer.requestRender();
  }, undefined, () => { mat.color.set('#b9b5a8'); viewer.requestRender(); });

  const mesh = new THREE.Mesh(geo, mat);
  mesh.name = 'Terrain';
  mesh.userData = { type: 'Terrain', source: d.source, shift_m: d.shift_m };
  viewer.scene.add(mesh);
  viewer.pickable.push(mesh);
  viewer.grid.visible = false;

  const contours = new THREE.Group();
  for (const major of [false, true]) {
    const p = [];
    for (const s of d.contours) {
      if (s.major !== major) continue;
      const a = s.xz;
      for (let q = 0; q + 3 < a.length; q += 2) p.push(a[q], s.h + 0.08, a[q + 1], a[q + 2], s.h + 0.08, a[q + 3]);
    }
    const lg = new THREE.BufferGeometry();
    lg.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    contours.add(new THREE.LineSegments(lg, new THREE.LineBasicMaterial({
      color: major ? 0x3d3a33 : 0x6b665c, transparent: true, opacity: major ? 0.9 : 0.5,
    })));
  }
  viewer.scene.add(contours);
  viewer.requestRender();

  const $ = (i) => document.getElementById(i);
  $('t-on').addEventListener('change', (e) => {
    mesh.visible = e.target.checked;
    contours.visible = e.target.checked && $('t-ct').checked;
  });
  $('t-ct').addEventListener('change', (e) => (contours.visible = e.target.checked && $('t-on').checked));
  $('t-op').addEventListener('input', (e) => {
    mat.opacity = +e.target.value;
    mat.depthWrite = +e.target.value > 0.95;
  });
  return d;
}
