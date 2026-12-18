// Asset paths (served from ../data via vite publicDir) and UI presets.
export const ASSETS = {
  bridge: '/amburayan_bridge.glb',
  oldBridge: '/amburayan_old_bridge_v1.glb',
  terrain: '/terrain.json',
  terrainImage: '/terrain_s2.jpg',
};

// Toggle groups for the new bridge, by glTF extras "type".
export const GROUPS = [
  { k: 'joint', n: '신축이음 (양교)', t: ['ExpansionJoint'], c: '#536879' },
  { k: 'pile', n: '말뚝', t: ['BoredPile'], c: '#736e66' },
  { k: 'found', n: '기초', t: ['Footing'], c: '#8c8780' },
  { k: 'sub', n: '교각·교대', t: ['WallPier', 'Breastwall', 'Backwall', 'Wingwall'], c: '#b8b8b3' },
  { k: 'brg', n: '받침·전단키', t: ['SeismicIsolator', 'IsolatorPlate', 'BearingPedestal', 'ShearBlock'], c: '#262626' },
  { k: 'gir', n: '강거더', t: ['SteelPlateGirder'], c: '#2e5c9e' },
  { k: 'cf', n: '가로 브레이싱(CF-1·CF-2)', t: ['CrossFrame'], c: '#4f7cc0' },
  { k: 'deck', n: '바닥판', t: ['DeckSlab'], c: '#cccbc7' },
  { k: 'pave', n: '아스팔트·차선', t: ['AsphaltWearingSurface', 'LaneMarking'], c: '#38383a' },
  { k: 'bar', n: '방호벽·난간', t: ['JerseyBarrierR9', 'ParapetR8', 'SteelRailing'], c: '#e0e0db' },
];

// Cesium ion Stories slide links, shown as cards in the 위치도 tab (nav.js moves #locstories there).
// url: Story 공개 링크(…/stories/viewer/?id=…#slide-id-…). 비어 있으면 '링크 미설정'으로 표시.
// img: data/ 안의 썸네일 경로(선택). 모델 수정 시 ion 재업로드와 Story 갱신 필요.
export const STORY = {
  model: '신설교 amburayan_bridge_v1_ion.glb (자산 6262182) + 구교 amburayan_old_bridge_v1_ion.glb (자산 6263295)',
  placement: 'Heading −1.7°, 높이 39.40 m (도면 BM 미확인: 약 9.5 m 떠 있을 수 있음)',
};
const STORY_URL = 'https://ion.cesium.com/stories/viewer/?id=a05e0e83-1ef5-404d-9d18-0d66159d900e';
export const STORIES = [
  { n: '전경', d: '위에서 본 신설교·기존교와 하천', url: `${STORY_URL}#slide-id-472155`, img: '' },
  { n: '시점', d: '현재 전경과 같은 카메라(시점 재저장 필요)', url: `${STORY_URL}#slide-id-472156`, img: '' },
  { n: '입면', d: '남쪽 Sudipen에서 북쪽을 본 조감', url: `${STORY_URL}#slide-id-472157`, img: '' },
];

// 위치도 > Cesium 3D: ion용 GLB를 앱에서 직접 읽어 ion과 같은 배치값으로 놓는다(모델을 다시 만들면 새로고침만으로 반영).
// GLB: 원점 = 교량 중앙(X 267.5), 방위 154° 반영(rotY(90−154°)). 높이는 타원체고(EGM96 N 반영).
// 토큰: app/.env.local 의 VITE_CESIUM_ION_TOKEN(읽기 전용). 빌드 결과에 들어가므로 쓰기 권한 토큰 금지.
// 탭 공통 사실값. 3D 사이드바·일반도·위치도가 모두 여기서 읽는다(값을 고칠 때는 CLAUDE.md도 함께).
export const FACTS = {
  site: 'Tagudin, Ilocos Sur ↔ Sudipen, La Union (Region I)',
  center: { lat: 16.912144535, lon: 120.4627941274 }, // 신설교 중심(X 267.5) = ion 배치값
  bearing: 152.3, // A→B 방위(°)
  endA: 'Tagudin (북쪽)',
  endB: 'Sudipen, La Union (남쪽)',
  spacing: 18.37, // 신설교–구교 중심 간격(m), 구교가 하류(+Z)
  spacingBasis: '위성 영상 맞춤 가정, 도면 근거 없음',
  widthNew: 12.15,
  widthOld: 9.7,
  datumShift: 9.46, // 도면 표고 − DEM 평균(m)
  directionNote: "도면의 'TO MANILA / TO VIGAN' 표기는 오기로 판단, 설계사 확인 필요",
};
FACTS.gap = +(FACTS.spacing - FACTS.widthNew / 2 - FACTS.widthOld / 2).toFixed(3);

export const CESIUM = {
  lon: FACTS.center.lon,
  lat: FACTS.center.lat,
  height: 39.40,
  heightBM: 29.94, // 도면 표고 − DEM 평균차 9.46 m 보정(검토용)
  heading: -1.7,
  glbBearing: 154,
  models: [
    { k: 'new', n: '신설교', url: '/amburayan_bridge_v1_ion.glb' },
    { k: 'old', n: '구교(사진 추정)', url: '/amburayan_old_bridge_v1_ion.glb' },
  ],
  // 시점: 교량 좌표(X 측점 거리, Y 표고, Z 교축 직각, +Z = 구교 쪽)의 카메라 위치 → 바라볼 점
  views: [
    { n: '전경', eye: [-260, 330, -420], at: [267.5, 25, 0] },
    { n: '평면(위)', eye: [267.5, 750, 40], at: [267.5, 30, 0] },
    { n: '운전자', eye: [3, 38.3, 0.5], at: [140, 38.6, 0.5] },
    { n: '입면(하류)', eye: [267.5, 40, 520], at: [267.5, 25, 0] },
    { n: '교대 A1', eye: [-70, 45, 60], at: [10, 30, 0] },
    { n: '구교 A1 상류측', eye: [11, 51, 9], at: [-1, 32, 10] },
    { n: '구교 A1 압성토', eye: [18, 48, 46], at: [-3, 32, 25] },
    { n: '구교 A2 앞성토', eye: [517, 48.2, 46], at: [538, 32.2, 25] },
    { n: '구교 A2 소단 연장', eye: [552, 40, 56], at: [512, 29, 18] },
    { n: 'A1 상류 가드레일', eye: [-8.5, 39.017, 15.92], at: [-4.1, 37.337, 13.73] },
    { n: 'A1 하류 가드레일', eye: [-8.5, 39.017, 20.82], at: [-4.1, 37.337, 23.01] },
    { n: 'A2 상류 가드레일', eye: [543.5, 39.22, 15.92], at: [539.1, 37.54, 13.73] },
    { n: 'A2 하류 가드레일', eye: [543.5, 39.22, 20.82], at: [539.1, 37.54, 23.01] },
    { n: '구교 A1 기념비', eye: [-20, 38.4, 22.9], at: [-4, 37.3, 23.6] },
    { n: '구교 A2 기념비', eye: [555.5, 38.6, 22.9], at: [539.5, 37.5, 23.6] },
  ],
};

// Camera presets: [position, target] in model coords.
export const VIEWS = {
  iso: ['전체', [-120, 160, 220], [267.5, 30, 0]],
  side: ['측면', [267.5, 35, 520], [267.5, 25, 0]],
  pier: ['교각 P5', [245, 48, 40], [267.5, 30, 0]],
  abut: ['교대 A1', [-30, 45, 30], [2, 32, 0]],
  terr: ['지형 전체', [-420, 420, 620], [267.5, 20, 0]],
  pair: ['신·구교', [190, 50, -45], [250, 32, 10]],
  obrg: ['구교 받침', [261, 33.6, 26], [267.5, 35.6, 21.4]],
  ostop: ['구교 받침 스토퍼', [264.6, 36.75, 17.9], [267.5, 36.3, 16.1]],
  ngap: ['신설교 P3 거더 분리', [156.2, 35.4, 9.2], [160.5, 36.6, 4.6]],
  ogap: ['구교 P3 거더 분리', [156.2, 35.2, 25.8], [160.5, 36.4, 21]],
  abuts: ['신·구 교대 A1', [28, 44, -22], [0, 32, 9]],
  oa2: ['구교 교대 A2', [503, 37, 62], [534, 32, 26]],
  oa1Upstream: ['구교 A1 상류측', [11, 51, 9], [-1, 32, 10]],
  oa1Revetment: ['구교 A1 압성토', [18, 48, 46], [-3, 32, 25]],
  oa2Fill: ['구교 A2 앞성토', [517, 48.2, 46], [538, 32.2, 25]],
  oa2Proj: ['구교 A2 소단 연장', [552, 40, 56], [512, 29, 18]],
  railA1Up: ['A1 상류 가드레일', [-8.5, 39.017, 15.92], [-4.1, 37.337, 13.73]],
  railA1Down: ['A1 하류 가드레일', [-8.5, 39.017, 20.82], [-4.1, 37.337, 23.01]],
  railA2Up: ['A2 상류 가드레일', [543.5, 39.22, 15.92], [539.1, 37.54, 13.73]],
  railA2Down: ['A2 하류 가드레일', [543.5, 39.22, 20.82], [539.1, 37.54, 23.01]],
  monA1: ['구교 A1 기념비', [-20, 38.4, 22.9], [-4, 37.3, 23.6]],
  monA2: ['구교 A2 기념비', [555.5, 38.6, 22.9], [539.5, 37.5, 23.6]],
};
