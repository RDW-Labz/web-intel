#!/usr/bin/env node
// cdp_render.mjs — render a JS-heavy page with the installed Chrome over CDP.
// Chrome 158's --dump-dom hangs on this box, so we drive it by protocol instead.
//
// usage: node cdp_render.mjs <url> [waitMs]      -> prints the post-JS outerHTML
// exit 0 = rendered, 1 = failed (error on stderr).

import { spawn } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import net from "node:net";

const CHROME = process.env.CHROME_BIN || "/usr/bin/google-chrome";
const url = process.argv[2];
const waitMs = Number(process.argv[3] || 3500);
if (!url) { console.error("usage: node cdp_render.mjs <url> [waitMs]"); process.exit(1); }

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function freePort() {
  return new Promise((res, rej) => {
    const s = net.createServer();
    s.listen(0, "127.0.0.1", () => { const p = s.address().port; s.close(() => res(p)); });
    s.on("error", rej);
  });
}

const port = await freePort();
const profile = mkdtempSync(join(tmpdir(), "cdp-"));
const args = [
  "--headless=new", "--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage",
  "--disable-extensions", "--no-first-run", "--no-default-browser-check",
  "--disable-background-networking", "--disable-sync", "--metrics-recording-only",
  "--window-size=1440,1200", `--user-data-dir=${profile}`,
  `--remote-debugging-port=${port}`, "about:blank",
];
const chrome = spawn(CHROME, args, { stdio: ["ignore", "ignore", "pipe"] });
let chromeErr = "";
chrome.stderr.on("data", (b) => { chromeErr += b.toString(); });

function cleanup() {
  try { chrome.kill("SIGKILL"); } catch {}
  try { rmSync(profile, { recursive: true, force: true }); } catch {}
}
process.on("exit", cleanup);

// 1. wait for the debugging endpoint
let up = false;
for (let i = 0; i < 60; i++) {
  try {
    const r = await fetch(`http://127.0.0.1:${port}/json/version`, { signal: AbortSignal.timeout(1000) });
    if (r.ok) { up = true; break; }
  } catch {}
  await sleep(250);
}
if (!up) { console.error("chrome did not expose CDP: " + chromeErr.slice(0, 400)); process.exit(1); }

// 2. open a tab on the target
let target;
try {
  const r = await fetch(`http://127.0.0.1:${port}/json/new?${encodeURIComponent("about:blank")}`, { method: "PUT" });
  target = await r.json();
} catch (e) {
  console.error("could not create target: " + e.message); process.exit(1);
}

// 3. drive it
const ws = new WebSocket(target.webSocketDebuggerUrl);
let id = 0;
const pending = new Map();
const events = new Map();
function send(method, params = {}, sessionId) {
  const msgId = ++id;
  ws.send(JSON.stringify({ id: msgId, method, params, ...(sessionId ? { sessionId } : {}) }));
  return new Promise((res, rej) => {
    pending.set(msgId, { res, rej });
    setTimeout(() => { if (pending.has(msgId)) { pending.delete(msgId); rej(new Error("timeout " + method)); } }, 45000);
  });
}
function once(name, ms = 30000) {
  return new Promise((res) => {
    const t = setTimeout(() => res(null), ms);
    events.set(name, (p) => { clearTimeout(t); events.delete(name); res(p); });
  });
}

await new Promise((res, rej) => { ws.onopen = res; ws.onerror = (e) => rej(new Error("ws error")); });
ws.onmessage = (m) => {
  const d = JSON.parse(m.data);
  if (d.id && pending.has(d.id)) {
    const { res, rej } = pending.get(d.id); pending.delete(d.id);
    d.error ? rej(new Error(d.error.message)) : res(d.result);
  } else if (d.method && events.has(d.method)) events.get(d.method)(d.params);
};

try {
  await send("Page.enable");
  await send("Network.enable");
  await send("Runtime.enable");
  await send("Emulation.setUserAgentOverride", {
    userAgent: "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) " +
               "Chrome/158.0.0.0 Safari/537.36 RDWLabz-webintel/1.0 (+https://cluerholdings.com)",
    acceptLanguage: "en-US,en",
  });
  const loaded = once("Page.loadEventFired");
  await send("Page.navigate", { url });
  await loaded;
  await sleep(waitMs); // let client-side render settle

  const html = await send("Runtime.evaluate", {
    expression: "document.documentElement.outerHTML",
    returnByValue: true,
  });
  const text = await send("Runtime.evaluate", {
    expression: "document.body ? document.body.innerText : ''",
    returnByValue: true,
  });
  process.stdout.write(JSON.stringify({
    html: html.result.value || "",
    innerText: text.result.value || "",
    finalUrl: (await send("Runtime.evaluate", { expression: "location.href", returnByValue: true })).result.value,
    title: (await send("Runtime.evaluate", { expression: "document.title", returnByValue: true })).result.value,
  }));
  try { await send("Browser.close", {}, undefined); } catch {}
  process.exit(0);
} catch (e) {
  console.error("render failed: " + e.message);
  process.exit(1);
}
