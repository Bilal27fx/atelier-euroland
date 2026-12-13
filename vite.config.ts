import { spawn } from "node:child_process"
import { defineConfig, type Plugin } from "vite"

const apiPort = 4178

// En dev, Vite lance l’API Python et lui transmet /api.
const pythonApi = (): Plugin => ({
  name: "python-api",
  apply: "serve",
  configureServer(server) {
    const api = spawn("python3", ["-m", "backend", "--port", String(apiPort)], {
      stdio: ["ignore", "ignore", "inherit"],
    })
    server.httpServer?.once("close", () => api.kill())
    process.once("exit", () => api.kill())
  },
})

export default defineConfig({
  root: "frontend",
  base: "./",
  publicDir: false,
  plugins: [pythonApi()],
  server: { proxy: { "/api": `http://127.0.0.1:${apiPort}` } },
  build: { outDir: "../dist", emptyOutDir: true },
})
