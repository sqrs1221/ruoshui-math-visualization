# EP050 · M2.66 原生 1080p60 全程 Blender 工程片

基于 `28c81320ccd419effa33af81a3e911c8e1090e9d`。渲染 0–45 秒共 2700 帧，1080×1920、60 fps，无旧视频几何、无放大和插帧。使用 Blender 4.3.2 Cycles CPU，每帧 8 样本；开放圆线和折线从数学坐标直接建模，笔尖为 Sculta 0.4.7 严格导出的 GLB。公式、文字和背景是独立合成层。

| 质量门 | 实测结果 |
|---|---|
| 数学 | 独立重建样条和近似等弧长采样，1024 个频率都以直接求和核对，验过各项数的 RMS、逐点非单调反例、圆链末端、描线闭合及 64 根残差线。修正“每个频率都转一圈”的说明。 |
| 渲染与媒体 | 2700 张原生 RGBA8 几何帧逐帧解码、验散列、验版心；最终实测 H.264/yuv420p、BT.709、45.000 秒，2700 帧 PTS 精确为 1/60 秒网格。 |
| 排版 | 4 条 LaTeX 均实际编译为 PDF，经 SVG 转换及 Manim Cairo 输出透明图层。核对解码后的公式、题名、说明、品牌及金色笔尖。 |
| 移动画幅 | 本轮验证 360×640 解码画幅和本地 Chromium 触屏视口，非实体手机。结果及关键帧见证据包。 |
| 声音 | 复用本集 144 BPM 原声 PCM，不重新作曲；第 37 秒画面第 2220 帧对应 48 kHz 原音第 1776000 采样。成片测得 -15.03 LUFS-I、-2.96 dBTP；音轨与亮点核验详见清单。 |
| 测试与归档 | Python 回归 187 项通过。6 份无损原生几何分卷独立归档，不混入 Git。视频 SHA-256 `b99f20d1e5d831764dae74acbe9cdac06ec4607b8598ec2729e7670cf6487bbd`。 |
| 未签收 | 本轮未做全 Blender 原生 4K 正式母版、实体手机和 90 分艺术终审，也未发布抖音。仍不计正式标杆。 |

首轮终检在 F04 把透明度掩膜与解码亮度直接相比，误拒了细笔画。以同一背景、颜色传递和亮度判据修正比较基准后，用同一 MP4 从头复验，不修改成片或降低门槛；另核验长根号的横线。测量数据及复现所需的波形、几何和成片身份见 [M2.66 清单](manifest_m266.json)。在仓库根目录，用现有渲染工具链与已验 SHA-256 的本集 PCM 复现（不要合成替代曲）：

```sh
blender -b -t 6 --python-exit-code 1 -P engine/blender_fourier.py -- \
  --glb renders/sculta_smoke/sphere.glb --out renders/EP050_blender_geometry
python -m engine.compose_fourier_blender renders/EP050_blender_geometry renders/EP050_blender \
  --audio /path/to/EP050-original-score.wav
python -m engine.qa_fourier_blender renders/EP050_blender renders/EP050_blender_geometry \
  renders/sculta_smoke/sphere.glb renders/EP050_blender_QA \
  --score /path/to/EP050-original-score.wav --chromium /path/to/chromium-headless-shell
```

---

## M2.58 45 秒原生 4K60 工程版

基于 `b38b09efe5afc67eff8d98b87a277472a52168cb`。原生 2160×3840、60 fps，45.000 秒、2700 帧完整渲染，用时 474.35 秒。复用已核实的数学轨迹、四条公式及原创母轨，不读取旧 1080p 视频作为图像输入。沿用原有 1080p 兼容版本，不覆盖。首轮终检在读取残差点时因系数路径与 PCM 局部变量重名中止；修正检查脚本后，从第一帧重验同一 SHA-256 的视频，未重渲或调低门槛。

| 门禁 | 此轮实测 |
|---|---|
| 数学 | 独立将 1024 个采样点逐频直接求和，全部系数最大差约 $1.61×10^{-16}$，重算 2700 个画面笔尖；1/5/20/64 项的采样 RMS 递减，但不是逐点单调，也不是对连续轮廓的误差界。37 秒仅在抽取的采样点将残差矢量放大 32 倍。 |
| 几何与合成 | VTK 原生像素节距子视口渲染，合成未缩放三维几何。共用相机算法另用真实全幅/子视口渲染比较 2231840 像素，透明度零差异。Sculta 球形网格运行于轨迹，Blender Cycles 实渲资产用于运动笔尖，不宣称全长画面由 Blender 渲染。 |
| 公式和移动尺寸 | 4 条源公式实际 pdfLaTeX 编译，Manim 0.19.0 负责透明合成层；5 段稳定显示 3、4.6、5.6、22.6、7.6 秒。实际解码 2700 张 360×640 图，亮像素安全区越界 0 帧。不是实体手机试听观看。 |
| 媒体与颜色 | H.264/yuv420p、BT.709、AAC-LC 48 kHz 双声道；2700 帧 PTS 在精确 1/60 秒网格上。11 张 BT.709 原生参考帧抽测，相对源图最大分量 MAE 0.035 码值。 |
| 原创配乐 | 保留 144 BPM 项目原创音轨，无外采；对照画面第 2220 帧对应 PCM 第 1776000 样本，解码波形估计零采样偏移，小扬声器频带代理约 +22.39 dB。AAC 整片 -15.03 LUFS-I、-2.96 dBTP。 |
| 回归、归档 | 106 项 Python 回归通过。MP4 为 60649489 字节，SHA-256 `f3aee8ee4969a81c7c13bfb58bbe6de4fc93ebaac5fba922ff6cba10c168d1be`，源及验证记录见 [M2.58 清单](manifest_m258.json)。 |
| 未签收 | 该工程版达到原生全长 4K60 画幅，但无全长 Blender 接管、无损正式母版未归档，实体手机与正式 90 分艺术评审未执行，未发布抖音。 |

复现（同一工具链及仓库根目录）：

```sh
python -m engine.sculta_smoke --out renders/sculta_smoke
blender -b -t 5 --python-exit-code 1 -P engine/blender_probe.py -- renders/sculta_smoke/sphere.glb renders/sculta_smoke/probe.png
python -m engine.fourier_preview --width 2160 --fps 60 --out renders/EP050_4k --glb renders/sculta_smoke/sphere.glb --probe renders/sculta_smoke/probe.png --formula-backend manim --score-preset kinetic
python -m engine.qa_fourier_episode --video renders/EP050_4k/preview.mp4 --receipt renders/EP050_4k/report.json --score renders/EP050_4k/score.wav --out renders/EP050_4k/decoded
```

---

# EP050 · M2.55 原生 1080p60 全片验收

基于 `main 1915ad91cf1356d26a07037faef4334ddab2cbfe`。在本地可复现实验环境连续合成 0–45 秒新渲染，不从历史 540p 视频放大、插帧或剪接。几何是平面复向量链，由三维相机观看；Sculta 仅建模金色笔尖。没有把开放曲线当作封闭实体或把 VTK 全片称为 Blender 渲染。

| 门禁 | 实测结果 |
|---|---|
| 数学 | 1024 个离散系数的独立直接求和最大差 `1.61e-16`；全频逆和还原最大差 `1.62e-14`。1/5/20/64 项采样 RMS 分别为 0.328945923、0.169453660、0.028600730、0.002109279；全体笔尖对照最大偏差 `1.83e-15`，不是连续轮廓误差界。 |
| Sculta、Blender | Sculta 0.4.7 严格导出项目球体 GLB，Blender 4.3.2 实际导入并检查；该资产用作本集笔尖。镜头与数学曲线由 VTK 9.6.2 绘制，不是 Blender 全片。 |
| 公式 | F01–F04 四条实际 pdfLaTeX 编译，无缺字、溢出或 TeX 致命错误。Poppler／Inkscape 矢量字形进入 Manim 0.19.0 Cairo，再合成原生画面；实际解码核对五个显示区间，最短稳定停留 3.00 秒。 |
| 画面与移动尺寸 | VTK 原生 2700 帧均通过几何 alpha 包围盒；最终视频缩至 360×640 校验全部 2700 帧，高亮像素代理越界 0 帧。另查首、中、末和切换前后帧、分式及根号。此项是移动尺寸代理而非真机播放。 |
| 完整媒体 | 1080×1920、60 fps，0 基 PTS 逐帧核对，H.264/yuv420p、BT.709、AAC 48 kHz 双声道，45.000 秒。程序实测 215.66 秒（含计算、编译及编码）。 |
| 原创配乐 | 项目合成器 144 BPM，无外部采样。第 2220 帧（37 秒）对照与原 PCM 第 1776000 样本对齐；实际 AAC 相关系数 0.9985，估计偏移 0 样本；单声道 180Hz–8kHz 代理在该次重击前后短窗 RMS 增加 22.39 dB；整片 -15.03 LUFS-I、-2.96 dBTP。首轮 192 kb/s AAC 真峰值 −0.26 dBTP 不合格；从同一原 PCM 以 320 kb/s 编码后复验通过，H.264 码流哈希不变。 |
| 回归和留档 | 94 项单元测试通过。视频及证据另外归档；SHA-256 见清单，实际播放文件不放进普通 Git。 |
| 正式母版及发布 | 原生 4K60 完整母版、实体手机、正式 90 分艺术复核未运行；未发布抖音，不计正式 4K 标杆通过。 |

## 复现

```sh
python -m engine.sculta_smoke --out renders/sculta_smoke
LP_NUM_THREADS=2 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 \
  python -m engine.fourier_preview --width 1080 --fps 60 --out renders/EP050_native \
  --glb renders/sculta_smoke/sphere.glb --formula-backend manim --score-preset kinetic
python -m engine.qa_fourier_episode --video renders/EP050_native/preview.mp4 \
  --receipt renders/EP050_native/report.json --score renders/EP050_native/score.wav \
  --out renders/EP050_native/decoded
```

最终 MP4 `05b314c12ad12da013b7704b7a48716b19ced2d4ac7c59e7db3ad18edead0d11`。验收证据包含逐帧检查统计、21 个移动尺寸解码抽样帧、4 份编译日志及矢量输出、原始 PCM 与 Sculta 导出凭据；不含全帧无损母带。

---

# EP050 首轮全长工程预览及构图复验 · 2026-12-15

基线 main 82b823e14300cdf5e7f083de0a16561b2d6084ff。实际运行于会话Linux容器，不是用户电脑。使用既有 NumPy/SciPy/VTK 9.6.2/EGL、pdfLaTeX、FFmpeg；X显示警告后离屏渲染成功。没有本集Sculta、Blender或Manim运行。

| 检查 | 结果 | 证据 |
|---|---|---|
| 数学推导与离散频率 | PASS（本轮审阅） | math.md |
| DFT直接求和、逆FFT、Parseval | PASS | 32系数对照9.04e-16；逆变换1.20e-15；能量差4.44e-16 |
| 1/5/20/64项误差、遗漏能量及闭合 | PASS | RMS 0.328945923/0.169453660/0.028600730/0.002109279 |
| 已知纯频率测试 | PASS | k=3系数为1，常数为0，容差1e-12 |
| LaTeX | PASS | 四条真实pdfLaTeX编译，无Missing character |
| 构图修复 | PASS（工程范围） | 首版主体偏小，开场轮廓不完整；相机放大比例.67→.90并在开场显示完整轮廓，重新渲染 |
| 渲染期几何Alpha范围 | PASS | 全1350帧零越界；包围盒跨帧最小[71,357,341,597]、最大[117,385,362,618] |
| 视频解码及限定亮像素带 | PASS | qa_story实际全1350帧，横向0越界；限定区域含RMS标签，不等于全部图层审计 |
| 音频 | PASS | -15.05 LUFS-I、-2.66 dBTP |
| 关键帧 | PASS（可辨识，非艺术终审） | 13张修正版截图，开场轮廓完整；主体仍偏平面、细小频率圆难辨、对照线几乎重合、固定镜头硬切 |
| 正式工具链、4K60、真机、90分评分及发布 | NOT_RUN | 540p工程预览，不计正式完成 |

实际修正版540×960/30fps、1350帧/45.000秒，H264/yuv420p、AAC 48kHz双声道。程序报告20.90秒（含计算、编译、编码）。视频2,689,468字节，SHA256 88b809548ae981bb9c152ecfc7ebe82532e6a8f7527fc5d847f30e1a2a5318db。原始系数NPZ 33,683字节，SHA256 41f2a4c5b9c0867d16cfd2642c4ff77110cb2f0df6aab912e000638c00736a24。首版视频已被修正版替换，首版SHA256 e09ebb844741b8bfc03306d47dd7172b0cd01d0b7575499ee60f16285d1e9dbe（历史运行记录，不作为当前产物）。
源码回读与本地blob一致：engine/fourier.py 6d109a86e3a0533dbda52615149d64ffc7aaec55；engine/fourier_preview.py 48afdb8faf7b002e9bf1e07aedba9616606c8afe；formulas.tex 489d25c62c28450840fc818a3c9ad83d6346cf4e。
复现：已有 requirements/lorenz.txt 环境（含SciPy，未验证从零安装）；python -m engine.fourier；OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 LP_NUM_THREADS=2 python -m engine.fourier_preview；python -m engine.qa_story --path renders/EP050_fourier/preview.mp4 --width 540。生成原始系数、TeX/PDF/PNG/log、report.json、预览与关键帧，本地交付；不提交普通Git媒体大文件。
