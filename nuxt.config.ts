// Ghost Tracks — thin Nuxt web client.
// SPA (ssr:false): the UI is a drawing canvas + MapLibre map, both client-only.
export default defineNuxtConfig({
  ssr: false,
  compatibilityDate: "2025-01-01",
  // Use the app/ directory structure (srcDir = app/), matching where the
  // generated client and components live.
  future: { compatibilityVersion: 4 },
  devtools: { enabled: true },
  runtimeConfig: {
    public: {
      // Backend base URL; override with NUXT_PUBLIC_API_BASE.
      apiBase: "http://localhost:8000",
    },
  },
  app: {
    head: {
      title: "Ghost Tracks",
      meta: [{ name: "viewport", content: "width=device-width, initial-scale=1" }],
    },
  },
});
