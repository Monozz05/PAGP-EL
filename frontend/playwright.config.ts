import { defineConfig } from '@playwright/test';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  timeout: 45_000,
  reporter: [['list'], ['json', { outputFile: '../docs/phase10/browser/regression/phase8/browser-all-tests.json' }]],
  use: {
    baseURL: 'http://127.0.0.1:4173',
    channel: 'chrome',
    viewport: { width: 1440, height: 1000 },
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
  },
  webServer: process.env.WAVE_TWIN_EXTERNAL_SERVERS === '1' ? [] : [
    { command: process.env.WAVE_TWIN_READONLY === '1' ? '.venv\\Scripts\\python.exe scripts/phase8_readonly_server.py' : '.venv\\Scripts\\python.exe -m wave_twin serve --port 8017',
      cwd: root, url: 'http://127.0.0.1:8017/api/health', reuseExistingServer: false, timeout: 30_000 },
    { command: 'npm run preview --workspace frontend -- --port 4173 --strictPort',
      cwd: root, url: 'http://127.0.0.1:4173',
      env: { WAVE_TWIN_API: 'http://127.0.0.1:8017' },
      reuseExistingServer: false, timeout: 30_000 },
  ],
});

