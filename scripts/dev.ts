import { spawn } from "node:child_process"
import { createInterface } from "node:readline"
import { createServer } from "vite"

const api = spawn("python3", ["-m", "backend", "--port", "0"], {
  stdio: ["ignore", "pipe", "inherit"],
})
const output = createInterface({ input: api.stdout })
const apiUrl = new Promise<URL>((resolve, reject) => {
  output.once("line", (line) => {
    try {
      resolve(new URL(line))
    } catch (error) {
      reject(error)
    }
  })
  api.once("error", reject)
  api.once("exit", (code) => reject(new Error(`L’API Python s’est arrêtée (code ${code}).`)))
})

try {
  const { origin } = await apiUrl
  const frontend = await createServer({
    server: { proxy: { "/api": origin } },
  })
  const stop = async () => {
    api.kill()
    await frontend.close()
  }
  process.once("SIGINT", stop)
  process.once("SIGTERM", stop)
  api.once("exit", (code) => {
    if (code) process.exitCode = code
    void frontend.close()
  })
  await frontend.listen()
  frontend.printUrls()
} catch (error) {
  api.kill()
  throw error
}
