import { resolve } from "node:path";
import { defineConfig } from "vite";

// GitHub Pages serves project sites under /<repo-name>/. CI sets VITE_BASE_PATH from the
// repository name, so renaming the repository keeps the deployed URL correct.
const base = process.env.VITE_BASE_PATH ?? "/";

export default defineConfig({
  base,
  build: {
    target: "es2022",
    sourcemap: false,
    outDir: "dist",
    emptyOutDir: true,
    rollupOptions: {
      // "/" is the walkthrough; "/demo/" is the interactive app.
      input: {
        main: resolve(__dirname, "index.html"),
        demo: resolve(__dirname, "demo/index.html"),
      },
    },
  },
  server: { port: 5173 },
});
