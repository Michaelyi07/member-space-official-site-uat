# 问题清单（官网跨设备与慢网检查）

> 来源：2026-12-03 真实浏览器跑测（Playwright 1.65.2，Chromium-1255 + WebKit-2388）。
> 28 格矩阵中 26 格通过、2 格发现问题；两条问题同根因，均按订单口径**只记录不修复**
> （订单排除项：性能优化与修复实现不在本单范围内）。

## ISSUE-001 关于页在 iPhone（iOS Safari）横向溢出 266px

- **页面**：about.html（关于）
- **设备/网络 profile**：iPhone 13 模拟（WebKit 引擎，iOS Safari 同源内核），常规网络
- **严重度**：中（正文内容被裁出可视区，移动端无法完整浏览）
- **复现步骤**：
  1. 用 iPhone 13 视口（390×844，DPR 3）打开 `about.html`
  2. 页面加载完成后执行 `document.documentElement.scrollWidth - document.documentElement.clientWidth`
  3. 实测差值 266px，页面出现横向滚动
- **根因定位**：about 页正文中的品牌配图（`assets/img/space-05.svg`，宽 640px）为直接嵌入的
  `<img>`，无宽度约束；全站 CSS 只对 `.card img` 做了 `width:100%` 约束（见
  `site/assets/css/style.css`），非卡片图片未覆盖。
- **截图**：`evidence/matrix/mobile_ios_safari_about.jpg`
- **修复建议（不在本单执行）**：全局样式增加 `main img { max-width: 100%; height: auto; }`
- **懒加载滚动位置记录**：图片本身懒加载正常（滚动至页面底部后 `data-lazy-state=loaded`、
  `naturalWidth=640`）；溢出发生在图片加载完成后（滚动位置约为页面 40% 处，图进入视口时）。

## ISSUE-002 关于页在安卓（Chrome）横向溢出 263px

- **页面**：about.html（关于）
- **设备/网络 profile**：Pixel 5 模拟（Chromium 引擎，安卓 Chrome），常规网络
- **严重度**：中（同 ISSUE-001）
- **复现步骤**：同 ISSUE-001，设备换成 Pixel 5 视口（393×851，DPR 2.75）
- **根因定位**：与 ISSUE-001 同根因（未约束宽度的嵌入图片）
- **截图**：`evidence/matrix/mobile_android_chrome_about.jpg`
- **修复建议（不在本单执行）**：同 ISSUE-001

## 懒加载专项结论

- 常规网络：7 个页面 × 4 设备类的懒加载检查全部通过：每页所有 `img.lazy` 滚动到底后均真实
  完成加载（`naturalWidth > 0`）。发现的问题均为布局溢出，与懒加载机制无关；懒加载相关问题
  为 0 条。逐格复核见 `evidence/matrix/matrix_raw.json` 的 `lazy_images` 字段与截图。
- 慢速 3G：7 页 × 2 引擎在节流下逐图轮询等待，全部真实加载完成（`evidence/slow3g/
  slow3g_lazy_forms.json` 的 `lazy` 块）。滚动位置为页面底部
  （`window.scrollTo(0, document.body.scrollHeight)`）。

## 慢网表单提交结论

慢速 3G 节流下，参观预约与入会申请表单在两引擎（Chromium / WebKit）各成功提交一次，
共 4 条记录，含记录号与提交耗时（`evidence/slow3g/slow3g_lazy_forms.json` 的 `forms` 块）。

## 检查准备期间发现并已修正的问题（非交付问题，留档说明）

以下问题在正式跑测前的脚本联调阶段发现，**交付站点已修正**，正式 28 格矩阵中不存在：

1. 全站 favicon 引用 404（控制台错误）→ 页面头加空 data-URI 图标。
2. 除首页外 6 页缺 `<h1>` 主标题（SEO/可访问性结构问题）→ 每页补 `.page-title h1`。

## 表单深检查结论（参观预约 + 入会申请）

- 4 个设备类 × 2 个表单全部：字段聚焦态正常（`data-focus-state=focused`）、
  校验失败路径错误消息可见（姓名留空 + 非法手机号 → 逐字段错误文案渲染，见截图）、
  成功提交后成功态展示且生成 `REC-` 前缀记录号。
- 逐设备记录与截图见 `evidence/forms/form_submissions.json` 与 `evidence/forms/*.png`。
