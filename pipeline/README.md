# pipeline: 모델·지형 재생성 스크립트

Python 3.10+ / `pip install -r requirements.txt`. 프로젝트 루트(app-handoff/)에서 실행한다.
출력은 `data/`에 덮어쓴다. `work/`는 내려받은 원자료와 중간 파일용(커밋하지 않음).

| 순서 | 명령 | 결과 |
|---|---|---|
| 1 | `python pipeline/build_bridge.py data/amburayan_bridge.glb` | 신설교 GLB + `_report.json` (뷰어용, X=측점) |
| 2 | `python pipeline/build_bridge.py data/amburayan_bridge_v1_ion.glb --ion 154` | 신설교 ion용 GLB(원점 교량 중앙, 방위 154° 반영) |
| 3 | `curl -o work/dem.tif https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N16_00_E120_00_DEM/Copernicus_DSM_COG_10_N16_00_E120_00_DEM.tif` | Copernicus GLO-30 DEM 타일 |
| 4 | `python pipeline/build_terrain.py work/dem.tif data` | `terrain.json`, `amburayan_terrain_v1.glb` (BRIDGE_AZ 기본 152.3) |
| 5 | `python pipeline/build_texture.py sentinel-s2-l2a-cogs/51/Q/TU/2026/4/S2C_51QTU_20260429_0_L2A/ data/terrain.json data` | `terrain_s2.jpg`, `amburayan_terrain_v2_s2.glb` |
| 6 | `python pipeline/make_stone_tex.py data/stone.jpg` / `… data/cobble.jpg cobble` / `… data/concrete.jpg concrete` | 구교 텍스처(절차 생성, 2 m 반복): 계단식 큰 돌쌓기 / A2 강돌 찰쌓기 호안 / A2 콘크리트 |
| 7 | `python pipeline/build_old_bridge.py data/amburayan_old_bridge_v1.glb data/terrain.json` | 구교 GLB, 양쪽 접속도로 80 m 포함 (stone.jpg는 스크립트 폴더 → `data/` 순으로 찾음) |
| 8 | `python pipeline/build_old_bridge.py data/amburayan_old_bridge_v1_ion.glb data/terrain.json --ion 154` | 구교 ion용 GLB (원점 교량 중앙, 방위 154° 반영; 이전 수동 변환과 같은 위치) |

검증 스크립트(선택): `scl_scan.py`(영상 구름 검사), `orient_test.py`·`ground_extract.py`·`svg_ground.py`(도면 지반선 vs DEM으로 교량 방향 판정; `pdftocairo -svg`로 일반도 13~15쪽을 `work/gd/s13.svg` 등으로 먼저 변환), `flow_check.py`(하천 흐름 방향).
