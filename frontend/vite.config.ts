import { defineConfig } from 'vite'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig(({ mode }) => ({
  base: './',
  plugins: [tailwindcss()],
  build: mode === 'django' ? {
    outDir: '../wikonomi/core/static/v3',
    emptyOutDir: true,
    manifest: 'manifest.json',
    rollupOptions: { input: ['src/shell.tsx','server.css'] },
  } : {},
}))
