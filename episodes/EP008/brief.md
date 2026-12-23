# EP008 · 四维空间的隐藏结构
Hopf Fibration / 数学视觉奇观 · 三千弱水杂谈

- 分类：拓扑学、微分几何；受众：普通数学爱好者。
- 核心问题：四维单位球面如何分解为彼此链接的圆？
- 核心结论：Hopf 映射的每个纤维是圆，不同纤维不交且链接数绝对值为1；三维投影中含投影极点的纤维为直线，不伪造闭合。
- 目标45秒、原生2160×3840/60fps，1080×1920发布版。
- 当前已有 45 秒原生 1080p60 兼容版及 45 秒原生 4K60 存档复原工程版。4K 版复用 1740 帧、补渲 960 帧；见 [全片清单](manifest_m259.json) 与 [验收](qa.md)。不代表正式无损母版、实体手机和艺术评审已经签收。
- 实际后端：NumPy / VTK 9.6.2、真实 pdfLaTeX、FFmpeg。Sculta 0.4.7 严格重导出的球体与旧 GLB 逐字节对应，Blender 4.3.2 导入验证；4K 版保留原生档案的静态 TeX，不是全长 Blender、Manim 出图。
- 参考：[百集总纲](../../docs/master-plan.md)、[制作标准](../../docs/production-standard.md)。数学独立推导见 math.md。
- 关联 math.md、formulas.tex、storyboard.md、qa.md、manifest.json、publish.md。

M2.65 新增原生 1080×1920／60 fps 全程 Blender Cycles 工程版：45 秒全片，保持既有 4K 工程版独立。字幕明确 S³ 的内在维数为 3、位于四维空间，并区分九条样本上的数值检验与一般证明。见 [本轮清单](manifest_m265.json)。
