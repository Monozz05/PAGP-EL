import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

const proxy = { '/api': { target: process.env.WAVE_TWIN_API ?? 'http://127.0.0.1:8010' } };
export default defineConfig({
  plugins: [react()],
  server: { proxy, port: 5174, strictPort: true },
  preview: { proxy },
  test: { include: ['src/**/*.test.ts'], environment: 'node' },
  build: { sourcemap: true },
});

