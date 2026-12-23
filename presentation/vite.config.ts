import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { viteSingleFile } from "vite-plugin-singlefile";

/** Builds one HTML file with scripts, styles, data and photographs inside, so it opens by double-click. */
export default defineConfig({
  plugins: [react(), viteSingleFile()],
  server: { fs: { allow: [".."] } },
  build: { outDir: "dist", emptyOutDir: true, chunkSizeWarningLimit: 20000 },
});
