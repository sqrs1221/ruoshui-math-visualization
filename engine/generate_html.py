# -*- coding: utf-8 -*-
"""生成《数学视觉奇观》100 集交互 HTML。

真源:
  - docs/master-plan.md        百集标题/钩子/核心公式/视觉设计/专项质检
  - engine/html_assets/episodes_data.py  每集场景与参数配置
  - engine/html_assets/{style.css,engine.js,scenes_*.js}  共享引擎与场景代码

产物:html/index.html + html/EP001.html … html/EP100.html
每集为单文件,公式由 KaTeX 在线渲染(离线时回退为文本公式),双击即可在浏览器打开;画面为真实数学计算的
Canvas 实时渲染,不代表该集 4K 短片已完成(制作状态以 README 为准)。

用法:python3 engine/generate_html.py
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "engine" / "html_assets"
OUT = ROOT / "html"
# 站内链接版本号:每次发布修复时递增,绕过浏览器对旧页面的缓存
VERSION = "20261221f"
VQ = f"?v={VERSION}"
sys.path.insert(0, str(ASSETS))
from episodes_data import EP  # noqa: E402

DECADES = [
    ("高维空间", "深蓝、紫晶、琥珀 · 投影与切片", "#38bdf8", "#a78bfa", "#fbbf24"),
    ("分形宇宙", "金绿、深海蓝 · 无限递归", "#34d399", "#0ea5e9", "#fde68a"),
    ("混沌与动力系统", "暖红、冷青 · 轨迹与状态场", "#fb7185", "#22d3ee", "#fbbf24"),
    ("拓扑与曲面", "珠光、玻璃 · 连续变形", "#c4b5fd", "#7dd3fc", "#fbcfe8"),
    ("复变与数论", "相位色图、午夜蓝", "#818cf8", "#e879f9", "#fde68a"),
    ("微积分与场论", "墨蓝、白、少量橙 · 清晰示意", "#7dd3fc", "#e2e8f0", "#fb923c"),
    ("数学曲面艺术", "金属、陶瓷、体积光", "#fbbf24", "#a78bfa", "#67e8f9"),
    ("几何与对称性", "晶体、几何镶嵌", "#fde68a", "#34d399", "#93c5fd"),
    ("数学物理", "深空、光谱、科学色标", "#60a5fa", "#f472b6", "#fde68a"),
    ("数学终极奇观", "多主题融合与回顾", "#c084fc", "#38bdf8", "#fbbf24"),
]


def parse_master_plan():
    rows = []
    text = (ROOT / "docs" / "master-plan.md").read_text(encoding="utf-8")
    for line in text.splitlines():
        if re.match(r"\| EP\d{3} \|", line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) != 6:
                raise ValueError(f"总纲行列数异常: {line}")
            rows.append({
                "id": cells[0], "num": int(cells[0][2:]), "title": cells[1],
                "hook": cells[2], "latex": cells[3], "visual": cells[4], "qa": cells[5],
            })
    if len(rows) != 100 or [r["num"] for r in rows] != list(range(1, 101)):
        raise ValueError(f"总纲应含 EP001–EP100 共100集,实际 {len(rows)} 集")
    return rows


def chunk_for(num):
    return "abcd"[(num - 1) // 25]


def episode_page(row, css, engine_js, scenes_js):
    num = row["num"]
    scene, opts, (label, pmin, pmax, pdef, pstep), formula, help_text = EP[num]
    decade = DECADES[(num - 1) // 10]
    config = {
        "id": row["id"], "title": row["title"], "scene": scene, "opts": opts,
        "seed": 1000 + num * 37,
        "param": {"label": label, "min": pmin, "max": pmax, "def": pdef, "step": pstep},
        "colors": {"c1": decade[2], "c2": decade[3], "c3": decade[4]},
    }
    prev_link = (f'<a href="EP{num-1:03d}.html{VQ}">← EP{num-1:03d}</a>' if num > 1
                 else f'<a href="index.html{VQ}">← 百集总览</a>')
    next_link = (f'<a href="EP{num+1:03d}.html{VQ}">EP{num+1:03d} →</a>' if num < 100
                 else f'<a href="index.html{VQ}">百集总览 →</a>')
    esc = html.escape
    tex = row['latex'].strip().strip('$').replace(r'\rm', r'\mathrm')
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{row['id']} {esc(row['title'])} · 数学视觉奇观</title>
<link rel="icon" type="image/svg+xml" href="../logo.svg">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<meta name="description" content="{esc(row['hook'])}">
<style>
:root{{--c1:{decade[2]};--c2:{decade[3]};--c3:{decade[4]}}}
{css}
</style>
</head>
<body>
<div class="wrap">
  <div class="topbar">
    <span class="brand"><img src="../logo.svg" alt="" width="28" height="28" style="border-radius:7px;vertical-align:-8px;margin-right:9px">三千弱水杂谈 · 数学视觉奇观</span>
    <nav><a href="index.html{VQ}">百集总览</a>
    <a href="https://github.com/sqrs1221/ruoshui-math-visualization">GitHub 仓库</a></nav>
  </div>
  <header class="hero">
    <div class="bignum">{num:03d}</div>
    <div class="kicker">{row['id']} · {decade[0]}</div>
    <h1>{esc(row['title'])}</h1>
    <div class="hook">{esc(row['hook'])}</div>
    <div class="formula tex" data-display="1" data-tex="{esc(tex, quote=True)}">{esc(formula)}</div>
  </header>
  <div class="stagebox">
    <canvas id="stage"></canvas>
    <div class="stagetitle">{row['id']} · {decade[0]}</div>
    <div class="stagehint">拖动旋转 · 空格暂停</div>
  </div>
  <div class="controls">
    <button id="btnPlay">⏸ 暂停</button>
    <button id="btnRestart">↺ 重播</button>
    <div class="sliderbox">
      <label for="param">{esc(label)}</label>
      <input id="param" type="range" min="{pmin}" max="{pmax}" step="{pstep}" value="{pdef}">
      <output id="paramVal"></output>
    </div>
    <button id="btnSpin">⟳ 自动旋转</button>
    <button id="btnFull">⛶ 全屏</button>
  </div>
  <div class="cards">
    <div class="card"><h2>操作说明</h2><p>{esc(help_text)}</p></div>
    <div class="card"><h2>视觉设计</h2><p>{esc(row['visual'])}</p></div>
    <div class="card"><h2>数学质检</h2><p>{esc(row['qa'])}</p>
      <div class="texrender tex" data-display="1" data-tex="{esc(tex, quote=True)}">{esc(formula)}</div>
      <p class="latex">LaTeX:{esc(row['latex'])}</p></div>
  </div>
  <div class="pager">{prev_link}<a href="index.html{VQ}">百集总览</a>{next_link}</div>
  <footer>本页为真实数学计算的交互可视化(单文件、零外部依赖),内容依据仓库
  docs/master-plan.md 的 {row['id']} 条目;它不代表该集 4K 短片已完成,
  制作状态以仓库 README 为准。品牌:三千弱水杂谈 / MATHEMATICAL WONDERS · 页面版本 {VERSION}</footer>
</div>
<script>
window.EP_CONFIG = {json.dumps(config, ensure_ascii=False)};
</script>
<script>
{scenes_js}
</script>
<script>
{engine_js}
</script>
</body>
</html>
"""


def index_page(rows, css):
    esc = html.escape
    decade_nav = "".join(
        f'<a href="#decade{d+1}">{DECADES[d][0]}</a>' for d in range(10))
    sections = []
    for d in range(10):
        name, sub, c1, c2, c3 = DECADES[d]
        cards = []
        for row in rows[d * 10:(d + 1) * 10]:
            cards.append(
                f'<a class="epcard" href="{row["id"]}.html{VQ}" '
                f'data-search="{esc(row["id"] + " " + row["title"] + " " + row["hook"])}">'
                f'<div class="no">{row["id"]}</div>'
                f'<div class="ti">{esc(row["title"])}</div>'
                f'<div class="hk">{esc(row["hook"])}</div></a>')
        sections.append(
            f'<section class="decade" id="decade{d+1}" style="--c1:{c1};--c3:{c3}">'
            f'<h2>EP{d*10+1:03d}–EP{d*10+10:03d} · {name}</h2>'
            f'<div class="sub">{sub}</div>'
            f'<div class="grid">{"".join(cards)}</div></section>')
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>数学视觉奇观 · 百集交互 HTML 总览</title>
<link rel="icon" type="image/svg+xml" href="../logo.svg">
<meta name="description" content="100 集数学主题交互可视化:高维空间、分形、混沌、拓扑、复变、微积分、曲面、几何、数学物理与无限。">
<style>
{css}
</style>
</head>
<body>
<div class="wrap">
  <div class="topbar">
    <span class="brand"><img src="../logo.svg" alt="" width="28" height="28" style="border-radius:7px;vertical-align:-8px;margin-right:9px">三千弱水杂谈 · 数学视觉奇观</span>
    <nav><a href="https://github.com/sqrs1221/ruoshui-math-visualization">GitHub 仓库</a></nav>
  </div>
  <header class="hero">
    <div class="kicker">MATHEMATICAL WONDERS · 100 EPISODES</div>
    <h1>数学视觉奇观</h1>
    <div class="hook">一百集、一百种数学之美——每一集都是可交互的真实数学计算,拖动旋转、拨动参数,亲手探索。</div>
    <div class="stats">
      <div class="stat"><b>100</b><span>集交互可视化</span></div>
      <div class="stat"><b>10</b><span>大主题</span></div>
      <div class="stat"><b>0</b><span>外部依赖</span></div>
      <div class="stat"><b>∞</b><span>可探索的数学</span></div>
    </div>
    <nav class="decade-nav">{decade_nav}</nav>
  </header>
  <div class="search">
    <input id="q" type="search" placeholder="搜索集号、标题或钩子,如 EP021 / 洛伦兹 / 黑洞">
  </div>
  {''.join(sections)}
  <footer>每集为单文件 HTML、零外部依赖,内容依据仓库 docs/master-plan.md;
  交互可视化不代表对应 4K 短片已完成,制作状态以仓库 README 为准。
  重新生成:python3 engine/generate_html.py</footer>
</div>
<script>
const q = document.getElementById('q');
q.addEventListener('input', () => {{
  const s = q.value.trim().toLowerCase();
  document.querySelectorAll('.epcard').forEach(card => {{
    card.classList.toggle('hidden',
      s !== '' && !card.dataset.search.toLowerCase().includes(s));
  }});
  document.querySelectorAll('.decade').forEach(sec => {{
    const any = [...sec.querySelectorAll('.epcard')]
      .some(c => !c.classList.contains('hidden'));
    sec.classList.toggle('hidden', !any);
  }});
}});
</script>
</body>
</html>
"""


def main():
    rows = parse_master_plan()
    missing = [n for n in range(1, 101) if n not in EP]
    if missing:
        raise ValueError(f"episodes_data.py 缺少配置: {missing}")
    css = (ASSETS / "style.css").read_text(encoding="utf-8")
    engine_js = (ASSETS / "engine.js").read_text(encoding="utf-8")
    scenes = {c: (ASSETS / f"scenes_{c}.js").read_text(encoding="utf-8") for c in "abcd"}
    OUT.mkdir(exist_ok=True)
    total = 0
    for row in rows:
        page = episode_page(row, css, engine_js, scenes[chunk_for(row["num"])])
        path = OUT / f"{row['id']}.html"
        path.write_text(page, encoding="utf-8")
        total += len(page.encode("utf-8"))
    index = index_page(rows, css)
    (OUT / "index.html").write_text(index, encoding="utf-8")
    total += len(index.encode("utf-8"))
    print(f"已生成 {len(rows)} 集 + index.html,共 {total/1024:.0f} KiB -> {OUT}")


if __name__ == "__main__":
    main()
