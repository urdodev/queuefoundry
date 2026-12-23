import { defineConfig } from "vite"

export default defineConfig({
  server: {
    // Solo el contenedor conoce el nombre "api". El navegador usa rutas locales.
    proxy: { "/jobs": "http://api:8000", "/health": "http://api:8000" },
  },
})
