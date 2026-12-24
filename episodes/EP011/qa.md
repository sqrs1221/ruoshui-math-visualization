# M2.67 · EP011 原生 1080p60 Blender 三维工程片

基于 `9e6ac33f1f804eea89cabd890aba6e89dbbe92bb`。本轮实渲 **40.000 秒、原生 1080×1920、60 fps、2400 帧**。三个三维镜头共有 540 帧，由 Blender 4.3.2 Cycles CPU 重新渲染（每帧 8 样本）；其余 1860 帧为原生绘制的参数平面、离散轨道与数值缩放。二维面板不称 Blender 三维渲染；旧 VTK 视频未用作输入。

| 质量门 | 实测结果 |
|---|---|
| 数学 | 15–33 秒共 1080 个数值窗，每帧 672×672 个原生像素中心，共 487,710,720 个参数样本。用严格 `>4` 的模平方判据、C long double 递推及独立有向区间/高精度复核。筛查全片长双精度与 binary64 的步数或着色分歧，独立复核 33,594 个候选点，校正 1,294 处（289 处改判有限步是否已逃逸）。实际 882 处像素颜色变化。对两种精度结果都相同的点不宣称有逐像素证明。 |
| 三维与 Sculta | 独立复算两块 193×193 高度网格；74,498 个网格顶点的首逃步数一致，Blender 存储顶点的高度误差上界为 3.77×10⁻⁶ 世界坐标单位。核对 540 帧相机与剪裁。复用 Sculta 0.4.7 严格导出的球体，Blender 实际导入渲染金色标记；实际几何入片溯源通过。高度和颜色是有限迭代的展示编码，不把未逃逸写成集合归属。 |
| 公式和画幅 | 3 条 LaTeX 实编为 PDF，经矢量字形和 Manim Cairo 合成；修正版本回用相同 PDF、SVG 与稳态公式图层。全 2400 帧按 360×640 解码检查，零高亮越界；Chromium 触屏视口回读 9 个分镜。此项非实体手机验收。 |
| 音画 | 仅复用原始 144 BPM 项目 PCM。第 33 秒（第 1980 帧）揭晓对应 48 kHz 原 PCM 第 1584000 个采样；六处波形对齐零采样偏移。成片 -15.02 LUFS-I、-3.05 dBTP。 |
| 测试、归档 | 208 项 Python 单元测试通过；真实 PTS 逐帧核对。无损三维分卷、基础数值窗和精度校正材料独立于普通 Git 保存。 |
| 未签收 | 未做实体手机、正式艺术终审、原生 4K 全 Blender 正式母版；未发抖音。工程片不计正式标杆。 |

MP4 SHA-256：`7c53942ab29e79dde5f3b08608f3f3914eba812d7a33a348a501af92bf36ff6c`。详见 [M2.67 实测清单](manifest_m267.json)。从仓库根目录运行：准备 Sculta 严格导出球体及 Blender 探针，解压基础数值窗和验收包。校正清单哈希来自提交的实测清单，48 kHz PCM 使用本集原声。

```sh
blender -b -t 5 --python-exit-code 1 -P engine/blender_fractal_relief.py -- --glb assets/sphere.glb --probe assets/probe.png --out relief
python -m engine.fractal_certified_cache base-panels precision/manifest.json --mode replay --manifest-sha256 b67d731f20f6611799fb862aa0be14c4099ed4a70ec9aea665d8e30e246e1806 --repaired repaired
python -m engine.compose_fractal_blender relief out --glb assets/sphere.glb --probe assets/probe.png --audio score.wav --zoom-cache repaired --precision-manifest precision/manifest.json
python -m engine.qa_fractal_blender --film out/preview.mp4 --geom relief --cache repaired/672-extended --probe assets/probe.png --glb assets/sphere.glb --score score.wav --out qa --intervals intervals672.json --chromium /path/to/chromium-headless-shell --base-cache base-panels/672-extended --manifest precision/manifest.json
```

---

# M2.61 40 秒原生 4K60 工程全片

基线 efa50347b1a76e16d6cd7c570e28e87e98c15f5d。实际渲染 **2160×3840、60 fps、40.000 秒、2400 帧**，无放大和插帧，既有 1080p60 兼容版不覆盖。见[本轮实测清单](manifest_m261.json)。

| 门禁 | 结果与证据 |
|---|---|
| 数学 | 15–33 秒的 1080 帧逐帧按 1344×1344 个实像素中心算出，共 1,950,842,880 个数值样本；坐标保留 binary64，整个缩放面板的递推和严格逃逸比较改为 C long double，有效位不少于 64。7,560 个固定点通过 80 位十进制及独立向外舍入区间复算；与普通双精度不同的三点改成 378, 438, 504，并核对实际着色。未宣称逐个像素都有区间证明。 |
| 三维与公式 | Sculta 0.4.7 实际导出，Blender 4.3.2 Cycles 实渲金珠图层，浮雕用 VTK 9.6.2，不称全片 Blender。三式经 pdfLaTeX 与 Manim 0.19.0 实际合成；四段稳定字形通过成片实解，最短 2.00 秒。 |
| 画面 | 全 2400 帧检查精确 PTS 和 360×640 解码安全区，高亮越界 0。移动尺寸复核不是实体手机试播；轨道内的小字和轴标签仍需在实体屏幕复看。另外通过桌面 Chromium 的 360×640 触屏视口播放和六个分镜定位复检，非实体手机、音频或实时满帧验收。 |
| 音画 | 沿用原创 144 BPM 母轨，PCM 散列与 M2.56 一致；第 1980 帧（33.000 秒）对应原 PCM 样本 1,584,000。实际 AAC 实测 -15.02 LUFS-I、-3.05 dBTP；实解同步见清单。 |
| 回归、归档和发布 | 本地单元测试 138 项通过。MP4 与证据独立保存，不提交普通 Git。正式母版归档验收、实体手机、艺术终审均未完成，未公开发布。 |

视频 SHA-256：34686b2ece97c24c5a2302de6296e6bfd0386fe9ce6f7c8cc20d0268211e43e9。

## 复现

需要 GCC/OpenMP 与至少 64 位有效位的 C long double（若不满足则失败，不降级）。由仓库根目录运行：

    python -m engine.sculta_smoke --out renders/EP011_4k_assets
    blender -b -t 5 --python-exit-code 1 -P engine/blender_probe.py -- renders/EP011_4k_assets/sphere.glb renders/EP011_4k_assets/probe.png
    python -m engine.fractal_native --width 2160 --out renders/EP011_4k --zoom-cache renders/EP011_4k_wide_panels --glb renders/EP011_4k_assets/sphere.glb --probe renders/EP011_4k_assets/probe.png
    python -m engine.qa_fractal_episode --prepare-intervals renders/EP011_4k/enclosures.json
    python -m engine.qa_fractal_episode --video renders/EP011_4k/preview.mp4 --receipt renders/EP011_4k/report.json --score renders/EP011_4k/score.wav --out renders/EP011_4k/decoded

如有 Chromium 与 Playwright，可另行复测 360×640 触屏视口：

    python -m engine.qa_mobile_playback renders/EP011_4k/preview.mp4 renders/EP011_4k/browser --chromium "$CHROMIUM_BINARY" --native-width 2160 --fps 60 --frames 2400 --markers 0 240 690 1500 2060 2310

---

# EP011 · M2.56 原生 1080p60 全片验收

基于 `main 97c4e48ab932ebde8e7ede1213c66ba123d2830a`。在云端 Linux 无显示环境实际渲染 40 秒 2400 帧；未读取历史媒体输入，不放大或插帧。按总纲走完边界浮雕、参数平面、三条轨道、连续深潜和逃逸判据。

| 门禁 | 实测结果 |
|---|---|
| 数学 | 15–33 秒 1080 个缩放帧逐帧计算，每帧原生 672×672 个像素中心，合计 487,710,720 个参数样本，全部 binary64；窗口由 3.25 缩至 0.008（406.25 倍），上限由 256 至 512。每帧 7 个哨点用 80 位十进制独立复算共 7560 个，差异 0；另对跨 10 帧的 420 个抽样像素做 200 位定向舍入区间核验。5 张编码前参考图的非说明区域中，2,042,880 个像素与数值重算逐像素一致；不是全网格区间证明或无损 H.264 声明。 |
| 范围与边界 | 渲染前的 float32 试验已弃用；画面使用 64 位。严格 `|z_n|>2`，不能写作大于等于。c=−2 有界，c=0.2501 到第 312 步才越界；有限步未逃逸不能证明归属。高度是逃逸时间的艺术编码，不是集合第三维。 |
| 三维生产 | 项目 Sculta 0.4.7 原件严格导出；Blender 4.3.2 Cycles 实际渲染带透明通道的探针，最终合成用于参数标点和轨道的点。两块开曲面浮雕通过 VTK 9.6.2 布光及运动相机；不称全片 Blender 渲染。 |
| 公式 | F01–F03 实际 pdfLaTeX 编译，无缺字或致命错误；字形经 Poppler/Inkscape 与 Manim 0.19.0 Cairo 进入全片。四段稳定公式在实际解码的移动尺寸上复核，最短 2.00 秒。 |
| 移动尺寸与成片 | 1080×1920、H.264/yuv420p BT.709、60fps 精确 PTS、AAC 48kHz 双声道，40.000 秒。最终文件所有 2400 帧以 360×640 解码检查，高亮越界 0 帧；另检查首帧、三组轨道、镜头切换及数学字形。渲染报告耗时 261.69 秒。 |
| 原创配乐 | 144 BPM、无外部采样；实际第 1980 帧切换对应原 PCM 第 1584000 样本，AAC 相关系数 0.9994，检测偏移 0 样本。单声道限带重击短窗 RMS 提升 18.40 dB；最终 -15.02 LUFS-I、-3.05 dBTP。 |
| 回归与归档 | 99 项单元测试通过。保留全片、真实公式输出、独立数值复算、缩放逐帧轨迹、原始 PCM 和 Sculta/Blender 证据，不将抽样帧说成完整无损母版。 |
| 正式母版、真机及平台 | 4K60 完整母版、实体手机、90 分艺术终评未验，未公开发布，不能计入正式标杆。 |

## 复现

```sh
python -m engine.sculta_smoke --out renders/sculta_smoke
blender -b -t 5 --python-exit-code 1 -P engine/blender_probe.py -- \
  renders/sculta_smoke/sphere.glb renders/sculta_smoke/probe.png
NUMBA_NUM_THREADS=5 LP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 \
  python -m engine.fractal_native --out renders/EP011_native \
  --glb renders/sculta_smoke/sphere.glb --probe renders/sculta_smoke/probe.png
python -m engine.qa_fractal_episode --video renders/EP011_native/preview.mp4 \
  --receipt renders/EP011_native/report.json --score renders/EP011_native/score.wav \
  --out renders/EP011_native/decoded
```

最终 MP4 SHA-256：`95d33fe20580353bfc8ef5052249882b9ffe269075a821cec3c166a142223714`。完整视频另存，普通 Git 仅保存源和记录。

---

# EP011 本地首轮三维预览质检 · 2026-12-15

基线 main 6992bcdfff0710764538e73fcac27c6d0f9a51fb。实测在本会话 Linux 容器，非用户电脑。VTK 9.6.2 / NumPy 2.3.5 / OpenCV 4.13.0 / Pillow 12.3.0，实际 pdfLaTeX 和 FFmpeg。无 Blender、Sculta、Manim 本地运行。

| 检查 | 结果 | 证据 |
|---|---|---|
| 数学定义、逃逸判据 | PASS（本轮审阅） | math.md 独立证明，严格>2 |
| 数值回归 | PASS | 9已知轨道，500标量对照，共轭、上限一致性、有限网格 |
| 三维网格 | PASS（有限采样） | 3组193×193顶点，分别73,728三角面，全部坐标有限 |
| Sculta | N/A（本次预览） | 开放数值高度场用VTK；不是Sculta建模；正式适用资产仍待评估 |
| LaTeX | PASS | 3条 pdfLaTeX 真实编译，无 Missing character；高分辨率透明图层 |
| 画幅 | PASS（渲染期几何及文字图层） | 360帧非零Alpha几何轮廓 x=43–432、y=278–655 内；三组文字/公式图层bbox通过 |
| 媒体 | PASS | ffprobe: 540×960, 30fps, 360帧, 12.000秒, H264/yuv420p, AAC 48kHz 双声道；ffmpeg -xerror 全片解码成功 |
| 声音 | PASS（工程指标） | -14.89 LUFS-I，-3.70 dBTP |
| 画面抽检 | PASS（可辨识、非艺术终审） | 9张真实首/中/末帧检查；方形地形框明显，镜头硬切，局部高亮偏强，需精修 |
| 正式40秒/4K60/Manim同步/Blender | NOT_RUN | 当前12秒VTK预览，非正式母版 |
| 真机与发布 | NOT_RUN | 尚未物理手机实测，也未发布 |

实际网格：各37249顶点、73728三角面，三个窗口已逃逸样本31894/20559/31140，有限未逃逸5355/16690/6109。合计111747样本、221184三角面（不同窗口各自独立）。渲染期完整Alpha包围盒跨帧最小[59,402,326,610]、最大[72,415,368,652]，不是对压缩后每像素或真实平台的保证。渲染耗时19.82秒（实际程序报告，含编译/编码）。原始视频2,692,949字节，SHA256 5b3eb3cf49856dcc85489587c4567fdb5a0dacc0abc0ed22ba835ba0667d902e。
源码blob与本地实测一致：engine/fractal.py 1f1a8d9bde66893386c4b13de2f54a3ba78f3d9d；engine/fractal_preview.py b3829c203792cc73ec9e349919bb9a660d4b6e2c；formulas.tex ca217c9342188ca9a696cf854d5dbc38f5f7a115。
复现：python -m engine.fractal；OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 python -m engine.fractal_preview；ffmpeg -v error -xerror -i renders/EP011_relief/preview.mp4 -f null -。运行产物report.json、TeX/PDF/PNG/log、视频及关键帧均本地生成；视频不提交普通Git。
下一步：40秒连续缩放、复平面与3条轨迹、迭代精度收敛、正式渲染工具链和真机；不计入正式验收集数。


## M2.2 完整40秒分镜与数值缩放复验（2026-12-15）

基线 main 8e58f4c0cad27459319e393ca3fe57b0a035aa19。上一轮12秒素材及源码已经完整入库，本轮复用而不重复开发。实际执行于会话 Linux 容器，非用户电脑。NumPy/VTK既有环境，新增 Numba 0.65.1、mpmath 1.3.0。

- 数学：既有9组已知轨道、500组标量对照、共轭及迭代上限一致性通过；三组41×41网格合计5,043个计数与既有向量内核完全一致。每个窗口64个随机样本，共192点，用70位十进制精度重新计算已存储的binary64参数，逃逸计数全部一致。抽样不代表任意深缩放误差界。256→512步三个窗口新增逃逸点分别0、42、181，明确有限未逃逸不等于属于集合。
- 三组复轨道逐项断言通过：c=-1 为0,-1,0循环；c=i 为0,i,-1+i,-i,-1+i...；c=1+i 为0,1+i,1+3i，第二步检测到逃逸。轨迹仅连结离散迭代点，不表示连续时间运动。
- 初版40秒媒体解码成功但视觉失败：缩放中心随尺度同步插值，中段进入大块有限未逃逸区域，关键帧几乎全黑；该版本不作为交付。修复为前22%时间平滑迁移中心，随后固定在(-0.743643887,0.131825904)，指数缩小窗口宽度3.25→0.008（406.25倍）。每帧重新计算368×368个像素样本、256步上限，540帧合计73,128,960个参数采样；每帧同时包含5%–95%的已检测逃逸样本，实际范围22.349%–85.607%。逐帧参数保存在 zoom/report.json；修复版18秒片实际渲染耗时48.13秒，SHA256 caa4bfbc91766392107bb69873d0a1276abd8cb30977027c394be2eff179f41e，8,363,702字节。
- 完整40秒工程预览：复用真实三维浮雕片的8–10秒和5–12秒（合计270帧，其中有意复用相同局部作为首尾呼应），新生成参数与轨迹390帧、新计算缩放540帧，合计1200帧。使用既有原创合成音轨重新编码并淡出；F01两次真实重新编译，F02/F03复用上一轮已真实编译的三维素材图层。没有重新渲染270帧三维素材；不是40秒全三维Blender成片。
- 新增面板全范围 x54–421、y282–649，文字公式非透明图层边界断言通过；旧浮雕原始渲染Alpha审计见上。最终MP4 ffprobe 540×960/30fps/1200帧/40.000秒、H264/yuv420p、AAC 48kHz双声道；ffmpeg -xerror完整解码成功。响度 -15.13 LUFS-I、真峰值 -2.66 dBTP。14张关键帧实际复核，黑场问题修复；仍存在方形面板、硬切、轨迹画面偏小、长公式及视觉层次不足，物理手机及电影级艺术质量门未通过/未执行。未对最终压缩画面做逐像素图层分离审计。
- 输出 renders/EP011_story/preview.mp4：11,476,219字节，SHA256 aadd6d151c35261f28836a2fb3ffe2e0e87d2d3b222a4c314a6deeaa4b3f8b23。两份新增源码回读与实际测试blob一致：engine/fractal_zoom.py a282df9b7578476fa6d7750574be62f283d85091；engine/fractal_story.py 204d6eeceb605c8b94089897f9fce5454e08fa86。
- 复现：安装 requirements/fractal.txt（本地已具备对应版本，未验证全新安装），先按首轮命令生成12秒浮雕，再运行 `python -m engine.fractal_zoom` 和 `python -m engine.fractal_story`，最终执行 `ffmpeg -v error -xerror -i renders/EP011_story/preview.mp4 -f null -`。输入哈希检查及输出清单实测。普通Git保存源码及记录，不保存视频。
- 正式4K60、EP011本集Blender/Manim正式合成、真机、正式90分及发布均NOT_RUN。保持 PREVIEW_RENDERED。
