# 数学视觉奇观 · Mathematical Wonders

三千弱水杂谈原创百集数学三维短片工程。以真实数学计算、Sculta 适用几何建模、Blender/Manim 动画与出版级 LaTeX 公式为核心。

## 项目入口

- [百集交互 HTML 在线播放（GitHub Pages）](https://sqrs1221.github.io/ruoshui-math-visualization/)
- [百集交互 HTML（EP001–EP100 单文件可交互可视化，总览入口）](html/index.html)
- [百集详细总纲（100期选题、核心公式、分镜及数学专项质检）](docs/master-plan.md)
- [制作与验收标准（LaTeX、3D、音视频、质量门）](docs/production-standard.md)
- [单集执行模板](docs/episode-template.md)

## 当前状态

| 标杆 | 当前入口 |
|---|---|
| EP001 | [45 秒原生 4K60 全程 Blender 版与 1080p60 兼容版](episodes/EP001/qa.md) |
| EP008 | [45 秒原生 4K60 工程版与 1080p60 全程 Blender 版](episodes/EP008/qa.md) |
| EP011 | [40 秒原生 4K60 工程版与 1080p60 Blender 三维版](episodes/EP011/qa.md) |
| EP021 | [45 秒原生 4K60 工程版与 1080p60 全程 Blender 版](episodes/EP021/qa.md) |
| EP050 | [45 秒原生 4K60 工程版与全程 Blender 1080p60 版](episodes/EP050/qa.md) |

原生 4K60 全长工程版 **5/5**。表内为各集最新实测入口；历史分段和恢复记录见[研发与渲染历史](docs/production-history.md)。

正式标杆 **0/5**，正式百集 **0/100**。工程片不等于正式母版；真机播放、艺术终审与正式存档尚未验收。当前仍处于 M2，五部正式标杆验收后再进入 M3。各集实用后端与工具版本见[工具链](docs/toolchain.md)及对应质检记录。

## 开发原则

主分支为真源，复用现有代码与成熟工具，不重复建立分支。每次提交报告真实测试、渲染、状态及阻塞项。成片大文件单独归档；不可把规划当成成片或保证流量。

上游 Sculta：https://github.com/wrong-nebula/sculta 。使用及分发前核对版本和许可。

## 目录导航

| 目录 | 职责 |
|---|---|
| [html/](html/) | 百集交互 HTML：`index.html` 总览 + `EP001.html`—`EP100.html` 单文件零依赖可视化，由 `engine/generate_html.py` 从总纲与场景源码生成；交互页不代表对应短片已完成 |
| [episodes/](episodes/) | 固定 `EP001`—`EP100` 编号；每集按单集模板维护策划、公式、分镜、清单与质检，只按实际制作建立目录 |
| [engine/](engine/) | 唯一公共生产引擎；Python 模块使用 `snake_case`，单集复用公共计算、渲染、合成和质检代码，不复制引擎 |
| [episodes/EP001/vertex.sculta](episodes/EP001/vertex.sculta) | EP001 专用原始几何；单集资产随集维护，共享资产有实际需求时再建根 `assets/` |
| [requirements/](requirements/) | 按工具用途维护依赖清单，不按单集复制 |
| [docs/](docs/) | 制作规范、工具链与历史记录 |
| [.github/workflows/](.github/workflows/) | 云端验证 |

## 快速复现

[Linux 预览复现及各阶段命令](docs/production-history.md)。生成的视频和临时文件保留在 `renders/`，不进入普通 Git。
