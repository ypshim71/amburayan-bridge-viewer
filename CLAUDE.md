# CLAUDE.md — 암부라얀교 외형 3D 모델 웹앱

사용자와는 한국어로 소통한다. 수정 전에는 계획을 먼저 말하고 승인을 받는다. 수정 후에는 결과, 변경 파일, 테스트 결과, 남은 제한사항을 짧게 보고한다.

## 목적
DPWH Region I 일반도(`docs/general_design.pdf`, Construction of New Bridge across Amburayan River, Sudipen, La Union, 535 m)를 기준으로 만든 **외형 모델**(철근·볼트·보강재 없음)을 웹에서 검토하는 앱. 기존교(2009)는 도면 없이 현장 사진으로 추정한 모델이다.

## 구조
- `app/` Vite + three.js. `src/config.js`(자산 경로, 부재 그룹, 카메라 시점), `src/viewer.js`(장면·카메라·클릭 속성), `src/layers.js`(신설교·구교·지형 로더), `src/main.js`(UI 연결). `vite.config.js`의 `publicDir: '../data'`로 data/를 정적 제공.
- 상단 탭(`src/nav.js`): 3D 모델 → 도면(일반도·제공받은 도면) → 위치도 → 핵심 쟁점사항 → TPF 4(TPF 4·TOR). 3D 외 탭은 `src/tabs/`(`tabs.js`, `panes.html`, `tabs.css`, `model.js`)를 처음 열 때 동적 import. 이 내용은 아티팩트 "Amburayan 교량 3D·일반도·위치도 (Copy)"에서 옮긴 것으로, 일반도는 앱 GLB가 아닌 `tabs/model.js`(아티팩트 파라미터 모델 v17)로 그린다 → 형상은 두 모델을 따로 맞춰야 함. 2026-12-18부터 `tabs/model.js`도 X=0이 교대 A(북쪽 Tagudin)이고, 위치·중심 좌표·방위·A/B 끝·구교 간격·표고 기준 같은 사실값은 `config.js` `FACTS` 한 곳에서 3D 사이드바·일반도·위치도가 함께 읽는다(값을 바꿀 때 여기도 갱신). 일반도·지형평면도는 아직 DEM 원표고라 화면에 ⚠ 표시. `tabs.css`는 `.tp-root` 아래로 범위 제한. 이미지는 `data/img/`(도면 `dwg/`, `tpf4/`, 위치도 사진; `gmap.jpg`는 Google 지도 캡처라 링크 카드 배경으로만 사용).
- 위치도 탭 하위 `Cesium 3D`(`src/cesium/scene.js`, 처음 열 때만 CesiumJS 로드): `data/*_ion.glb`를 직접 읽어 `config.js` `CESIUM` 배치값(ion과 같음)으로 놓는다 → 모델 재생성 후 새로고침만으로 반영(ion Story는 따로 갱신). GLB 축: Y-up, +X 동·+Z 남(`upAxis Y, forwardAxis X`). Cesium 정적 파일은 `vite.config.js` 플러그인이 `/cesium/`으로 제공·복사. 배경 토큰은 `app/.env.local`의 `VITE_CESIUM_ION_TOKEN`(읽기 전용, 빌드에 포함됨; 예시 `app/.env.example`). 토큰이 없으면 배경 없이 모델만.
- `data/` 산출물. 앱은 `amburayan_bridge.glb`, `amburayan_old_bridge_v1.glb`, `terrain.json`, `terrain_s2.jpg`를 읽는다. `*_ion.glb`는 Cesium ion 업로드용.
- `pipeline/` 재생성 스크립트(Python, trimesh). 실행 순서는 `pipeline/README.md`.
- 부재 메타데이터는 glTF node extras → three.js `userData`(`type`, `station`, `top_el`, `basis` 등). 부재 그룹 토글은 `userData.type`으로 나눈다.

## 좌표 규칙 (모든 파일 공통)
- 단위 m. **X** = 측점 STA 0+467.200(A 교대 배벽 뒷면)에서의 거리, **Y** = 표고, **Z** = 교축 직각. 
- **+Z = A→B 진행 방향 오른쪽 = 서남서 = 하류 = 자전거도로 쪽 = 구교 쪽.**
- 경간 53.5 m × 10, 종점 X = 535 (STA 1+002.200). 교량 중앙 X = 267.5.
- **방향 확정(2026-12-17):** A(시점) = 북쪽 Tagudin, B(종점) = 남쪽 Sudipen, A→B 방위 약 152.3°. 근거는 도면 방위표와 지형 검증(도면 입면 지반선 vs DEM 상관 0.47, 반대 방향은 −0.15). 도면의 "TO MANILA / TO VIGAN" 표기는 오기로 판단(설계사 확인 필요).
- 하천은 동북동 → 서남서로 흐름(수면 경사 약 3 m/km, 하구는 서쪽 Tagudin 해안).

## Cesium ion 배치 (두 자산 공통)
경도 120.4627941274, 위도 16.912144535, 높이 39.40 m(EGM96 N 반영), Heading −1.7°. ion용 GLB는 원점=교량 중앙(X 267.5), 방위 154° 미리 반영. 자산 ID: 신설교 6262182, 구교 6263295(2026-12-17 업로드, 같은 배치값). 토큰은 코드나 저장소에 넣지 말 것(읽기 전용 토큰만, 환경 변수로).

## 모델 가정과 알려진 문제
- 종단도가 없어 받침 표고에 맞춘 포물선 종단을 가정. 면진받침(TC-17: 1형 321 mm P1·P2·P4·P5·P6·P8·P9 / 3형 386 mm A1·A2·P3·P7)은 도면 높이 고정, 잔차 ±0.19 m는 받침대 또는 교각 상단 묻힘으로 처리.
- 교대 배벽 상단은 도면보다 약 0.8 m 낮게 노면에 맞춰 자름. 거더 상세 시트가 "ONGOING REVISION"이라 헌치는 근사.
- 표지 측점(0+467.465 ~ 1+005.165)과 일반도(0+467.200) 불일치.
- 도면 표고가 DEM보다 평균 약 9.46 m 높음 → 지형을 +9.46 m 일괄 이동. 도면 표고 기준(BM) 미확인, ion 높이가 약 9.5 m 떠 있을 수 있음.
- 신설교가 구교의 상류에 놓인다는 것(중심선 간격 18.37 m)은 참고 자료와 위성 영상 맞춤에 따른 배치이며 도면 근거는 없음.
- 구교: 강판형 2주(±3.0 m, 높이 2.4 m), 폭 10 m, 가로보, 역T 교대, 2단 사면보호공(돌 텍스처), 가로등 양측 엇갈림 26.75 m — 모두 사진 추정.
- 구교 접속도로(2026-12-18 추가, 사진·가정): 양쪽 80 m 직선(교축 연장, 실제 북쪽은 마을로 휘어짐), 2×3.35 m 차로 + 2.0 m 갓길, 노면은 교량 끝 높이로 수평, 흙 성토 1:1.5(DEM 30 m 기준이라 대략). 신설교 쪽 비탈 끝은 Z ≥ 9 m로 제한하고 넘으면 옹벽 가정(남쪽 A2). 교량 끝 검정·흰 띠 끝블록, W형 가드레일 30 m. 북쪽은 DEM 지반이 노면보다 높아 도로가 지형에 일부 묻힘. ion 구교 자산 6263295는 접속도로 이전 버전 → 다시 올려야 함.
- 구교 종점 A2(2026-12-18, 현장 사진 1장 기준): 교대 앞 강변 경사 호안벽(강돌 찰쌓기 1:1, 상단 = 받침면 −0.6 m, 하류 쪽 Z = 27.9~47.9 m, 범위는 가정) + 콘크리트 마루 0.6×0.5 m + 뒤채움 흙, 교대 바로 뒤 8 m 성토 비탈은 강돌 덮개, 교대 벽은 콘크리트 텍스처. 텍스처는 `make_stone_tex.py`로 절차 생성(사진은 저작권상 텍스처로 쓰지 않음). A1은 사진이 없어 그대로. 3D 시점 "구교 교대 A2" 추가.

## 데이터 출처·표기
지형: Copernicus DEM GLO-30. 영상: "Contains modified Copernicus Sentinel data 2026" (S2C 2026-04-29) — 화면에 출처 표기 유지. Google 지도/영상은 약관상 텍스처로 쓰지 않는다.

## 명령
- 앱: `cd app && npm install && npm run dev` / `npm run build`
- 모델 재생성: `pipeline/README.md`
