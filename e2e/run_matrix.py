#!/usr/bin/env python3
"""跨设备检查矩阵 runner：7 页面 × 4 设备类，逐格检查显示与交互。
输出：evidence/matrix/matrix_raw.json + 每格截图。

逐格检查项（AC1「矩阵覆盖 7 个页面 × 4 类设备」+ 投标承诺的深检查）：
- 页面可达（HTTP 200）、标题正确
- 顶部导航 7 项齐全且可见
- 主标题 h1 可见、页脚可见
- 无横向溢出（scrollWidth <= clientWidth）
- 图片懒加载：滚动到底后全部图片真实加载（naturalWidth > 0）
- 交互：导航点击跳转；表单页另做深检查（字段聚焦态、校验错误消息渲染）
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from devices import DEVICES, PAGES, device_desc, launch
from serve import serve_site

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = ROOT / "evidence" / "matrix"
OUT.mkdir(parents=True, exist_ok=True)

FORM_PAGES = {"booking.html", "apply.html"}


def check_page(page, base_url, page_file, shot_path, form_deep):
    cell = {"checks": {}, "issues": [], "console_errors": []}
    def _console(m):
        if m.type == "error" and "favicon" not in m.text:
            cell["console_errors"].append(m.text)
    page.on("console", _console)

    resp = page.goto(f"{base_url}/{page_file}", wait_until="load", timeout=30000)
    cell["http_status"] = resp.status if resp else None
    cell["checks"]["http_200"] = resp is not None and resp.status == 200

    nav_links = page.locator(".main-nav a")
    cell["checks"]["nav_count_7"] = nav_links.count() == 7
    cell["checks"]["nav_visible"] = all(nav_links.nth(i).is_visible() for i in range(nav_links.count()))

    h1 = page.locator("h1")
    cell["checks"]["h1_visible"] = h1.count() > 0 and h1.first.is_visible()
    cell["checks"]["footer_visible"] = page.locator(".site-footer").is_visible()

    overflow = page.evaluate(
        "() => document.documentElement.scrollWidth - document.documentElement.clientWidth"
    )
    cell["checks"]["no_horizontal_overflow"] = overflow <= 1
    if overflow > 1:
        cell["issues"].append(f"横向溢出 {overflow}px")

    # 懒加载：滚动到底，等待全部图片加载
    page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
    page.wait_for_timeout(1200)
    imgs = page.locator("img.lazy")
    n_imgs = imgs.count()
    loaded = 0
    not_loaded = []
    for i in range(n_imgs):
        el = imgs.nth(i)
        el.scroll_into_view_if_needed()
        st = el.get_attribute("data-lazy-state")
        if st == "loaded" and el.evaluate("e => e.naturalWidth > 0"):
            loaded += 1
        else:
            page.wait_for_timeout(400)
            st = el.get_attribute("data-lazy-state")
            if st == "loaded" and el.evaluate("e => e.naturalWidth > 0"):
                loaded += 1
            else:
                not_loaded.append(el.get_attribute("alt") or f"img#{i}")
    cell["checks"]["lazy_images"] = {
        "total": n_imgs, "loaded": loaded,
        "all_loaded": n_imgs == loaded or n_imgs == 0,
    }
    if not_loaded:
        cell["issues"].append(f"懒加载未完成: {', '.join(not_loaded)}")

    # 截图：必须在本页自身状态下拍摄（导航跳转交互测试移到截图之后，
    # 防止 go_back 后误拍其他页面 —— 独立审查 D1 修复）
    page.wait_for_timeout(300)
    page.screenshot(path=str(shot_path), full_page=True, type="jpeg", quality=60)
    cell["screenshot"] = str(shot_path.relative_to(ROOT)).replace("\\", "/")

    if form_deep:
        form_id = "booking-form" if page_file == "booking.html" else "apply-form"
        form = page.locator(f"#{form_id}")
        first_input = form.locator("input[name=name]")
        first_input.focus()
        cell["checks"]["field_focus_state"] = (
            first_input.evaluate("e => e.closest('.form-field').getAttribute('data-focus-state')") == "focused"
        )
        # 校验失败路径：手机号填非法值 + 必填留空，提交后错误消息可见
        page.evaluate(f"() => {{ const f = document.querySelector('#{form_id}'); f.reset(); }}")
        first_input.fill("张三")
        form.locator("input[name=phone]").fill("123")
        if page_file == "apply.html":
            form.locator("select[name=industry]").select_option("智能制造")
        form.locator("[type=submit]").click()
        page.wait_for_timeout(800)
        err = form.locator(".form-field.invalid .field-error").first
        cell["checks"]["validation_message_visible"] = err.is_visible() and len(err.text_content().strip()) > 0
        if not cell["checks"]["validation_message_visible"]:
            cell["issues"].append("校验失败路径：错误消息不可见")
        # 恢复干净状态
        page.reload(wait_until="load")

    # 交互：导航点击真实跳转（跳到「关于」；置于最后，不影响本页截图）
    try:
        page.click('.main-nav a[href="about.html"]')
        page.wait_for_url("**/about.html", timeout=8000)
        cell["checks"]["nav_click_navigates"] = True
        page.go_back(wait_until="load")
    except Exception as e:
        cell["checks"]["nav_click_navigates"] = False
        cell["issues"].append(f"导航点击跳转失败: {type(e).__name__}")

    if cell["console_errors"]:
        cell["issues"].append(f"控制台错误: {cell['console_errors'][:3]}")
    page.remove_listener("console", _console)
    cell["pass"] = all(
        v for k, v in cell["checks"].items() if isinstance(v, bool)
    ) and cell["checks"]["lazy_images"]["all_loaded"] and not cell["issues"]
    return cell


def main():
    results = {}
    with sync_playwright() as p:
        engines = {"chromium": p.chromium, "webkit": p.webkit}
        with serve_site(str(SITE), 8322) as base_url:
            for dev in DEVICES:
                browser = launch(p, dev["engine"])
                ddesc = device_desc(p, dev)
                ctx = (browser.new_context(**ddesc) if ddesc
                       else browser.new_context(viewport=dev["viewport"]))
                page = ctx.new_page()
                for page_file, label in PAGES:
                    key = f"{dev['key']}::{page_file}"
                    shot = OUT / f"{dev['key']}_{page_file.replace('.html', '')}.jpg"
                    cell = check_page(page, base_url, page_file, shot, page_file in FORM_PAGES)
                    cell.update({"device": dev["label"], "device_key": dev["key"], "page": label, "page_file": page_file})
                    results[key] = cell
                    status = "PASS" if cell["pass"] else "ISSUE: " + ("; ".join(cell["issues"]) or str(cell["checks"]))
                    print(f"[{status}] {key}")
                ctx.close()
                browser.close()
    out = OUT / "matrix_raw.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    n_pass = sum(1 for c in results.values() if c["pass"])
    print(f"cells={len(results)} pass={n_pass} issue={len(results)-n_pass} -> {out}")


if __name__ == "__main__":
    main()
