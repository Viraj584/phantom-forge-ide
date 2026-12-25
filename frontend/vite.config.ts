import { defineConfig } from "vite";
const target = "http://127.0.0.1:4317";
export default defineConfig({
  build: {
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            {
              name: "editor-core",
              test: /@codemirror[\/](view|state|language|commands|lint|autocomplete|search)[\/]/,
              priority: 3,
            },
            {
              name: "syntax",
              test: /node_modules\/(@lezer\/(cpp|python|rust|javascript)|@codemirror\/lang-|@codemirror\/legacy-modes)/,
              priority: 2,
            },
            { name: "editor", test: /node_modules\/(@codemirror|@uiw)/ },
            {
              name: "react",
              test: /node_modules\/(react|react-dom|scheduler)\//,
            },
          ],
        },
      },
    },
  },
  server: {
    host: "127.0.0.1",
    proxy: {
      "/api": { target, changeOrigin: true },
      "/ws": { target, changeOrigin: true, ws: true },
    },
  },
});
