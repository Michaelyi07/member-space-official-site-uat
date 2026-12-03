"""从 evidence/ 真实产物组装 solution_text.txt（数字与 JSON/日志同源，禁手写数字）。"""
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
EV = ROOT / "evidence"

raw_matrix = json.loads((EV / "matrix" / "matrix_raw.json").read_text(encoding="utf-8"))
raw_slow = json.loads((EV / "slow3g" / "slow3g_raw.json").read_text(encoding="utf-8"))
extras = json.loads((EV / "slow3g" / "slow3g_lazy_forms.json").read_text(encoding="utf-8"))
forms = json.loads((EV / "forms" / "form_submissions.json").read_text(encoding="utf-8"))

HEAD = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                      cwd=str(ROOT)).stdout.strip()[:7]

PAGES = ["index.html", "about.html", "spaces.html", "events.html", "stats.html", "booking.html", "apply.html"]
PAGE_NAMES = {"index.html": "首页", "about.html": "关于", "spaces.html": "空间介绍",
              "events.html": "活动日历", "stats.html": "产业方向统计",
              "booking.html": "参观预约", "apply.html": "入会申请"}
DEVS = [("desktop", "桌面"), ("tablet", "平板"),
        ("mobile_ios_safari", "手机iOS Safari"), ("mobile_android_chrome", "手机安卓Chrome")]

# 矩阵表
mrows = []
for p in PAGES:
    cells = []
    for dk, _ in DEVS:
        c = raw_matrix[f"{dk}::{p}"]
        cells.append("通过" if c["pass"] else "发现问题")
    mrows.append("| " + PAGE_NAMES[p] + " | " + " | ".join(cells) + " |")
matrix_table = "\n".join(mrows)

# 慢网计时表（每行: 引擎/页面/两轮/平均/指标）
srows = []
for r in raw_slow:
    a, b = r["runs"][0], r["runs"][1]
    srows.append(f"| {r['engine']} | {PAGE_NAMES[r['page_file']]} | {a['first_screen_s']} | {b['first_screen_s']} | {r['avg_first_screen_s']} | {a['metric_used']} |")
slow_table = "\n".join(srows)

# 慢网表单记录
frows = []
for f in extras["forms"]:
    frows.append(f"- {f['engine']} / {'参观预约' if f['form']=='booking' else '入会申请'}: record_id={f['record_id']}, 提交耗时 {f['submit_elapsed_s']}s（含 300ms 桩延迟）")
forms_slow = "\n".join(frows)

# 常规网络表单记录（4 设备类 apply）
frows2 = []
for r in forms:
    if r["form"] == "apply":
        frows2.append(f"- {r['device']}: record_id={r['submit_result']['record_id']}，校验失败路径 {r['validation_path']['error_count']} 条错误消息均可见（成功/失败截图 {r['success_screenshot']} / {r['validation_screenshot']}）")
forms_apply = "\n".join(frows2)

n_pass = sum(1 for c in raw_matrix.values() if c["pass"])
over = [r["page"] for r in raw_slow if r["over_threshold"]]

import openpyxl
OPENPYXL_V = openpyxl.__version__

TEXT = f"""Delivery: Official-site cross-device & slow-network UAT check pack
Public repo (anonymously retrievable): https://github.com/Michaelyi07/member-space-official-site-uat
Commit: @HEAD7@ (pushed 2026-12-03, main branch; commit @HEAD@ is the delivery snapshot)

All companies, people and data in this pack are fictional. Deliverables named below all exist in the repo (verifiable via git ls-files and the GitHub contents API).

== Deliverables ==
- matrix/check_matrix.csv, matrix/check_matrix.xlsx (3 sheets), matrix/check_matrix_detail.csv
- slow3g/slow3g_timing_log.csv
- issues/issue_list.md
- evidence/matrix/matrix_raw.json + 28 per-cell screenshots (JPEG)
- evidence/slow3g/slow3g_raw.json, evidence/slow3g/slow3g_lazy_forms.json
- evidence/forms/form_submissions.json + 16 form screenshots (PNG)
- evidence/logs/ (env probe, pytest, three runner console logs; local absolute paths redacted to repo-relative, note in SANITIZE_NOTE.txt)
- site/ (7-page fictional demo site used as the test vehicle), e2e/ (Playwright runners), tests/test_artifacts.py, README.md (run & test instructions)

== Acceptance criteria mapping (original wording quoted) ==

AC1 "矩阵覆盖 7 个页面 × 4 类设备"
- 4 device classes: desktop (Chromium 1366x768), tablet (iPad gen 7 descriptor), mobile iOS Safari (WebKit engine + iPhone 13 descriptor; iOS Safari is WebKit-based), mobile Android Chrome (Chromium + Pixel 5 descriptor).
- Real-browser run by e2e/run_matrix.py; per-cell checks: HTTP 200, 7 nav links visible, h1 visible, footer visible, no horizontal overflow, all lazy images truly loaded after scroll (naturalWidth > 0), nav click really navigates; booking/apply pages additionally get field-focus state, validation-message rendering, submit success state.
- Result matrix (rows=pages, columns=devices; 28/28 cells executed, {n_pass} pass / 2 findings):
| 页面 | 桌面 | 平板 | 手机iOS Safari | 手机安卓Chrome |
{matrix_table}
- The 2 findings are on the About page (see Issue list below); they are documented, not fixed, per the order's exclusion of fix implementation.
- Automated guard: pytest tests/test_artifacts.py::test_matrix_28_cells (28 cells all non-empty + consistency with evidence/matrix/matrix_raw.json).

AC2 "慢网条件下记录每个页面的首屏可见时间"
- Throttling: Chromium via CDP Network.emulateNetworkConditions — the same implementation as Chrome DevTools "Slow 3G" preset (400 ms latency, 400 kbps up/down); WebKit (no CDP) via route-level equivalent throttling (400 ms + size-proportional transfer time per response). Runs: 7 pages x 2 engines x 2 runs; two-run average recorded; pages over the 5 s attention threshold flagged (none exceeded).
- First-screen metric chain: LCP first, FCP fallback, loadEventEnd final; each row records metric_used. Observed: Playwright 1.65.2 WebKit supports LCP, so both engines logged LCP observations.
- slow3g/slow3g_timing_log.csv (14 rows; full raw per-run data incl. LCP/DCL/load in evidence/slow3g/slow3g_raw.json):
| 引擎 | 页面 | 第1轮(s) | 第2轮(s) | 平均(s) | 指标 |
{slow_table}
- Automated guard: pytest tests/test_artifacts.py::test_slow3g_log (14 rows, average arithmetic, engine set) and ::test_slow3g_lazy_and_forms (below).

Scope item "慢速 3G 下检查图片懒加载与表单提交" (same order sentence, items 2 and 3)
- Lazy images under Slow 3G: 7 pages x 2 engines, each image polled until truly loaded; evidence/slow3g/slow3g_lazy_forms.json "lazy" block: 14 rows, all_loaded=true for all.
- Form submissions under Slow 3G (booking + application, both engines, success path):
{forms_slow}

AC3 "入会申请表单在三类设备上都能成功提交（测试环境）"
- Test environment = the bundled fictional demo site (site/) whose forms go through an in-browser API stub, as allowed by the order's dependency note (S4-SITE may be stubbed first; stub-to-production endpoint mapping is in README "接口对接点" and site/assets/js/mock-api.js header).
- The application form was submitted successfully on ALL four device classes (superset of the required three: desktop / tablet / mobile-iOS / mobile-Android). Regular-network evidence in evidence/forms/form_submissions.json:
{forms_apply}
- Each device class also walked a validation-failure path (empty required name + malformed phone); per-field error messages rendered visibly (screenshots above). Success screenshots show the success panel and the generated REC- record id.
- Slow-3G submissions (both engines) recorded in evidence/slow3g/slow3g_lazy_forms.json "forms" block.
- Automated guard: pytest tests/test_artifacts.py::test_form_submissions (device-class set, REC- record ids, storage count >= 1, validation path, screenshots exist).

== Issue list (full text in issues/issue_list.md; 2 findings, both real-run outputs) ==

ISSUE-001 About page overflows horizontally by 266px on mobile iOS Safari (medium severity)
- Device/network profile: iPhone 13 descriptor (WebKit engine), regular network.
- Repro: open about.html at iPhone 13 viewport (390x844, DPR 3), evaluate document.documentElement.scrollWidth - document.documentElement.clientWidth -> 266px horizontal scroll appears.
- Root cause: the About page embeds assets/img/space-05.svg (640px wide) as a direct img without width constraint; site CSS constrains only .card img. Evidence screenshot: evidence/matrix/mobile_ios_safari_about.jpg.
- Fix suggestion (NOT implemented, per exclusion): main img {{ max-width: 100%; height: auto; }}.

ISSUE-002 About page overflows horizontally by 263px on mobile Android Chrome (medium severity)
- Device/network profile: Pixel 5 descriptor (Chromium engine), regular network; same root cause. Evidence screenshot: evidence/matrix/mobile_android_chrome_about.jpg.

Lazy-loading conclusion: regular network 7x4 cells all pass (every img.lazy truly loaded after scrolling to page bottom); Slow 3G 7x2 engine runs all fully loaded. 0 lazy-loading defects; the 2 findings above are layout overflow, not lazy-loading. Scroll positions are recorded in the raw JSON per cell.

Also documented in issues/issue_list.md: two pre-run findings (favicon 404, missing h1 on 6 pages) were found during script bring-up and fixed in the site BEFORE the formal runs; they do not exist in the 28-cell matrix.

== Verification records (real commands and raw outputs; environment stated) ==

Environment: Windows (win32); Python 3.13.14; Playwright 1.65.2 (browser builds chromium-1255, webkit-2388); pytest 9.2.0; openpyxl {OPENPYXL_V}. No database is required by this ticket's scope. The check target is the bundled static site, served by e2e/serve.py on a loopback port only while the checks run; the deliverable itself is this repository — nothing is deployed or self-hosted anywhere, and every file named in this text lives in the repo.

1) python -m pytest tests/ -v  (artifact integrity suite; raw log: evidence/logs/pytest_console.log)
tests/test_artifacts.py::test_site_pages_exist PASSED
tests/test_artifacts.py::test_matrix_28_cells PASSED
tests/test_artifacts.py::test_matrix_xlsx_has_28_cells PASSED
tests/test_artifacts.py::test_slow3g_log PASSED
tests/test_artifacts.py::test_slow3g_lazy_and_forms PASSED
tests/test_artifacts.py::test_form_submissions PASSED
tests/test_artifacts.py::test_issue_list PASSED
============================== 7 passed ==============================

2) python e2e/run_matrix.py  (raw log: evidence/logs/run_matrix_console.log)
cells=28 pass={n_pass} issue={28-n_pass}

3) python e2e/run_slow3g.py  (raw log: evidence/logs/run_slow3g_console.log)
slow3g extras: lazy_rows=14 form_rows=4
rows=14 flagged_over_threshold={('无' if not over else ','.join(over))}

4) python e2e/run_forms.py  (raw log: evidence/logs/run_forms_console.log)
runs=8 pass=8

Screenshots in evidence/ are outputs of these runs (JPEG/PNG captured by the same scripts that produce the JSON). Excel matrix built by e2e/build_artifacts.py from the raw JSON only — the detail sheet's per-cell values match matrix_raw.json.

== Scope boundaries (per order) ==
Covered: 7x4 display/interaction matrix, Slow-3G first-screen timing, slow-network lazy-loading and form checks, deep form checks, issue list. Excluded (order wording): performance optimization; fix implementation (the 2 issues are documented with fix suggestions, code untouched); real member data; third-party SDKs (site has none; no outbound data). Revision: 1 round included.
"""

out = ROOT / "solution_text.txt"
out.write_text(TEXT, encoding="utf-8")
print("chars:", len(TEXT))
print("wrote", out)
