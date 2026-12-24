import { createHash } from "node:crypto"
import { readdirSync, readFileSync, writeFileSync } from "node:fs"
import { join, relative, resolve, sep } from "node:path"
import type { Plugin, ResolvedConfig } from "vite"

function filesIn(directory: string): string[] {
  return readdirSync(directory, { withFileTypes: true })
    .flatMap((entry) => {
      const path = join(directory, entry.name)
      return entry.isDirectory() ? filesIn(path) : entry.isFile() ? [path] : []
    })
}

// Generate the worker from the real Vite output, including lazy routes and fonts.
// No third-party PWA dependency and no hard-coded hashed filenames.
export function dancefloorPwa(): Plugin {
  let config: ResolvedConfig
  return {
    name: "dancefloor-pwa",
    apply: "build",
    configResolved(resolved) {
      config = resolved
    },
    closeBundle() {
      const dist = resolve(config.root, config.build.outDir)
      const template = readFileSync(resolve(config.root, "build/pwa-worker.js"), "utf8")
      const files = filesIn(dist).filter((file) => !file.endsWith(".map") && relative(dist, file) !== "sw.js").sort()
      const hash = createHash("sha256").update(template)
      const urls = files.map((file) => {
        const name = relative(dist, file).split(sep).join("/")
        hash.update(name).update(readFileSync(file))
        return "/" + name.split("/").map(encodeURIComponent).join("/")
      })
      if (!urls.includes("/index.html")) throw new Error("Missing PWA entrypoint")
      const worker = template
        .replace("__BUILD_VERSION__", hash.digest("hex").slice(0, 20))
        .replace("__PRECACHE_ASSETS__", JSON.stringify(urls))
      writeFileSync(join(dist, "sw.js"), worker)
    },
  }
}
