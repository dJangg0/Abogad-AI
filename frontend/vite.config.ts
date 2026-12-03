import { TanStackRouterVite } from "@tanstack/router-plugin/vite";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import { VitePWA } from "vite-plugin-pwa";

export default defineConfig({
  plugins: [
    TanStackRouterVite({ target: "react", autoCodeSplitting: true }),
    react(),
    tailwindcss(),
    VitePWA({
      registerType: "autoUpdate",
      manifest: {
        name: "Abogad-AI",
        short_name: "Abogad-AI",
        description: "Browse Philippine laws, ask questions, and practice with flashcards.",
        theme_color: "#1c1917",
        background_color: "#fafaf9",
        display: "standalone",
        icons: [],
      },
      workbox: {
        // Visited law chapters and provisions stay readable offline. Chat (SSE) is never cached.
        runtimeCaching: [
          {
            urlPattern: ({ url }) => url.pathname.startsWith("/api/laws") || url.pathname.startsWith("/api/provisions"),
            handler: "StaleWhileRevalidate",
            options: { cacheName: "law-data", expiration: { maxEntries: 400, maxAgeSeconds: 60 * 60 * 24 * 30 } },
          },
        ],
        navigateFallback: "/index.html",
        navigateFallbackDenylist: [/^\/api\//],
      },
      devOptions: { enabled: false },
    }),
  ],
  server: {
    port: 5180,
    strictPort: true,
    proxy: { "/api": "http://localhost:8000" },
  },
});
