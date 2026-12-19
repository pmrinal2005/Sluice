import { spawn } from "node:child_process";

import { setTimeout as sleep } from "node:timers/promises";
import graph from "../../../architecture.lock.json";
export const dynamic = "force-dynamic";
const origin = "http://127.0.0.1:18674";
const allowed = Object.keys(graph.bindings).map(
  (key) => new RegExp("^" + key.replace(/\{\w+\}/g, "[a-zA-Z0-9_-]+") + "$"),
);
let pending: Promise<void> | undefined;
async function alive() {
  try {
    return (
      await fetch(origin + "/healthz", {
        cache: "no-store",
        signal: AbortSignal.timeout(400),
      })
    ).ok;
  } catch {
    return false;
  }
}
async function boot() {
  if (await alive()) return;
  const proc = spawn(
    /* turbopackIgnore: true */ "python3",
    ["scripts/preview.py"],
    {
      stdio: "inherit",
      env: {
        ...process.env,
        MALLOC_ARENA_MAX: "2",
        SLUICE_PREVIEW_PARENT: String(process.pid),
      },
    },
  );
  let failed = false;
  proc.once("error", () => {
    failed = true;
  });
  proc.unref();
  for (let i = 0; i < 300 && !failed; i++) {
    await sleep(100);
    if (await alive()) {
      for (let n = 0; n < 50; n++) {
        if ((await fetch(origin + "/readyz", { cache: "no-store" })).ok) return;
        await sleep(100);
      }
      return;
    }
  }
  throw Error("Preview API failed to start");
}
async function forward(req: Request) {
  const url = new URL(req.url);
  if (!allowed.some((p) => p.test(req.method + " " + url.pathname)))
    return new Response(null, { status: 404 });
  if (Number(req.headers.get("content-length")) > 262144)
    return new Response(null, { status: 413 });
  const headers = new Headers();
  for (const k of [
    "content-type",
    "x-sluice-bypass-cache",
    "x-sluice-dry-run",
  ]) {
    const v = req.headers.get(k);
    if (v) headers.set(k, v);
  }
  try {
    pending ??= boot().finally(() => {
      pending = undefined;
    });
    await pending;
    const r = await fetch(origin + url.pathname + url.search, {
      method: req.method,
      headers,
      cache: "no-store",
      body: req.method === "POST" ? await req.arrayBuffer() : undefined,
      signal: req.signal,
    });
    const out = new Headers({
      "cache-control": "no-store",
      "x-accel-buffering": "no",
    });
    for (const k of ["content-type", "retry-after"]) {
      const v = r.headers.get(k);
      if (v) out.set(k, v);
    }
    return new Response(r.body, { status: r.status, headers: out });
  } catch {
    return Response.json({ error: "dataplane_unavailable" }, { status: 503 });
  }
}
export { forward as GET, forward as POST };
