# 跨设备与慢网检查交付包（官网 UAT）

> 虚构演示站点「拾光汇 · 会员空间平台」+ 真实浏览器跨设备/慢网检查产物。
> 本包内所有企业、数据、人名均为虚构；不含任何真实个人信息或企业信息。

## 验收标准对照（AC → 交付物）

| AC 原文 | 对应交付物 | 验证方法 |
|---|---|---|
| 1. 矩阵覆盖 7 个页面 × 4 类设备 | `matrix/check_matrix.csv` / `check_matrix.xlsx` / `check_matrix_detail.csv`；逐格截图 `evidence/matrix/*.jpg` | pytest `tests/test_artifacts.py::test_matrix_28_cells`；28 格逐格结果 + 明细 |
| 2. 慢网条件下记录每个页面的首屏可见时间 | `slow3g/slow3g_timing_log.csv` + `evidence/slow3g/slow3g_raw.json`（7 页 × 2 引擎 × 2 轮）；慢网下懒加载与表单提交见 `evidence/slow3g/slow3g_lazy_forms.json` | pytest `::test_slow3g_log`；每页两轮平均，超阈值(>5s)标记 |
| 3. 入会申请表单在三类设备上都能成功提交（测试环境） | `evidence/forms/form_submissions.json` + 截图 `evidence/forms/*_apply_success.png` | pytest `::test_form_submissions`；4 设备类（桌面/平板/双手机系统）全覆盖，含校验失败路径 |

其他交付物：`issues/issue_list.md`（问题清单，2 条实测问题 + 懒加载专项结论）。

## 目录结构

```
site/                  官网桩实现（7 页静态站，虚构品牌「拾光汇」）
  index/about/spaces/events/stats/booking/apply.html
  assets/css/style.css  assets/js/{main,mock-api,forms}.js  assets/img/*.svg
e2e/                   检查与构建脚本（Playwright 真实浏览器）
  devices.py            4 设备类定义 + 慢速3G参数 + 浏览器启动器
  serve.py              测试期本地静态服务器（仅测试用，非交付部署物）
  run_matrix.py         28 格矩阵检查（显示+交互+懒加载+表单深检查）
  run_slow3g.py         慢速 3G 首屏计时（7页×2引擎×2轮）
  run_forms.py          表单成功提交 + 校验失败路径（4 设备类）
  build_artifacts.py    汇总 CSV/XLSX 交付产物
  run_all.py            一键编排
matrix/                跨设备检查矩阵（CSV + XLSX）
slow3g/                慢网首屏计时日志
issues/                问题清单
evidence/              原始跑测证据（JSON + 截图 + 运行日志）
tests/                 pytest 产物完整性测试
tools/                 站点生成脚本
```

## 运行环境（实测）

- OS：Windows（win32）
- Python 3.13.14；Playwright 1.65.2（浏览器内核 chromium-1255、webkit-2388）；pytest 9.2.0
- XLSX 生成：openpyxl（`pip install -r requirements.txt`）
- 无后端依赖：站点为纯静态 + 浏览器内接口桩，无数据库、无外部 SDK

```bash
pip install -r requirements.txt
python -m playwright install chromium webkit   # 已装内核可跳过
pytest tests/ -q                               # 产物完整性验证
```

## 复现检查（可选，产物已随包提交）

```bash
python tools/gen_pages.py && python tools/gen_images.py   # 重建站点
python e2e/run_all.py                                     # 全量跑测+重建产物
```

`run_all.py` 依次执行：矩阵 28 格 → 慢网 14 行 → 表单 8 项 → 汇总 CSV/XLSX。
跑测期由 `e2e/serve.py` 在本机回环地址临时起一个静态文件服务（端口 8322，仅测试期存在，
非交付部署物）。

## 慢速 3G 方法说明

- Chromium：CDP `Network.emulateNetworkConditions`——与 Chrome DevTools「Slow 3G」预设同一实现
  （400ms 延迟 + 400 kbps 上下行），即开发者工具同源口径。
- WebKit（iOS Safari 内核）：不支持 CDP，采用逐请求等效节流（400ms 延迟 + 按响应体大小折算
  传输时间），日志 `metric_used` 字段如实标注各轮实际采用的指标。
- 首屏可见时间取值链：LCP（首选）→ FCP（兜底）→ loadEventEnd（最终兜底）；
  实测 Playwright 1.65.2 的 WebKit 内核同样支持 LCP，故两引擎记录均为 LCP 观测值。

## 慢网下的懒加载与表单提交（范围句全三项）

除首屏计时外，同在「慢速 3G」节流下执行：
- 图片懒加载：7 页 × 2 引擎，逐图轮询等待真实加载（`evidence/slow3g/slow3g_lazy_forms.json` 的 `lazy` 块）；
- 表单提交：参观预约 + 入会申请，两引擎各成功提交一次（同文件 `forms` 块，含提交耗时与记录号）。

## 接口对接点（依赖 S4-SITE 正式后端时替换）

站点表单当前走浏览器内接口桩（`site/assets/js/mock-api.js`），不发任何网络请求。
正式环境对接点：

| 桩函数 | 正式端点 | 说明 |
|---|---|---|
| `MockAPI.submit('application', payload)` | `POST /api/v1/applications` | 入会申请，返回 `{record_id}` |
| `MockAPI.submit('booking', payload)` | `POST /api/v1/bookings` | 参观预约，返回 `{record_id}` |

替换方式：将 `site/assets/js/forms.js` 中 `window.MockAPI.submit(...)` 改为 `fetch` 调用上述端点即可，校验规则同 `mock-api.js` 中 `rules`。

## 边界声明

- 覆盖：28 格显示/交互矩阵、慢网首屏计时、懒加载检查、双表单深检查、问题清单。
- 不覆盖（订单排除项）：性能优化、问题修复实现、真实会员数据、第三方 SDK。
- 修订轮次：1 轮。
