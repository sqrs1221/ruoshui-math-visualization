# EP011 · 一条公式，藏着无限宇宙
Mandelbrot Set / 数学视觉奇观 · 三千弱水杂谈

主题：分形与复动力系统。观众：普通数学爱好者。核心问题：为何同一条二次迭代能产生复杂边界？
核心结论：从零开始迭代，参数决定轨道是否有界；有限迭代只能证实已检测到的逃逸，不能以未逃逸证明集合成员资格。
正式目标40秒，原生2160×3840/60fps；兼容发布1080×1920。上一版为 540×960/30fps 工程预览。当前原生兼容版按总纲 40 秒设计，用逐帧数值深潜、三个真实复轨道、原生三维浮雕及标注过的反例构成一集；本轮实际交付参数和验收结论见 manifest.json 及 qa.md，兼容版不作为 4K60 正式标杆。
后端分工：NumPy/Numba 进行有限逃逸迭代；VTK 渲染三维浮雕的光照与运动；Sculta 建模位置标记，Blender Cycles 渲染其透明图层；pdfLaTeX 真实编译，Manim Cairo 合成矢量公式；原创 144 BPM 合成音轨绑定 33 秒揭晓，39 秒收尾。深蓝区域不是已经证明的集合内部。
设计依据：[总纲](../../docs/master-plan.md)、[制作标准](../../docs/production-standard.md)。数学证明为本集独立推导，见 math.md。
关联：math.md、formulas.tex、storyboard.md、qa.md、manifest.json、publish.md。
