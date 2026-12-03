#!/usr/bin/env python3
"""表单深检查 runner（AC3 + 投标承诺）：
- 入会申请表单：4 个设备类上各成功提交一次（成功态截图 + 生成记录号）；
  每个设备类再走一条校验失败路径（非法手机号 + 必填空），确认错误消息渲染（截图）。
- 参观预约表单：同样 4 设备类成功提交一次 + 校验失败路径（投标承诺的深检查）。

输出：evidence/forms/form_submissions.json + 截图
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from devices import DEVICES, device_desc, launch
from serve import serve_site

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = ROOT / "evidence" / "forms"
OUT.mkdir(parents=True, exist_ok=True)

FORMS = {
    "apply": {"file": "apply.html", "form_id": "apply-form", "label": "入会申请"},
    "booking": {"file": "booking.html", "form_id": "booking-form", "label": "参观预约"},
}

VALID_PAYLOAD = {
    "apply": {"name": "张三", "phone": "13800138000", "company": "示例智造有限公司",
              "industry": "智能制造", "intro": "虚构测试企业简介。"},
    "booking": {"name": "张三", "phone": "13800138000", "company": "示例智造有限公司",
                "date": "2026-12-10", "note": "想看看开放工位区（虚构测试数据）"},
}


STORAGE_KEY = {"apply": "application", "booking": "booking"}


def run_success(page, cfg, kind, base_url, shot):
    page.goto(f"{base_url}/{cfg['file']}", wait_until="load")
    form = page.locator(f"#{cfg['form_id']}")
    for name, value in VALID_PAYLOAD[kind].items():
        el = form.locator(f"[name={name}]")
        tag = el.evaluate("e => e.tagName.toLowerCase()")
        if tag == "select":
            el.select_option(value)
        else:
            el.fill(value)
    form.locator("[type=submit]").click()
    success_box = page.locator(f"#{cfg['form_id']}-success")
    success_box.wait_for(state="visible", timeout=10000)
    record_id = page.locator(f"#{cfg['form_id']}-record-id").text_content().strip()
    page.wait_for_timeout(200)
    page.screenshot(path=str(shot), full_page=True, type="png")
    return {"record_id": record_id,
            "record_in_storage": page.evaluate(
                f"() => JSON.parse(localStorage.getItem('mock_' + '{STORAGE_KEY[kind]}')).length")}


def run_validation_failure(page, cfg, base_url, shot):
    page.goto(f"{base_url}/{cfg['file']}", wait_until="load")
    form = page.locator(f"#{cfg['form_id']}")
    # 校验失败路径：必填姓名留空 + 手机号非法
    form.locator("[name=phone]").fill("123")
    if cfg["form_id"] == "apply-form":
        form.locator("[name=company]").fill("示例智造有限公司")
        form.locator("[name=industry]").select_option("智能制造")
    else:
        form.locator("[name=company]").fill("示例智造有限公司")
        form.locator("[name=date]").fill("2026-12-10")
    form.locator("[type=submit]").click()
    page.wait_for_timeout(800)
    errors = []
    for el in form.locator(".form-field.invalid .field-error").all():
        if el.is_visible():
            errors.append(el.text_content().strip())
    page.screenshot(path=str(shot), full_page=False, type="png")
    return {"error_messages": errors,
            "error_count": len(errors)}


def main():
    results = []
    with sync_playwright() as p:
        engines = {"chromium": p.chromium, "webkit": p.webkit}
        with serve_site(str(SITE), 8322) as base_url:
            for dev in DEVICES:
                browser = launch(p, dev["engine"])
                ddesc = device_desc(p, dev)
                ctx = (browser.new_context(**ddesc) if ddesc
                       else browser.new_context(viewport=dev["viewport"]))
                page = ctx.new_page()
                for kind, cfg in FORMS.items():
                    ok_shot = OUT / f"{dev['key']}_{kind}_success.png"
                    fail_shot = OUT / f"{dev['key']}_{kind}_validation_failure.png"
                    s = run_success(page, cfg, kind, base_url, ok_shot)
                    v = run_validation_failure(page, cfg, base_url, fail_shot)
                    rec = {
                        "form": kind, "form_label": cfg["label"],
                        "device": dev["label"], "device_key": dev["key"],
                        "submit_result": s, "success_screenshot": ok_shot.name,
                        "validation_path": v, "validation_screenshot": fail_shot.name,
                        "pass": bool(s.get("record_id", "").startswith("REC-")) and v["error_count"] >= 1,
                    }
                    results.append(rec)
                    print(f"[{'PASS' if rec['pass'] else 'FAIL'}] {dev['key']} {kind}: {s['record_id']}")
                ctx.close()
                browser.close()
    out = OUT / "form_submissions.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"runs={len(results)} pass={sum(1 for r in results if r['pass'])} -> {out}")


if __name__ == "__main__":
    main()
