"""设备类定义（4 类，对应订单「桌面、平板、手机 iOS Safari 与安卓 Chrome」）。

iOS Safari 的工程近似 = WebKit 引擎 + iPhone 设备模拟（iOS Safari 本身即 WebKit 内核）；
安卓 Chrome = Chromium + Pixel 设备模拟。设备描述符由 Playwright 提供。
"""

DESKTOP = {
    "key": "desktop",
    "label": "桌面",
    "engine": "chromium",
    "device": None,
    "viewport": {"width": 1366, "height": 768},
    "ua_suffix": None,
}

TABLET = {
    "key": "tablet",
    "label": "平板",
    "engine": "chromium",
    "device": "iPad (gen 7)",
    "viewport": None,
}

IOS_SAFARI = {
    "key": "mobile_ios_safari",
    "label": "手机 iOS Safari",
    "engine": "webkit",
    "device": "iPhone 13",
    "viewport": None,
}

ANDROID_CHROME = {
    "key": "mobile_android_chrome",
    "label": "手机 安卓 Chrome",
    "engine": "chromium",
    "device": "Pixel 5",
    "viewport": None,
}

DEVICES = [DESKTOP, TABLET, IOS_SAFARI, ANDROID_CHROME]

# 慢速 3G 参数（与 Chrome DevTools「Slow 3G」预设同源：400ms 延迟 / 400 kbps 上下行）
SLOW3G = {
    "latency_ms": 400,
    "throughput_bps": 400 * 1000,  # 400 kbps
    "profile_name": "Slow 3G (DevTools preset equivalent)",
}

# 首屏可见时间关注阈值（秒）——超过即在该页记录上标记重点复核
FIRST_SCREEN_THRESHOLD_S = 5.0

BASE_URL = "http://127.0.0.1:8322"

PAGES = [
    ("index.html", "首页"),
    ("about.html", "关于"),
    ("spaces.html", "空间介绍"),
    ("events.html", "活动日历"),
    ("stats.html", "产业方向统计"),
    ("booking.html", "参观预约"),
    ("apply.html", "入会申请"),
]


def launch(pw, engine):
    """启动浏览器；chromium 显式指完整内核路径（headless-shell 未安装时兜底）。"""
    bt = {"chromium": pw.chromium, "webkit": pw.webkit}[engine]
    kwargs = {}
    if engine == "chromium":
        kwargs["executable_path"] = bt.executable_path
    return bt.launch(**kwargs)


def device_desc(pw, dev):
    """设备描述符（Playwright 顶层 devices 字典）。"""
    return pw.devices[dev["device"]] if dev["device"] else None
