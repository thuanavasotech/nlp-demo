import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [sveltekit()],
  server: {
    port: 5173,
    // Dev: proxy API calls to the uvicorn backend so the SPA uses same-origin /api.
    proxy: {
      '/api': 'http://127.0.0.1:8000'
    }
  }
});
