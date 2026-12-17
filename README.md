# 암부라얀교 외형 3D 모델 · 웹앱

DPWH RO I 일반도(C.Y. 2025, Amburayan River 신설교)를 기준으로 만든 외형 BIM 모델과 three.js 웹 뷰어입니다.

## 빠른 시작
```bash
cd app
npm install
npm run dev        # http://localhost:5173 (data/ 폴더를 정적 파일로 제공)
npm run build      # app/dist/ 에 배포용 빌드
```

## 폴더
| 폴더 | 내용 |
|---|---|
| `app/` | Vite + three.js 웹앱 (뷰어). `src/config.js`에 자산 경로·부재 그룹·시점 |
| `data/` | GLB 모델(신설교·구교·지형), terrain.json, 위성 영상, 표고 비교 CSV |
| `pipeline/` | 모델·지형을 다시 만드는 Python 스크립트 (`pipeline/README.md`) |
| `docs/` | 일반도 PDF, Cesium ion 배치값 |

자세한 좌표 규칙·결정 이력·주의점은 `CLAUDE.md`를 보세요.
