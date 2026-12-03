#!/usr/bin/env python3
"""慢速 3G 首屏计时 runner（async 版）：每个页面在「慢速 3G」条件下跑 2 轮，取两轮平均。

节流实现：
- Chromium：CDP Network.emulateNetworkConditions（与 Chrome DevTools「Slow 3G」预设同一实现，
  400ms 延迟 + 400 kbps 上下行）。
- WebKit：不支持 CDP，采用逐请求等效节流（route 层：400ms 延迟 + 按响应体大小折算传输时间；
  async 实现，不阻塞事件循环）。

首屏可见时间（first_screen_s）取值链：LCP（Chromium）→ FCP（WebKit，Safari 支持的 paint timing）
→ loadEventEnd 兜底；metric_used 字段如实标注实际采用的指标。
输出：evidence/slow3g/slow3g_raw.json
"""
import asyncio
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from devices import BASE_URL, FIRST_SCREEN_THRESHOLD_S, PAGES, SLOW3G, launch
from serve import serve_site

from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = ROOT / "evidence" / "slow3g"
OUT.mkdir(parents=True, exist_ok=True)

LCP_SCRIPT = """
window.__metrics = {lcp: null, fcp: null};
try {
  new PerformanceObserver(function(list){
    var es = list.getEntries();
    if (es.length) window.__metrics.lcp = es[es.length-1].startTime;
  }).observe({type:'largest-contentful-paint', buffered:true});
} catch(e) {}
try {
  new PerformanceObserver(function(list){
    var es = list.getEntries();
    es.forEach(function(e){ if (e.name === 'first-contentful-paint') window.__metrics.fcp = e.startTime; });
  }).observe({type:'paint', buffered:true});
} catch(e) {}
"""

RUNS = 2


async def throttle_chromium(page):
    client = await page.context.new_cdp_session(page)
    await client.send("Network.enable")
    await client.send("Network.emulateNetworkConditions", {
        "offline": False,
        "latency": SLOW3G["latency_ms"],
        "downloadThroughput": SLOW3G["throughput_bps"] / 8,
        "uploadThroughput": SLOW3G["throughput_bps"] / 8,
    })


def make_webkit_handler():
    bps = SLOW3G["throughput_bps"]
    latency = SLOW3G["latency_ms"] / 1000.0

    async def handler(route):
        resp = await route.fetch()
        body = await resp.body()
        await asyncio.sleep(latency + len(body) * 8 / bps)
        await route.fulfill(response=resp, body=body)

    return handler


async def main():
    results = []
    async with async_playwright() as p:
        with serve_site(str(SITE), 8322) as base_url:
            for engine_key in ("chromium", "webkit"):
                browser = await launch(p, engine_key)
                for page_file, label in PAGES:
                    runs = []
                    for r in range(RUNS):
                        row = await run_once(browser, engine_key, f"{base_url}/{page_file}")
                        runs.append(row)
                        print(f"[{engine_key}] {label} run{r+1}: {row['first_screen_s']}s ({row['metric_used']})")
                    avg = round(sum(r["first_screen_s"] for r in runs) / len(runs), 2)
                    results.append({
                        "engine": engine_key,
                        "page": label,
                        "page_file": page_file,
                        "runs": runs,
                        "avg_first_screen_s": avg,
                        "threshold_s": FIRST_SCREEN_THRESHOLD_S,
                        "over_threshold": avg > FIRST_SCREEN_THRESHOLD_S,
                    })
                await browser.close()
    out = OUT / "slow3g_raw.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    flagged = [r["page"] for r in results if r["over_threshold"]]
    print(f"rows={len(results)} flagged_over_threshold={flagged or '无'} -> {out}")


async def run_once(browser, engine_key, url):
    ctx = await browser.new_context(viewport={"width": 1366, "height": 768})
    page = await ctx.new_page()
    await page.add_init_script(LCP_SCRIPT)
    if engine_key == "chromium":
        await throttle_chromium(page)
    else:
        await page.route("**/*", make_webkit_handler())
    nav = await page.goto(url, wait_until="load", timeout=120000)
    await page.wait_for_timeout(1500)
    m = await page.evaluate("() => window.__metrics")
    nav_timing = await page.evaluate(
        "() => { const t = performance.getEntriesByType('navigation')[0];"
        " return {dcl: t.domContentLoadedEventEnd, load: t.loadEventEnd}; }"
    )
    lcp, fcp = m.get("lcp"), m.get("fcp")
    if lcp is not None:
        first, metric = lcp / 1000.0, "LCP"
    elif fcp is not None:
        first, metric = fcp / 1000.0, "FCP"
    else:
        first, metric = nav_timing["load"] / 1000.0, "loadEventEnd"
    row = {
        "http_status": nav.status if nav else None,
        "first_screen_s": round(first, 2),
        "metric_used": metric,
        "lcp_s": round(lcp / 1000.0, 2) if lcp is not None else None,
        "fcp_s": round(fcp / 1000.0, 2) if fcp is not None else None,
        "dom_content_loaded_s": round(nav_timing["dcl"] / 1000.0, 2),
        "load_event_end_s": round(nav_timing["load"] / 1000.0, 2),
    }
    await ctx.close()
    return row


if __name__ == "__main__":
    asyncio.run(main())
