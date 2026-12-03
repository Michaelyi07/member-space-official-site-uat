#!/usr/bin/env python3
"""慢速 3G 首屏计时 runner（async 版）：每个页面在「慢速 3G」条件下跑 2 轮，取两轮平均。

节流实现：
- Chromium：CDP Network.emulateNetworkConditions（与 Chrome DevTools「Slow 3G」预设同一实现，
  400ms 延迟 + 400 kbps 上下行）。
- WebKit：不支持 CDP，采用逐请求等效节流（route 层：400ms 延迟 + 按响应体大小折算传输时间；
  async 实现，不阻塞事件循环）。

首屏可见时间（first_screen_s）取值链：LCP（首选）→ FCP → loadEventEnd 兜底，
metric_used 字段如实标注各轮实际采用的指标。实测（Playwright 1.65.2）WebKit 内核
同样支持 LCP，故两引擎的 metric_used 均为 LCP 观测值，非预写。
输出：evidence/slow3g/slow3g_raw.json
"""
import asyncio
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from devices import FIRST_SCREEN_THRESHOLD_S, PAGES, SLOW3G, launch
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
    extras = None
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
            # ---- 慢网下懒加载与表单提交检查（范围句第二、三项，独立审查 D2 修复） ----
            extras = await run_slow3g_extras(p, base_url)
    extras_path = OUT / "slow3g_lazy_forms.json"
    extras_path.write_text(json.dumps(extras, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"slow3g extras: lazy_rows={len(extras['lazy'])} form_rows={len(extras['forms'])} -> {extras_path}")

    out = OUT / "slow3g_raw.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    flagged = [r["page"] for r in results if r["over_threshold"]]
    print(f"rows={len(results)} flagged_over_threshold={flagged or '无'} -> {out}")


async def throttled_page(browser, engine_key):
    ctx = await browser.new_context(viewport={"width": 1366, "height": 768})
    page = await ctx.new_page()
    if engine_key == "chromium":
        await throttle_chromium(page)
    else:
        await page.route("**/*", make_webkit_handler())
    return ctx, page


async def run_slow3g_extras(p, base_url):
    """慢速 3G 下的图片懒加载检查（7 页 × 2 引擎）与表单提交检查（参观预约 + 入会申请 × 2 引擎）。"""
    extras = {"lazy": [], "forms": []}
    for engine_key in ("chromium", "webkit"):
        browser = await launch(p, engine_key)
        for page_file, label in PAGES:
            ctx, page = await throttled_page(browser, engine_key)
            await page.goto(f"{base_url}/{page_file}", wait_until="load", timeout=120000)
            await page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
            # 慢网下逐图轮询等待真实加载完成（最多 90s）
            imgs = page.locator("img.lazy")
            n_imgs = await imgs.count()
            loaded = 0
            deadline = 90
            waited = 0
            while waited < deadline:
                loaded = 0
                for i in range(n_imgs):
                    el = imgs.nth(i)
                    st = await el.get_attribute("data-lazy-state")
                    nw = await el.evaluate("e => e.naturalWidth")
                    if st == "loaded" and nw > 0:
                        loaded += 1
                if n_imgs == 0 or loaded == n_imgs:
                    break
                await page.wait_for_timeout(2000)
                waited += 2
            extras["lazy"].append({
                "engine": engine_key, "page": label, "page_file": page_file,
                "images_total": n_imgs, "images_loaded": loaded,
                "all_loaded": n_imgs == 0 or loaded == n_imgs,
                "waited_s": waited,
            })
            await ctx.close()
        # 表单提交（慢网下成功提交一次）
        for kind, cfg in (("booking", "booking.html"), ("apply", "apply.html")):
            ctx, page = await throttled_page(browser, engine_key)
            form_id = "booking-form" if kind == "booking" else "apply-form"
            await page.goto(f"{base_url}/{cfg}", wait_until="load", timeout=120000)
            form = page.locator(f"#{form_id}")
            await form.locator("[name=name]").fill("张三")
            await form.locator("[name=phone]").fill("13800138000")
            await form.locator("[name=company]").fill("示例智造有限公司")
            if kind == "booking":
                await form.locator("[name=date]").fill("2026-12-10")
                await form.locator("[name=note]").fill("慢网提交测试（虚构数据）")
            else:
                await form.locator("[name=industry]").select_option("智能制造")
                await form.locator("[name=intro]").fill("慢网提交测试（虚构数据）")
            t0 = time.time()
            await form.locator("[type=submit]").click()
            await page.locator(f"#{form_id}-success").wait_for(state="visible", timeout=120000)
            elapsed = round(time.time() - t0, 1)
            record_id = (await page.locator(f"#{form_id}-record-id").text_content()).strip()
            extras["forms"].append({
                "engine": engine_key, "form": kind,
                "record_id": record_id, "submit_elapsed_s": elapsed,
                "success": record_id.startswith("REC-"),
            })
            await ctx.close()
        await browser.close()
    return extras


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
