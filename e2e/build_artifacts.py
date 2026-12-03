#!/usr/bin/env python3
"""从 evidence/ 原始 JSON 生成交付级产物：
- matrix/check_matrix.csv + check_matrix.xlsx（AC1：7 页 × 4 设备 = 28 格）
- slow3g/slow3g_timing_log.csv（AC2：每页首屏可见时间，两轮平均）
运行：python e2e/build_artifacts.py（需先跑 run_matrix / run_slow3g / run_forms）
"""
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = ["index.html", "about.html", "spaces.html", "events.html", "stats.html", "booking.html", "apply.html"]
PAGE_NAMES = {"index.html": "首页", "about.html": "关于", "spaces.html": "空间介绍",
              "events.html": "活动日历", "stats.html": "产业方向统计",
              "booking.html": "参观预约", "apply.html": "入会申请"}
DEVICES = [("desktop", "桌面"), ("tablet", "平板"),
           ("mobile_ios_safari", "手机 iOS Safari"), ("mobile_android_chrome", "手机 安卓 Chrome")]


def build_matrix():
    raw = json.loads((ROOT / "evidence" / "matrix" / "matrix_raw.json").read_text(encoding="utf-8"))
    # 逐格结果矩阵（28 格）与逐检查项明细
    grid = []
    detail = []
    for page_file in PAGES:
        row = [PAGE_NAMES[page_file]]
        for dkey, dlabel in DEVICES:
            cell = raw[f"{dkey}::{page_file}"]
            row.append("通过" if cell["pass"] else "发现问题")
            detail.append({
                "设备": cell["device"], "页面": cell["page"],
                "结果": "通过" if cell["pass"] else "发现问题",
                "HTTP状态": cell["http_status"],
                "导航7项齐全": cell["checks"]["nav_count_7"],
                "无横向溢出": cell["checks"]["no_horizontal_overflow"],
                "懒加载图片全部加载": cell["checks"]["lazy_images"]["all_loaded"],
                "导航点击跳转": cell["checks"]["nav_click_navigates"],
                "校验消息可见(表单页)": cell["checks"].get("validation_message_visible", "-"),
                "问题": "; ".join(cell["issues"]) or "-",
                "截图": cell["screenshot"],
            })
        grid.append(row)

    all_pass = all(r[i] == "通过" for r in grid for i in range(1, 5))
    csv_path = ROOT / "matrix" / "check_matrix.csv"
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["页面", "桌面", "平板", "手机 iOS Safari", "手机 安卓 Chrome"])
        w.writerows(grid)
        w.writerow(["覆盖情况", "7 页面 × 4 设备类 = 28 格全部执行", "", "", ""])

    # 逐检查项明细 CSV
    detail_path = ROOT / "matrix" / "check_matrix_detail.csv"
    with open(detail_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(detail[0].keys()))
        w.writeheader()
        w.writerows(detail)
    return grid, detail, all_pass


def build_matrix_xlsx(grid, detail):
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "跨设备检查矩阵"
    header = ["页面", "桌面", "平板", "手机 iOS Safari", "手机 安卓 Chrome"]
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="1A5C4A")
        c.font = Font(bold=True, color="FFFFFF")
    for row in grid:
        ws.append(row)
    ws.append([])
    ws.append(["覆盖情况", "7 页面 × 4 设备类 = 28 格全部执行"])
    ws.append(["执行方式", "Playwright 真实浏览器（Chromium + WebKit）自动检查，逐格截图见 evidence/matrix/"])
    ws.column_dimensions["A"].width = 16
    for col in "BCDE":
        ws.column_dimensions[col].width = 18
    for row in ws.iter_rows(min_row=2, max_row=8, min_col=2, max_col=5):
        for c in row:
            c.alignment = Alignment(horizontal="center")

    ws2 = wb.create_sheet("逐格检查明细")
    ws2.append(list(detail[0].keys()))
    for c in ws2[1]:
        c.font = Font(bold=True)
    for d in detail:
        ws2.append(list(d.values()))

    ws3 = wb.create_sheet("慢网首屏计时")
    slow = json.loads((ROOT / "evidence" / "slow3g" / "slow3g_raw.json").read_text(encoding="utf-8"))
    ws3.append(["引擎", "页面", "第1轮(秒)", "第2轮(秒)", "两轮平均(秒)", "指标", "超阈值(>5s)"])
    for c in ws3[1]:
        c.font = Font(bold=True)
    for r in slow:
        ws3.append([r["engine"], r["page"], r["runs"][0]["first_screen_s"], r["runs"][1]["first_screen_s"],
                    r["avg_first_screen_s"], r["runs"][0]["metric_used"], "是" if r["over_threshold"] else "否"])

    path = ROOT / "matrix" / "check_matrix.xlsx"
    wb.save(path)
    return path


def build_slow3g_log():
    raw = json.loads((ROOT / "evidence" / "slow3g" / "slow3g_raw.json").read_text(encoding="utf-8"))
    path = ROOT / "slow3g" / "slow3g_timing_log.csv"
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["引擎", "页面", "页面文件", "第1轮首屏可见(秒)", "第2轮首屏可见(秒)",
                    "两轮平均(秒)", "所用指标", "DOMContentLoaded(秒)", "load(秒)",
                    "阈值(秒)", "是否超阈值"])
        for r in raw:
            w.writerow([r["engine"], r["page"], r["page_file"],
                        r["runs"][0]["first_screen_s"], r["runs"][1]["first_screen_s"],
                        r["avg_first_screen_s"], r["runs"][0]["metric_used"],
                        r["runs"][0]["dom_content_loaded_s"], r["runs"][0]["load_event_end_s"],
                        r["threshold_s"], "是" if r["over_threshold"] else "否"])
    return path


def main():
    grid, detail, all_pass = build_matrix()
    xlsx = build_matrix_xlsx(grid, detail)
    log = build_slow3g_log()
    print(f"matrix cells={len(grid)}x5 all_pass={all_pass}")
    print("wrote", xlsx.name, log.name)


if __name__ == "__main__":
    main()
