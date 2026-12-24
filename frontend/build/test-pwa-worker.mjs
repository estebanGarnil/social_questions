import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

function harness() {
  const handlers = {};
  const data = new Map();
  let skipped = false;
  let claimed = false;
  const normalize = (request) => typeof request === "string" ? request : request.url;
  async function open(name) {
    if (!data.has(name)) data.set(name, new Map());
    const entries = data.get(name);
    return {
      async addAll(requests) {
        for (const request of requests) entries.set(normalize(request), "cached:" + normalize(request));
      },
      async match(request) { return entries.get(normalize(request)); },
    };
  }
  const code = readFileSync(new URL("./pwa-worker.js", import.meta.url), "utf8")
    .replace("__BUILD_VERSION__", "test-version")
    .replace("__PRECACHE_ASSETS__", JSON.stringify(["/index.html", "/assets/main-123.js"]));
  vm.runInNewContext(code, {
    URL, Set,
    Request: class { constructor(url) { this.url = url; } },
    self: {
      location: { origin: "https://dancefloor.test" },
      addEventListener(name, fn) { handlers[name] = fn; },
      async skipWaiting() { skipped = true; },
      clients: { async claim() { claimed = true; } },
    },
    caches: {
      open,
      async keys() { return [...data.keys()]; },
      async delete(name) { return data.delete(name); },
    },
    async fetch() { throw new Error("Offline"); },
  });
  const wait = async (type, extra = {}) => {
    let promise;
    handlers[type]({ ...extra, waitUntil(p) { promise = p; } });
    await promise;
  };
  const fetchEvent = (path, method, mode) => {
    let response;
    const url = path.startsWith("http") ? path : "https://dancefloor.test" + path;
    handlers.fetch({
      request: { url, method, mode },
      respondWith(p) { response = p; },
    });
    return response;
  };
  return { data, open, wait, fetchEvent, skipped: () => skipped, claimed: () => claimed };
}

test("precaches the app shell and a lazy chunk; routes work offline", async () => {
  const h = harness();
  await h.wait("install");
  assert.equal(h.skipped(), false);
  await h.wait("activate");
  assert.equal(h.claimed(), true);
  assert.equal(await h.fetchEvent("/", "GET", "navigate"), "cached:/index.html");
  assert.equal(await h.fetchEvent("/listes/test/jouer", "GET", "navigate"), "cached:/index.html");
  assert.equal(await h.fetchEvent("/assets/main-123.js", "GET", "cors"), "cached:/assets/main-123.js");
});

test("never intercepts private or arbitrary server requests", async () => {
  const h = harness();
  await h.wait("install");
  for (const path of ["/api/auth/me/", "/api/discovery/offline/", "/admin/", "/media/example.png", "/static/x.js"]) {
    assert.equal(h.fetchEvent(path, "GET", "navigate"), undefined);
  }
  assert.equal(h.fetchEvent("/", "POST", "navigate"), undefined);
  assert.equal(h.fetchEvent("https://elsewhere.test/index.html", "GET", "navigate"), undefined);
});

test("updates only on explicit request and preserves independent pack cache", async () => {
  const h = harness();
  await h.open("dancefloor-shell-oldest");
  await h.open("dancefloor-shell-previous");
  await h.open("dancefloor-official-pack-v1");
  await h.wait("install");
  await h.wait("activate");
  assert.equal(h.data.has("dancefloor-shell-oldest"), false);
  assert.equal(h.data.has("dancefloor-shell-previous"), true);
  assert.equal(h.data.has("dancefloor-official-pack-v1"), true);
  assert.equal(h.skipped(), false);
  await h.wait("message", { data: { type: "SKIP_WAITING" } });
  assert.equal(h.skipped(), true);
});
