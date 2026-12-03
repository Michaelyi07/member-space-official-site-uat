#!/usr/bin/env python3
"""生成官网 7 个静态页面（虚构演示站）。运行：python tools/gen_pages.py
页面清单（订单范围逐字）：首页、关于、空间介绍、活动日历、产业方向统计、参观预约、入会申请
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "site"

NAV = [
    ("index.html", "首页"),
    ("about.html", "关于"),
    ("spaces.html", "空间介绍"),
    ("events.html", "活动日历"),
    ("stats.html", "产业方向统计"),
    ("booking.html", "参观预约"),
    ("apply.html", "入会申请"),
]

def page(title, body, desc="", h1=None):
    nav = "\n".join(
        f'        <a href="{href}">{label}</a>' for href, label in NAV
    )
    h1_block = (f'<section class="page-title"><div class="container"><h1>{h1}</h1></div></section>\n'
                if h1 else "")
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} - 拾光汇 · 会员空间平台</title>
<meta name="description" content="{desc}">
<link rel="icon" href="data:,">
<link rel="stylesheet" href="assets/css/style.css">
</head>
<body>
<header class="site-header">
  <div class="container">
    <div class="brand">拾光汇 · 会员空间平台</div>
    <nav class="main-nav">
{nav}
    </nav>
  </div>
</header>
<main>
{h1_block}{body}
</main>
<footer class="site-footer">
  <div class="container">拾光汇 · 会员空间平台（虚构演示站点，仅用于跨设备与慢网检查交付）</div>
</footer>
<script src="assets/js/mock-api.js"></script>
<script src="assets/js/forms.js"></script>
<script src="assets/js/main.js"></script>
</body>
</html>
"""

def card(idx, name, desc):
    return f"""      <div class="card">
        <img class="lazy" data-src="assets/img/space-{idx:02d}.svg" alt="{name}">
        <div class="card-body"><h3>{name}</h3><p>{desc}</p></div>
      </div>"""

def lazy_img(idx, alt):
    return f'<img class="lazy" data-src="assets/img/space-{idx:02d}.svg" alt="{alt}">'

PAGES = {}

PAGES["index.html"] = page("首页", """
  <section class="hero">
    <div class="container">
      <h1>让每一次相遇，都成为生意的机会</h1>
      <p>面向成长型企业的商务会员空间：联合办公、产业资源对接、活动与社群，一站连接 100 家会员企业。</p>
      <a class="btn btn-primary" href="booking.html">预约参观</a>
      <a class="btn btn-outline" href="apply.html">申请入会</a>
    </div>
  </section>
  <section class="block">
    <div class="container">
      <div class="stats-row">
        <div class="stat"><div class="num">100+</div><div class="label">会员企业</div></div>
        <div class="stat"><div class="num">6</div><div class="label">产业方向</div></div>
        <div class="stat"><div class="num">240</div><div class="label">年度活动</div></div>
        <div class="stat"><div class="num">85%</div><div class="label">资源对接率</div></div>
      </div>
    </div>
  </section>
  <section class="block">
    <div class="container">
      <h2>精选空间</h2>
      <p class="lead">从独立办公室到路演大厅，按需选择。</p>
      <div class="grid">
""" + "\n".join(card(i, n, d) for i, (n, d) in enumerate([
    ("智能会议室", "8-20 人，视频会议与投屏齐备"),
    ("开放工位区", "灵活工位，即租即用"),
    ("路演大厅", "120 人规模，活动与发布首选"),
    ("商务洽谈室", "安静私密的会客环境"),
], 1)) + """
      </div>
      <p style="margin-top:16px"><a href="spaces.html">查看全部空间 →</a></p>
    </div>
  </section>
""", desc="会员空间平台官网首页")

PAGES["about.html"] = page("关于", """
  <section class="block">
    <div class="container">
      <h2>关于我们</h2>
      <p class="lead">拾光汇起步于一座 4000 平方米的联合办公空间，服务约 100 家会员企业；目前正在从「场地运营方」升级为「产业资源连接平台」。</p>
      """ + lazy_img(5, "品牌故事配图") + """
    </div>
  </section>
  <section class="block">
    <div class="container">
      <h2>发展历程</h2>
      <ul class="item-list">
        <li><h3>第 1 年 · 空间起航</h3><div class="meta">首个联合办公空间开放运营，首批 30 家企业入驻。</div></li>
        <li><h3>第 2 年 · 社群成型</h3><div class="meta">月度行业沙龙常态化，会员破 60 家。</div></li>
        <li><h3>第 3 年 · 平台升级</h3><div class="meta">上线产业资源对接与商机流转，会员企业达到 100 家。</div></li>
      </ul>
    </div>
  </section>
""", desc="关于会员空间平台", h1="关于我们")

PAGES["spaces.html"] = page("空间介绍", """
  <section class="block">
    <div class="container">
      <h2>空间介绍</h2>
      <p class="lead">六类空间，覆盖从日常办公到大型活动的全部场景。</p>
      <div class="grid">
""" + "\n".join(card(i, n, d) for i, (n, d) in enumerate([
    ("独立办公室", "2-10 人封闭办公，拎包入住"),
    ("开放工位区", "灵活工位，按月或按日计费"),
    ("智能会议室", "8-20 人，视频会议与投屏齐备"),
    ("商务洽谈室", "安静私密的会客环境"),
    ("路演大厅", "120 人规模，活动与发布首选"),
    ("共享会客厅", "轻松氛围的社交与洽谈场所"),
], 1)) + """
      </div>
      <h2 style="margin-top:24px">规格一览</h2>
      <table class="data">
        <tr><th>空间</th><th>容量</th><th>计费方式</th></tr>
        <tr><td>独立办公室</td><td>2-10 人</td><td>按月</td></tr>
        <tr><td>开放工位区</td><td>1 人/位</td><td>按月 / 按日</td></tr>
        <tr><td>智能会议室</td><td>8-20 人</td><td>按小时</td></tr>
        <tr><td>商务洽谈室</td><td>4-8 人</td><td>按小时</td></tr>
        <tr><td>路演大厅</td><td>120 人</td><td>按场</td></tr>
        <tr><td>共享会客厅</td><td>20 人</td><td>会员免费</td></tr>
      </table>
    </div>
  </section>
""", desc="空间介绍", h1="空间介绍")

PAGES["events.html"] = page("活动日历", """
  <section class="block">
    <div class="container">
      <h2>活动日历</h2>
      <p class="lead">近期活动一览（虚构数据）。</p>
      <table class="data">
        <tr><th>日期</th><th>活动</th><th>形式</th><th>面向</th></tr>
        <tr><td>12-08</td><td>智能制造产业对接会</td><td>线下</td><td>会员企业</td></tr>
        <tr><td>12-15</td><td>跨境贸易政策解读</td><td>线上</td><td>全员</td></tr>
        <tr><td>12-19</td><td>新消费品牌共创沙龙</td><td>线下</td><td>会员企业</td></tr>
        <tr><td>12-26</td><td>年景展望：产业方向圆桌</td><td>线下</td><td>全员</td></tr>
        <tr><td>01-09</td><td>数字新能源专场路演</td><td>线下</td><td>会员企业</td></tr>
      </table>
    </div>
  </section>
""", desc="活动日历", h1="活动日历")

PAGES["stats.html"] = page("产业方向统计", """
  <section class="block">
    <div class="container">
      <h2>产业方向统计</h2>
      <p class="lead">会员企业产业方向分布（虚构数据，仅演示）。</p>
      <div class="bar-chart">
        <div class="bar-row"><div class="bar-label">智能制造</div><div class="bar-track"><div class="bar-fill" style="width:92%">28 家</div></div></div>
        <div class="bar-row"><div class="bar-label">新消费</div><div class="bar-track"><div class="bar-fill" style="width:72%">22 家</div></div></div>
        <div class="bar-row"><div class="bar-label">跨境贸易</div><div class="bar-track"><div class="bar-fill" style="width:62%">19 家</div></div></div>
        <div class="bar-row"><div class="bar-label">数字新能源</div><div class="bar-track"><div class="bar-fill" style="width:49%">15 家</div></div></div>
        <div class="bar-row"><div class="bar-label">文化内容</div><div class="bar-track"><div class="bar-fill" style="width:39%">12 家</div></div></div>
        <div class="bar-row"><div class="bar-label">其他</div><div class="bar-track"><div class="bar-fill" style="width:13%">4 家</div></div></div>
      </div>
      <h2 style="margin-top:24px">季度商机流转</h2>
      <table class="data">
        <tr><th>季度</th><th>发布商机</th><th>成功对接</th><th>对接率</th></tr>
        <tr><td>Q1</td><td>46</td><td>35</td><td>76%</td></tr>
        <tr><td>Q2</td><td>58</td><td>47</td><td>81%</td></tr>
        <tr><td>Q3</td><td>64</td><td>56</td><td>88%</td></tr>
      </table>
    </div>
  </section>
""", desc="产业方向统计", h1="产业方向统计")

PAGES["booking.html"] = page("参观预约", """
  <section class="block">
    <div class="container">
      <h2>参观预约</h2>
      <p class="lead">留下信息，我们的顾问将安排一次 40 分钟的实地参观。</p>
      <form id="booking-form" class="form-wrap" novalidate>
        <div class="form-field">
          <label for="bk-name">姓名</label>
          <input id="bk-name" name="name" type="text" placeholder="您的姓名">
          <div class="field-error"></div>
        </div>
        <div class="form-field">
          <label for="bk-phone">手机号</label>
          <input id="bk-phone" name="phone" type="tel" placeholder="11 位手机号">
          <div class="field-error"></div>
        </div>
        <div class="form-field">
          <label for="bk-company">企业名称</label>
          <input id="bk-company" name="company" type="text" placeholder="您的企业名称">
          <div class="field-error"></div>
        </div>
        <div class="form-field">
          <label for="bk-date">参观日期</label>
          <input id="bk-date" name="date" type="date">
          <div class="field-error"></div>
        </div>
        <div class="form-field">
          <label for="bk-note">留言</label>
          <textarea id="bk-note" name="note" rows="3" placeholder="想了解哪类空间？（选填）"></textarea>
          <div class="field-error"></div>
        </div>
        <button class="form-submit" type="submit">提交预约</button>
      </form>
      <div id="booking-form-success" class="form-success">
        <h3>预约提交成功</h3>
        <p>预约记录号：<span class="record-id" id="booking-form-record-id"></span></p>
        <p>我们将在 1 个工作日内与您联系确认参观时间。</p>
      </div>
    </div>
  </section>
""", desc="参观预约", h1="参观预约")

PAGES["apply.html"] = page("入会申请", """
  <section class="block">
    <div class="container">
      <h2>入会申请</h2>
      <p class="lead">填写以下信息，审核通过后即可成为会员企业。</p>
      <form id="apply-form" class="form-wrap" novalidate>
        <div class="form-field">
          <label for="ap-name">姓名</label>
          <input id="ap-name" name="name" type="text" placeholder="您的姓名">
          <div class="field-error"></div>
        </div>
        <div class="form-field">
          <label for="ap-phone">手机号</label>
          <input id="ap-phone" name="phone" type="tel" placeholder="11 位手机号">
          <div class="field-error"></div>
        </div>
        <div class="form-field">
          <label for="ap-company">企业名称</label>
          <input id="ap-company" name="company" type="text" placeholder="您的企业名称">
          <div class="field-error"></div>
        </div>
        <div class="form-field">
          <label for="ap-industry">产业方向</label>
          <select id="ap-industry" name="industry">
            <option value="">请选择产业方向</option>
            <option>智能制造</option>
            <option>新消费</option>
            <option>跨境贸易</option>
            <option>数字新能源</option>
            <option>文化内容</option>
            <option>其他</option>
          </select>
          <div class="field-error"></div>
        </div>
        <div class="form-field">
          <label for="ap-intro">企业简介</label>
          <textarea id="ap-intro" name="intro" rows="4" placeholder="简单介绍您的企业（选填）"></textarea>
          <div class="field-error"></div>
        </div>
        <button class="form-submit" type="submit">提交申请</button>
      </form>
      <div id="apply-form-success" class="form-success">
        <h3>申请提交成功</h3>
        <p>申请记录号：<span class="record-id" id="apply-form-record-id"></span></p>
        <p>审核结果将在 3 个工作日内通过短信通知。</p>
      </div>
    </div>
  </section>
""", desc="入会申请", h1="入会申请")

for name, html in PAGES.items():
    (ROOT / name).write_text(html, encoding="utf-8")
    print("wrote", name)
print("done:", len(PAGES), "pages")
