export function originURL(value) {
  const origin = new URL(value);
  if (
    origin.protocol !== "https:" || origin.username || origin.password || origin.port ||
    origin.pathname !== "/" || origin.search || origin.hash ||
    !/^[a-z0-9-]+\.trycloudflare\.com$/.test(origin.hostname)
  ) {
    throw new Error("Configure an HTTPS training tunnel origin");
  }
  return origin;
}

function unavailable(request) {
  const headers = {
    "Cache-Control": "no-store",
    "Retry-After": "15",
    "X-Training-Gateway": "permanent"
  };
  if (request.method === "GET" && (request.headers.get("Accept") || "").includes("text/html")) {
    headers["Content-Type"] = "text/html; charset=utf-8";
    return new Response(`<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="15"><title>המאמנת מתחברת</title><body style="font:21px system-ui;line-height:1.7;max-width:650px;margin:12vh auto;padding:24px;color:#173b30"><h1>המאמנת מתחברת מחדש</h1><p>המחשב או החיבור לאימון אינם זמינים כרגע. הדף ינסה שוב בעוד 15 שניות.</p><a href="">נסה שוב עכשיו</a></body></html>`, { status: 503, headers });
  }
  headers["Content-Type"] = "application/json; charset=utf-8";
  return new Response(JSON.stringify({ error: "training_unavailable" }), { status: 503, headers });
}

export function gateway(fetchOrigin = fetch) {
  return {
    async fetch(request, env) {
      let origin;
      try {
        origin = originURL(env.TRAINING_ORIGIN);
      } catch {
        return unavailable(request);
      }

      const incoming = new URL(request.url);
      const target = new URL(incoming.pathname + incoming.search, origin);
      target.protocol = origin.protocol;
      target.host = origin.host;

      const headers = new Headers(request.headers);
      headers.delete("host");
      const upstreamRequest = new Request(target, {
        method: request.method,
        headers,
        redirect: "manual",
        duplex: "half",
        body: ["GET", "HEAD"].includes(request.method) ? undefined : request.body
      });

      let response;
      try {
        response = await fetchOrigin(upstreamRequest);
      } catch {
        return unavailable(request);
      }
      if ([502, 503, 504, 530].includes(response.status)) return unavailable(request);

      const outgoing = new Headers(response.headers);
      outgoing.set("Cache-Control", "no-store");
      outgoing.set("X-Training-Gateway", "permanent");
      const location = outgoing.get("Location");
      if (location) {
        const redirect = new URL(location, origin);
        if (redirect.origin === origin.origin) {
          outgoing.set("Location", incoming.origin + redirect.pathname + redirect.search + redirect.hash);
        }
      }
      return new Response(response.body, {
        status: response.status,
        statusText: response.statusText,
        headers: outgoing
      });
    }
  };
}

export default gateway();
