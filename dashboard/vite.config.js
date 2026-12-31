import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// Relative base so GitHub Pages project subpaths work.
export default defineConfig({
  base: './',
  plugins: [react(), tailwindcss()],
})
