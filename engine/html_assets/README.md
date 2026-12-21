# 百集交互 HTML 源码

`html/EP001.html`–`html/EP100.html` 与 `html/index.html` 由生成器产出,
不要直接编辑生成文件;改源码后重新生成。

## 真源与结构

| 文件 | 职责 |
|---|---|
| `docs/master-plan.md` | 百集标题、钩子、核心公式、视觉设计、专项质检(真源) |
| `episodes_data.py` | 每集场景名、参数滑杆、公式文本、操作说明 |
| `engine.js` | 共享引擎:Canvas、3D 投影、参数曲面、像素渲染、UI |
| `scenes_a.js` | EP001–EP025 场景(高维/分形/混沌入门) |
| `scenes_b.js` | EP026–EP050 场景(混沌/拓扑/复变数论) |
| `scenes_c.js` | EP051–EP075 场景(微积分/曲面/几何) |
| `scenes_d.js` | EP076–EP100 场景(几何/数学物理/奇观) |
| `style.css` | 全站样式(每集按主题分区换色) |
| `../generate_html.py` | 生成器:解析总纲 + 配置,拼装单文件 HTML |

每集 HTML 只内嵌所属分区的场景代码,单文件、零外部依赖,
双击即可在浏览器打开。画面为真实数学计算的实时渲染
(数值积分、分形逃逸、隐式曲面步进、分步傅里叶等),
不代表对应集的 4K 短片已完成。

## 生成与质检

```bash
python3 engine/generate_html.py                 # 重新生成 101 个文件
python3 -m unittest tests.test_html_pages       # 静态质检
node tests/qa_html_runtime.js html              # 逐集运行时模拟(默认/最小/最大参数)
node tests/qa_html_runtime.js html 13,65,66    # 只测指定集
```

运行时模拟用 Node 桩环境执行每页的全部脚本并推进 16 帧,
用于发现场景函数的运行时错误;像素级场景(分形、隐式曲面)
首次计算可能耗时数百毫秒,结果会缓存,拖动或改参数时重算。
