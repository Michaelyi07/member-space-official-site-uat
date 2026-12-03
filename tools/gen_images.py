#!/usr/bin/env python3
"""生成 12 张空间配图 SVG（轻量、git 友好）。运行：python tools/gen_images.py"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "site" / "assets" / "img"
ROOT.mkdir(parents=True, exist_ok=True)

PALETTE = [
    ("#1a5c4a", "#2e8b6f", "#c8a45c"),
    ("#2c3e6b", "#4a6ba8", "#d9b96a"),
    ("#6b4a2c", "#a87c4a", "#e0c48a"),
    ("#4a2c6b", "#7c5aa8", "#c9a0dc"),
    ("#2c6b4a", "#4aa87c", "#8ad0b0"),
    ("#6b2c3e", "#a84a5e", "#dca0ae"),
]

NAMES = [
    "智能会议室", "开放工位区", "路演大厅", "商务洽谈室",
    "独立办公室", "共享会客厅", "品牌故事", "空间实景一",
    "空间实景二", "空间实景三", "空间实景四", "空间实景五",
]

W, H = 640, 360
for i, (name, (c1, c2, c3)) in enumerate(zip(NAMES, (PALETTE * 2)), 1):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <defs>
    <linearGradient id="g{i}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/>
    </linearGradient>
  </defs>
  <rect width="{W}" height="{H}" fill="url(#g{i})"/>
  <circle cx="{W*0.78:.0f}" cy="{H*0.28:.0f}" r="70" fill="{c3}" opacity="0.35"/>
  <rect x="60" y="{H-130}" width="180" height="90" rx="6" fill="#ffffff" opacity="0.18"/>
  <rect x="260" y="{H-100}" width="120" height="60" rx="6" fill="#ffffff" opacity="0.14"/>
  <rect x="400" y="{H-150}" width="150" height="110" rx="6" fill="#ffffff" opacity="0.10"/>
  <text x="48" y="96" font-family="PingFang SC, Microsoft YaHei, sans-serif" font-size="30" fill="#ffffff" opacity="0.92">{name}</text>
  <text x="48" y="128" font-family="PingFang SC, Microsoft YaHei, sans-serif" font-size="14" fill="#ffffff" opacity="0.6">拾光汇 · 会员空间平台（示意插画）</text>
</svg>
'''
    p = ROOT / f"space-{i:02d}.svg"
    p.write_text(svg, encoding="utf-8")
    print("wrote", p.name)
print("done")
