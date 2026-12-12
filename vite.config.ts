import { defineConfig } from "vite"

export default defineConfig({
  root: "frontend",
  base: "./",
  publicDir: false,
  build: { outDir: "../dist", emptyOutDir: true },
})
