# -*- coding: utf-8 -*-
"""产物完整性测试（AC 全覆盖闸）：验证随包提交的检查产物真实齐全。
这些测试只读 evidence/ 与汇总产物，不依赖浏览器。"""
import csv
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = ["index.html", "about.html", "spaces.html", "events.html", "stats.html",
         "booking.html", "apply.html"]
DEVICES = ["desktop", "tablet", "mobile_ios_safari", "mobile_android_chrome"]
PAGE_NAMES = ["首页", "关于", "空间介绍", "活动日历", "产业方向统计", "参观预约", "入会申请"]

MATRIX_CSV = ROOT / "matrix" / "check_matrix.csv"
SLOW3G_CSV = ROOT / "slow3g" / "slow3g_timing_log.csv"
FORMS_JSON = ROOT / "evidence" / "forms" / "form_submissions.json"
MATRIX_RAW = ROOT / "evidence" / "matrix" / "matrix_raw.json"
SLOW3G_RAW = ROOT / "evidence" / "slow3g" / "slow3g_raw.json"


def _rows(path):
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.reader(f))


def test_site_pages_exist():
    for p in PAGES:
        assert (ROOT / "site" / p).is_file(), f"缺页面 {p}"
        html = (ROOT / "site" / p).read_text(encoding="utf-8")
        assert "<h1" in html, f"{p} 缺 h1"
        assert 'class="main-nav"' in html, f"{p} 缺导航"


def test_matrix_28_cells():
    """AC1：矩阵 7 页 × 4 设备，28 格全非空。"""
    rows = _rows(MATRIX_CSV)
    body = [r for r in rows[1:] if r and r[0] != "覆盖情况"]
    assert len(body) == 7, f"应 7 行页面，实得 {len(body)}"
    for r in body:
        assert r[0] in PAGE_NAMES, f"未知页面 {r[0]}"
        for cell in r[1:5]:
            assert cell in ("通过", "发现问题"), f"空/非法格值: {cell}"
    # 与原始跑测记录逐格一致
    raw = json.loads(MATRIX_RAW.read_text(encoding="utf-8"))
    assert len(raw) == 28
    for d in DEVICES:
        for p in PAGES:
            assert f"{d}::{p}" in raw, f"缺跑测记录 {d}::{p}"


def test_matrix_xlsx_has_28_cells():
    import openpyxl
    wb = openpyxl.load_workbook(ROOT / "matrix" / "check_matrix.xlsx")
    ws = wb["跨设备检查矩阵"]
    cells = [ws.cell(row=r, column=c) for r in range(2, 9) for c in range(2, 6)]
    assert all(c.value in ("通过", "发现问题") for c in cells), "XLSX 28 格不齐"


def test_slow3g_log():
    """AC2：慢网下每页首屏可见时间（7 页 × 2 引擎 × 2 轮）。"""
    rows = _rows(SLOW3G_CSV)[1:]
    assert len(rows) == 14, f"应 14 行（7页×2引擎），实得 {len(rows)}"
    engines = {r[0] for r in rows}
    assert engines == {"chromium", "webkit"}
    for r in rows:
        t1, t2, avg = float(r[3]), float(r[4]), float(r[5])
        assert t1 > 0 and t2 > 0
        assert abs(avg - (t1 + t2) / 2) < 0.01, "两轮平均计算不符"
        assert r[10] in ("是", "否")
    raw = json.loads(SLOW3G_RAW.read_text(encoding="utf-8"))
    assert len(raw) == 14
    assert all(len(x["runs"]) == 2 for x in raw)


def test_slow3g_lazy_and_forms():
    """范围句：慢速 3G 下的图片懒加载与表单提交（7页×2引擎懒加载 + 2表单×2引擎提交）。"""
    data = json.loads((ROOT / "evidence" / "slow3g" / "slow3g_lazy_forms.json").read_text(encoding="utf-8"))
    lazy = data["lazy"]
    assert len(lazy) == 14
    assert {(r["engine"], r["page_file"]) for r in lazy} == {
        (e, p) for e in ("chromium", "webkit") for p in PAGES}
    assert all(r["all_loaded"] for r in lazy), "慢网下存在懒加载未完成页面"
    forms = data["forms"]
    assert {(r["engine"], r["form"]) for r in forms} == {
        (e, f) for e in ("chromium", "webkit") for f in ("booking", "apply")}
    assert all(r["success"] and r["record_id"].startswith("REC-") for r in forms)


def test_form_submissions():
    """AC3：入会申请表单在三类设备（实测 4 类）成功提交 + 校验失败路径。"""
    data = json.loads(FORMS_JSON.read_text(encoding="utf-8"))
    apply_runs = [r for r in data if r["form"] == "apply"]
    devices = {r["device_key"] for r in apply_runs}
    assert devices >= {"desktop", "tablet", "mobile_ios_safari", "mobile_android_chrome"}, \
        f"设备类不足: {devices}"
    for r in apply_runs:
        assert r["submit_result"]["record_id"].startswith("REC-"), "缺成功记录号"
        assert r["submit_result"]["record_in_storage"] >= 1, "记录未落桩存储"
        assert r["validation_path"]["error_count"] >= 1, "缺校验失败路径"
        assert r["pass"] is True
        for shot in (r["success_screenshot"], r["validation_screenshot"]):
            assert (ROOT / "evidence" / "forms" / shot).is_file(), f"缺截图 {shot}"


def test_issue_list():
    md = (ROOT / "issues" / "issue_list.md").read_text(encoding="utf-8")
    assert "ISSUE-001" in md and "ISSUE-002" in md
    # 问题清单引用的截图真实存在
    raw = json.loads(MATRIX_RAW.read_text(encoding="utf-8"))
    for cell in raw.values():
        if not cell["pass"]:
            assert (ROOT / cell["screenshot"]).is_file(), f"问题格截图缺失 {cell['screenshot']}"


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
