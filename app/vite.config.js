import { defineConfig } from 'vite';
import { cpSync, createReadStream, existsSync, statSync } from 'node:fs';
import { extname, join, normalize } from 'node:path';

// CesiumJS needs its static runtime files (Workers, Assets, ThirdParty, Widgets) under CESIUM_BASE_URL.
// Dev: serve them from node_modules; build: copy them into dist/cesium (nav.js sets window.CESIUM_BASE_URL).
const CESIUM_SRC = 'node_modules/cesium/Build/Cesium';
const CESIUM_URL = '/cesium/';
const MIME = { '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.wasm': 'application/wasm', '.xml': 'application/xml' };

function cesiumStatic() {
  let outDir = 'dist';
  return {
    name: 'cesium-static',
    configResolved(c) { outDir = c.build.outDir; },
    configureServer(server) {
      server.middlewares.use(CESIUM_URL, (req, res, next) => {
        const rel = normalize(decodeURIComponent(req.url.split('?')[0])).replace(/^([/\\])+/, '');
        const file = join(CESIUM_SRC, rel);
        if (rel.startsWith('..') || !existsSync(file) || !statSync(file).isFile()) return next();
        res.setHeader('Content-Type', MIME[extname(file)] || 'application/octet-stream');
        createReadStream(file).pipe(res);
      });
    },
    closeBundle() {
      for (const d of ['Workers', 'Assets', 'ThirdParty', 'Widgets'])
        cpSync(join(CESIUM_SRC, d), join(outDir, 'cesium', d), { recursive: true });
    },
  };
}

// ../data (GLB, terrain.json, images) is served as static files at the site root.
export default defineConfig({
  publicDir: '../data',
  server: { open: true },
  plugins: [cesiumStatic()],
});
