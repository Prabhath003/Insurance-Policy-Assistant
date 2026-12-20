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
  },
  server: { port: 5173 },
});
