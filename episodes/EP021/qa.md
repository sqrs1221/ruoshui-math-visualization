# EP021 首轮实际全长工程预览 · 2026-12-15

基线 main 46bdcc41bb66bd83e39fd66d71b8b90da59871a7。会话 Linux 容器本地执行，非用户电脑。NumPy 2.3.5、SciPy 1.17.0、VTK 9.6.2、pdfLaTeX、FFmpeg；X显示警告后实际离屏渲染成功。

| 项目 | 结果 | 证据 |
|---|---|---|
| 数学定义、平衡点、对称性 | PASS（本轮审阅/数值断言） | math.md、engine/lorenz.py |
| RK4短程收敛 | PASS | 四步长与DOP853独立对照，8个模型时间单位，h=.005误差4.9488039223e-5 |
| 有限状态及距离 | PASS | 7001时刻×2轨迹，首距1e-5，首次距离>1在21.56 |
| LaTeX | PASS | 三条公式真实pdfLaTeX编译，无Missing character |
| 几何与图层 | PASS（渲染期范围） | 1350帧实际非零Alpha几何轮廓边界检查；6组文字公式图层bbox断言 |
| 完整媒体 | PASS | 45.000秒、540×960/30fps、1350帧，H264/yuv420p，AAC 48kHz双声道；ffmpeg -xerror完整解码 |
| 音频 | PASS（工程目标） | -15.05 LUFS-I，-2.66 dBTP |
| 画面抽检 | PASS（可辨识，非艺术终审） | 7张关键帧；双翼可见，留白较多，图表无数值刻度、标注偏小、色彩区分需增加形状标记 |
| Sculta管材/Blender/Manim同轴 | NOT_RUN | 当前本地VTK管线和直接TeX；本集未使用Sculta或Blender/Manim |
| 正式母版、真机、评分、发布 | NOT_RUN | 工程预览，不计正式完成 |

实际几何包围盒 [xmin,xmax,ymin,ymax] 跨帧最小[114,322,344,602]、最大[152,360,347,606]；范围断言全部通过，几何未出指定安全区。图表为实际距离序列及时间指针；未作完整最终压缩画面逐图层审计。实际运行47.49秒（含求解、编译与编码），输出4,344,060字节，SHA256 ad9ce29cbcb25327acc4177c23f5018a66d3d8502d6460f141c3dff429605d31；trajectory.npz SHA256 ed3ec7e1a6982ff1a0a136c32d133d7a57a43dcffead9f0b071e720bad833437。
源码Git blob回读与本地测试一致：engine/lorenz.py 1241aef8a889531e1250a43d321196cba076cddc；engine/lorenz_preview.py d5633fb031399cdc5f5093844d6c03de5b397dd0；formulas.tex 99d768421ec33c313eb361a0498c2e1877e884d3。
复现：已有 requirements/vtk.txt 环境，增加 SciPy 1.17.0（requirements/lorenz.txt，未验证从零安装）；python -m engine.lorenz；OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 python -m engine.lorenz_preview；ffmpeg -v error -xerror -i renders/EP021_lorenz/preview.mp4 -f null -。原始公式日志、图层、轨迹、report.json及视频本地生成；Git保存源码与记录。下一步：更丰富运镜、图表定量标尺、逐项着色、局部指数增长分析、正式4K60、真机。正式标杆仍0/5。


## M2.32 原生4K60开场分段实测

基线 main 883f94682534f4a308c0479fccb27ebbdc306dcf。复用原数学内核、TeX编译和原创音轨，engine/lorenz_preview.py 更新至 blob b2236037b31bcec8dafebc4342c84d8c2b0162ff（远程与本地实测完全一致）。新增原生分辨率、30/60fps及半开时间区间入口，距离公式双行重排、青圆/金方辨识、对数距离刻度与共享BT.709转换。原lorenz.py、latex.py、score.py、formulas.tex的Git blob实际与main一致；本地仅摘录vtk_preview、timeline、color_pipeline所需辅助，未完整克隆仓库。未安装或执行本集Sculta、Blender、Manim，不降低正式母版标准。

数学复验7001个时刻×2轨迹，RK4四步长对DOP853短程误差0.029066727701391754、0.0009573357668688412、4.948803922315022e-5、3.072963750940337e-6；首次距离>1时刻21.56，数值轨迹NPZ SHA256 ed3ec7e1a6982ff1a0a136c32d133d7a57a43dcffead9f0b071e720bad833437，与首轮历史记录一致。3条真实standalone pdfLaTeX编译，无Missing character或LaTeX Error；F03两行布局合成尺寸1307×332（4K整体公式图层，不等于单字高度）。540p30预检30帧（初版单行布局，不计入4K成果）通过；三个非法参数负例拒绝。

本地0–3秒实际原生2160×3840、60fps、180帧，105.26秒含计算、编译、渲染和编码；H264/yuv420p、BT.709标签齐全、AAC 48kHz双声道，音视频各3.000秒。180帧非零Alpha几何安全区断言通过，包围盒跨帧最小[505,1363,1389,2412]、最大[538,1394,1389,2412]；qa_story严格完整解码，限定亮像素带横向越界0帧，-14.89 LUFS-I、-3.87 dBTP，视频PTS逐帧严格i/60（time_base 1/15360）。输出1855654字节SHA256 7681c15b85fb93a48109efad3abcac1a683e1d33837fd43b2cab56f31db97425。3张真实解码360×640截图人工检查：双行公式完整，水印可辨，轨迹仍偏暗、构图留白较大、距离图及形状标记偏小；物理真机未执行，不作电影级艺术终审。未做校准显示器或全长色彩终审。

凭据包EP021_M232_evidence.zip（37项，ZIP完整性通过），10019497字节SHA256 7af3dbced3a3b68e760bab590f8fce51a6dc8676cfc0d189d1dbb3ed442a5b93，包含实际MP4、原始3条TeX/PDF/日志、NPZ、连续PCM音轨、真实关键帧、媒体QA及本地源码快照；会话交付，不进普通Git。新增4K记录180/2700帧（剩余2520），非全长正式成片，状态保持PREVIEW_RENDERED。

复现：`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 LP_NUM_THREADS=2 python -m engine.lorenz_preview --width 2160 --fps 60 --start 0 --end 3 --out renders/EP021_M232/4k00-03`；`python -m engine.qa_story --path renders/EP021_M232/4k00-03/preview.mp4 --width 2160 --fps 60 --start 0 --end 3`。未执行全仓测试，正式标杆仍0/5、百集0/100。


## M2.33 续渲染3–5秒与前5秒连续音轨拼接

基线 main 87eacd5277464fa7977604a65ffaf5f3c6cf17cd。复用已验证的 lorenz_preview.py（Git blob b2236037b31bcec8dafebc4342c84d8c2b0162ff，本地与远端一致），不更改原有数学、镜头或色彩代码，避免重绘旧片段；本地辅助函数仍沿用M2.32摘录，非全仓克隆。原lorenz.py、latex.py、formulas.tex及join_preview.py本地blob分别为1241aef8a889531e1250a43d321196cba076cddc、9308bb7f05e198f45447bd9b345660e0e3d025ff、99d768421ec33c313eb361a0498c2e1877e884d3、bcbb59375ebffc3b26931f69abf30097c96da02f。复核上一轮0–3秒原件与凭据ZIP散列匹配，未重绘。

新3–5秒实际原生2160×3840/60fps、120帧，58.71秒，H264/AAC 48kHz双声道，BT.709标签齐全；1261007字节，SHA256 b46868c4df529c7b2f3e3e4e03b99623555aa789f3788e6799d7bec919e98708。7001时刻×2条RK4轨迹数学回归通过，四步长DOP853短程误差0.029066727701391754、0.0009573357668688412、4.948803922315022e-5、3.072963750940337e-6，轨迹NPZ散列与历史一致；三条真实pdfLaTeX standalone编译无Missing character/LaTeX Error。120帧透明几何轮廓断言通过，跨帧包围盒最小[487,1394,1376,2416]、最大[505,1418,1389,2429]；qa_story严格解码及限定亮像素横向越界0帧，-15.94 LUFS-I、-5.65 dBTP。实际360×640截图抽检：三行方程完整可见，双翼可辨，仍偏暗、留白多、图表与标记偏小，尚未进行艺术精修或物理真机验收。

复用join_preview位置参数模式实际拼接0–5秒两个相邻片段，旧180帧与新120帧全部解码YUV像素序列一致，逐帧PTS严格60fps，源音轨[0,240000)样本一次AAC编码，音轨start_pts=0、duration_ts=240000、time_base=1/48000。全长5秒300帧严格解码及限定亮像素横向越界0帧；-15.10 LUFS-I、-3.87 dBTP，输出3115475字节SHA256 9627d10b42eb17fce6314a0e275118a61dbe61706ae49cee1d0891e1abf6adbe，解码序列SHA256 98e50498bd59d473239262784102fcf85b1a21ac26193bca395bb906ba3177de。拼接不重复计为新增渲染，未用完整45秒归档门禁放行部分素材。凭据包39项ZIP完整性检查通过，12457957字节SHA256 cd49c45a4629f29cd28eb18951d618ed1215d21ce7feb7a53178f90bc334eec6，会话交付不进入普通Git。

复现：`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 LP_NUM_THREADS=2 python -m engine.lorenz_preview --width 2160 --fps 60 --start 3 --end 5 --out renders/EP021_M233/4k03-05`；复用 `python -m engine.join_preview --score /path/to/score.wav --out renders/EP021_M233/4k00-05 /path/to/4k00-03 /path/to/4k03-05`。累计原生4K记录300/2700帧，剩余2400帧。未执行本集正式Blender/Manim/Sculta、校准色彩、全仓测试、真机或90分质量门，状态PREVIEW_RENDERED，正式0/5、0/100。


## M2.34 续渲染5–9秒、真实色彩/接缝复验与连续9秒归档

基线 main 4af3e5f54f265e64ccecaf9c44aad585c0985087。沿用现有 lorenz_preview.py（blob b2236037b31bcec8dafebc4342c84d8c2b0162ff）及数学、公式、音轨、拼接源码，不重绘旧300帧。核对0–3、3–5秒原始视频、0–5秒拼接视频及两份历史凭据ZIP散列与清单一致。当前容器本地 VTK 9.6.2、NumPy 2.3.5、SciPy 1.17.0、FFmpeg 7.1.5、pdfTeX 1.40.26；Blender/Manim/Sculta CLI未安装或未检测到。渲染器、数学内核、latex.py、score.py、formulas.tex、join_preview.py、qa_story.py与主分支blob一致；VTK/timeline等仍为本地辅助摘录，非完整克隆。新增检查复用原qa_color.py（725522df4f089be28f87718a2b03884cfe4f0dd2）、qa_seams.py（606a28df4210da866259c838deeed4c8bf48b82a），完整color_pipeline.py（b5447ae9478c6119da993a363a9d5e4fce144d24）用于参考帧复验。

真实本地5–9秒原生2160×3840/60fps、240帧，118.38秒含计算编译渲染编码；H264/yuv420p、BT.709标签、AAC 48kHz双声道。输出2138148字节，SHA256 33b0ebe7cc2dd1c668c0f81e4b4d6be0c2386d66a21a94ecdc393c686dee265a。数学7001时刻×2条轨迹，四步长DOP853短程最大误差0.029066727701391754、0.0009573357668688412、4.948803922315022e-5、3.072963750940337e-6；轨迹NPZ SHA256 ed3ec7e1a6982ff1a0a136c32d133d7a57a43dcffead9f0b071e720bad833437与历史一致。三条真实standalone pdfLaTeX编译通过，无Missing character/LaTeX Error。240帧透明几何边界断言通过，跨帧最小[462,1418,1385,2412]、最大[487,1439,1389,2416]；qa_story严格解码及限定亮像素横向零越界，-14.87 LUFS-I、-3.63 dBTP。2张实际RGB参考帧（全局300、539）解码YCbCr比对最大MAE 0.174423225308642码值、P95 1码值，10色块自检通过，非校准显示或线性色彩终审。3张实际360×640压缩画面截图已生成，人工查看1.9秒截图：方程、水印完整，双翼可辨但轨迹偏暗、图表与标记偏小、留白大，未通过艺术终审。5秒边界RGB代理MAE 0.14396267361111112码值，邻近四步0.0701–0.1024；分段音轨边界PCM跳变0.002707049250602722，邻域P95 0.005913645029067993，分别256/512尾部填充；仅诊断，不保证无缝播放。

复用join_preview位置参数模式拼接全部三个原件0–9秒540帧，严格解码YUV像素序列逐帧一致，PTS严格60fps、连续原PCM一次AAC编码，源样本[0,432000)，音轨start_pts=0、duration_ts=432000、time_base=1/48000。严格解码、限定亮像素横向零越界；-14.98 LUFS-I、-3.70 dBTP。输出5252089字节，SHA256 ba2ddee66e17ca88fc55e46efb6bc9b484c881741da2dc564bd795e43e7c44b5；解码序列SHA256 0533a9427cb0f20a854be02f2c751dc233072b8a27d852440c9a92d50dedc056。原三组归档测试20/20通过（五个测试/实现源码blob已与main核对，非全仓测试），日志SHA256 b78ca9f694733160ee16f68c18960f3c74d05fec71b0389e9cd2e9c4dadb5b69。

凭据ZIP 55项完整性测试通过，17530531字节，SHA256 c7ef488c2195a7b84da332473e579d577aa778429beda4152c5c419589e6e855；此次包含三个原始视频及对应报告、9秒合并片段、当轮完整TeX及日志、NPZ、连续音轨、截图、实际运行源码和回归测试。会话交付，普通Git仅记录收据与源码，不存媒体原件。累计540/2700帧，剩2160帧；正式全长、Blender/Manim/Sculta生产链、物理真机、艺术90分及发布均未验收，仍PREVIEW_RENDERED、正式0/5、0/100。

复现：`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 LP_NUM_THREADS=2 python -m engine.lorenz_preview --width 2160 --fps 60 --start 5 --end 9 --out renders/EP021_M234/4k05-09`；按时间顺序用join_preview提供三个原始目录与完整score.wav。新增渲染240帧，拼接不重复计数。


## M2.35 续渲染9–15秒、双轨迹数学复验及连续15秒合并

基线 main c4a4c69fda0bd248e1b268228c9bab12014671b0。重读百集总纲、制作标准、单集模板及本集分镜，复用 lorenz_preview.py blob b2236037b31bcec8dafebc4342c84d8c2b0162ff、数学内核、TeX、音轨、媒体及拼接工具，本地核心源码blob均与远端一致；VTK/timeline辅助仍沿用以前的摘录，非完整克隆。核对上一轮三个原件、9秒拼接视频及55项凭据ZIP的SHA256均与清单一致，不重绘旧540帧。当前容器可用VTK 9.6.2、NumPy 2.3.5、SciPy 1.17.0、pdfLaTeX、FFmpeg；未检测到Blender/Manim/Sculta CLI，仍为后备渲染。

新9–15秒真实原生2160×3840/60fps、360帧，169.99秒（含计算、编译、渲染与编码），H264/yuv420p、BT.709标签、AAC 48kHz双声道。文件2518450字节，SHA256 b273b0d7709a4e3db92436ffc33dc02fe10cce5bcd56380d6d8249620838758a。7001时刻×2轨迹数学回归通过，原始轨迹NPZ散列 ed3ec7e1a6982ff1a0a136c32d133d7a57a43dcffead9f0b071e720bad833437 与历史一致，完整原创PCM音轨SHA256 5cb0526c4a78e9542399b48cdc9c75d64cee100461e6543bdec9b8e615556c89 与历史一致。三条真实standalone pdfLaTeX编译无Missing character/LaTeX Error。360帧透明几何边界断言通过，跨帧最小[458,1432,1389,2412]、最大[469,1443,1389,2412]；qa_story严格解码、限定亮像素横向越界0帧，-14.92 LUFS-I/-4.61 dBTP。三张真实RGB参考帧（全局540、582、899）解码YCbCr比对最大MAE 0.1594458912037037码值、P95 1，色块自检通过，非校准显示或线性色彩终审。四张360×640实际压缩视频截图已生成，人工查看2.9秒截图，参数公式、水印及双翼完整，轨迹偏暗、图表标记偏小、留白较多。9秒为分镜规定的标题及公式换镜，RGB代理边界MAE 2.076697048611111，邻近四步0.0246–0.0422；分段音轨边界PCM跳变0.006464879494160414，邻域P95 0.007470671366900205，分别512/768尾部填充；仅诊断，非物理手机无缝播放保证。

新增 tests/test_lorenz.py（blob 5e07e21290a20eeaafe8113d1a4c42b90fd67d5f，远端与本地一致），实际独立求解两组DOP853参考路径，验证生产步长两路径网格误差及图表log10距离的收敛。前8个模型时间单位，两路径最大误差4.948803922315022e-5、4.9488017070097144e-5；四步长log10距离最大误差0.0009731747167229798、2.4777424145305815e-5、1.0435051933654904e-6、5.9311040523368774e-8。新增2/2通过，日志SHA256 4d7231125bf8190a45b3aff8be77cecd557f835af0b39bac2c024ed6c53490da；原三组归档20/20通过，日志SHA256 98c17de434e2e2448036433525ccdfaab9eb1ae0f52b700a9c5cca9c0960efb4。合计22项，非全仓测试，不证明全程误差或李雅普诺夫指数。

复用join_preview位置参数模式实际拼接四个原件0–15秒900帧，解码YUV逐帧序列完全一致，PTS严格60fps，原PCM源样本[0,720000)一次AAC编码，音轨start_pts=0、duration_ts=720000、time_base=1/48000；严格完整解码、限定亮像素横向越界0帧，-14.92 LUFS-I/-3.70 dBTP。输出7768932字节，SHA256 d34b84f5a3bd13eca38398525f8d6f3eb23b1daf259cedd95f39ca41d9f05e05；解码序列SHA256 c0f79a81610bfd6a58846ca2179b2f8277092f87b8154f6aec597cdb370fbd92。

凭据ZIP62项完整性通过，23577721字节SHA256 3d79a03061648762e3cd7185eb6bc4487e8bea951bc87285f7a3bca013f27b9a，包括四个原件和报告、15秒合并片段、新片段真实TeX/PDF/日志、NPZ、完整原创音轨、截图、实际运行源码、回归日志。会话交付，普通Git保存源码和收据，未发布。累计900/2700帧（33.33%），剩1800帧；正式全长、Blender/Manim/Sculta生产链、校准色彩、物理真机、艺术90分质量门及发布仍未验收。PREVIEW_RENDERED，正式0/5、0/100。

复现：`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 LP_NUM_THREADS=2 python -m engine.lorenz_preview --width 2160 --fps 60 --start 9 --end 15 --out renders/EP021_M235/4k09-15`；按时间顺序用join_preview提供四个原始目录及完整score.wav；`python -m unittest discover -s tests -p test_lorenz.py -v`。仅新增360帧，拼接不重复计数。


## M2.36 核心混沌演化15–18秒、有限区间增长诊断及连续18秒合并

基线 main 93109d2360b5f1825a11aae2488c14677a9e4687。核验百集总纲、制作验收标准、单集模板版本与上一轮一致，复用 lorenz_preview.py blob b2236037b31bcec8dafebc4342c84d8c2b0162ff；数学、公式、音轨、质检及拼接核心源码本地Git blob与远端一致，VTK/timeline辅助仍为此前摘录，非完整仓库克隆。旧四段900帧原件、15秒合并视频及62项历史凭据ZIP的SHA256均与清单一致。首次本地渲染执行超时，临时文件丢弃，未计入新增帧；独立重试成功，未重绘旧900帧。当前容器实际可用VTK 9.6.2、NumPy 2.3.5、SciPy 1.17.0、pdfLaTeX、FFmpeg；未检测到Blender/bpy、Manim、Sculta CLI，仍为后备渲染。

15–18秒真实原生2160×3840/60fps、180帧，成功重试91.14秒（含计算、编译、渲染与编码）；H264/yuv420p、BT.709标签、AAC 48kHz双声道。文件2054890字节，SHA256 83690f9582d144fc494b91b005966aefaf0009148fc2e8c03f774c696170564f。7001时刻×2轨迹数学回归通过，NPZ SHA256 ed3ec7e1a6982ff1a0a136c32d133d7a57a43dcffead9f0b071e720bad833437，完整原创PCM音轨SHA256 5cb0526c4a78e9542399b48cdc9c75d64cee100461e6543bdec9b8e615556c89，均与历史一致。三条真实standalone pdfLaTeX编译无Missing character/LaTeX Error。180帧透明几何边界断言通过，跨帧最小[469,1408,1389,2412]、最大[491,1432,1389,2412]；qa_story严格解码、限定亮像素横向零越界，-15.84 LUFS-I/-3.64 dBTP。三张实际RGB参考帧（全局900、942、1079）解码YCbCr比对最大MAE 0.18837770061728396码值、P95 1，色块自检通过；非校准显示或线性色彩终审。三张360×640真实压缩画面截图生成，人工查看2.9秒截图，双行距离公式、水印及双翼完整，轨迹偏暗、图表标记偏小、留白较多。15秒计划标题与公式换镜RGB代理边界MAE 2.675902777777778，分段音轨边界PCM跳变0.002207256853580475，邻域P95 0.008674001414328813，分别768/384尾部填充；仅诊断，非手机无缝播放保证。

原三组归档测试20/20、双轨迹测试2/2通过，合计22项，非全仓测试。日志SHA256分别87a2d42801ce6a59163be1ccb91d41601d29c1ef5b7086ff0a9a2640178f48f0、5aed73dfc424a0d71753765c180d4133da4dee3673b802e61e3a8ad78363f279。生产步长两轨迹短程最大误差4.948803922315022e-5、4.9488017070097144e-5；log10距离最大偏差1.0435051933654904e-6，参考仅模型时间0–8。额外对模型时间10–28九个固定2单位区间计算端点平均对数增长率，六段净增长、三段净收缩，完整数值见math.md及growth-qa.json（SHA256 f29ae81db366157d5e0493772f22afd651c067f1675355babde4197abbb3eed8）。不是指数增长定律或李雅普诺夫指数，未将增长率写入画面。

复用join_preview位置参数模式实际拼接五个原件0–18秒1080帧，逐帧YUV解码像素序列完全一致，PTS严格60fps，原PCM源样本[0,864000)一次AAC编码，音轨start_pts=0、duration_ts=864000、time_base=1/48000；严格完整解码、限定亮像素横向零越界；-15.08 LUFS-I/-3.56 dBTP。输出9822315字节，SHA256 e8b6524870d2ddddeada57850b0fed10e88e7f773a7cfd63be1e8236c4fa96f1；解码序列SHA256 aa70c01cb8781f9761a71f6f3db09db601101e6e2e826905d74e655758381538。

凭据ZIP66项完整性通过，27689495字节，SHA256 9b0b2fdcb7561a47b74e98af2856a804fdc34d60ddcbcb5934efc7a5c98c7767；含五个原始视频及报告、18秒合并片段、真实TeX/PDF/日志、NPZ、完整PCM、截图、源码快照、回归日志、增长诊断及首次超时日志。会话交付，普通Git保存源码及收据。累计1080/2700帧（40%），剩1620帧；正式全长、Blender/Manim/Sculta、校准色彩、物理真机、艺术90分及发布未验收，仍PREVIEW_RENDERED，正式0/5、0/100。

复现：`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 LP_NUM_THREADS=2 python -m engine.lorenz_preview --width 2160 --fps 60 --start 15 --end 18 --out renders/EP021_M236/4k15-18`；按时间顺序给join_preview五个原始目录与完整score.wav。仅新增180帧，拼接不重复计数。


## M2.37 18–21秒原生渲染、共享时间轴与连续21秒拼接

基线 main 2ca64748938228852b3e8d7138d2c7a1b94019bb。核对总纲、制作标准、单集模板版本及核心数学、渲染、公式、音轨、色彩和拼接源码blob；复验旧五段1080帧原件、18秒合并视频及M2.36凭据ZIP散列一致。不重绘旧原件。容器VTK、NumPy、SciPy、pdfLaTeX、FFmpeg可用，未检测到Blender/bpy、Manim、Sculta CLI；辅助VTK/timeline及部分拼接辅助沿用以前本地摘录，非完整仓库克隆。

实际18–21秒原生2160×3840/60fps 180帧，146.2秒，H264/yuv420p、BT.709、AAC 48kHz双声道，2028432字节，SHA256 19f25f2b28ad19e25b8547c2b615730c9cd47a6292d81d9d6c0227a1dbe9b052；由锁定旧渲染器blob b2236037b31bcec8dafebc4342c84d8c2b0162ff生成。数学7001时刻×2轨迹，NPZ SHA256 ed3ec7e1a6982ff1a0a136c32d133d7a57a43dcffead9f0b071e720bad833437；完整PCM音轨SHA256 5cb0526c4a78e9542399b48cdc9c75d64cee100461e6543bdec9b8e615556c89，均与历史一致。3条真实standalone pdfLaTeX编译，无Missing character或LaTeX Error。几何边界跨帧最小[491,1379,1389,2412]、最大[520,1408,1389,2412]，180帧断言通过；严格解码、限定亮像素横向零越界，-15.09 LUFS-I/-4.14 dBTP。两张RGB参考帧（全局1080、1259）编码色彩比对最大YCbCr MAE 0.18046489197530866、P95 1码值；非校准显示或线性色彩终审。三张360×640实际解码截图生成，人工查看2.9秒截图，双行公式及水印完整，轨迹偏暗、图表偏小、留白较多；艺术终审未通过。18秒同镜头接缝RGB代理MAE 0.16220775462962964，音轨PCM边界跳变0.0013981214724481106、邻域P95 0.00528993085026741，非手机无缝播放保证。

新增共享 engine/lorenz_timeline.py（blob 15b2f558dfdd126f3f7f5374d236ebb1c13e9f80），提取六镜头分镜和全局frame_state，不依赖渲染或数值库；VTK入口接入（新版blob 4642989f171ee234058142bf77a39d913e1063d2），测试 tests/test_lorenz_timeline.py（blob 34290850849f8f5e89a6c94f1240beb507c37074）。30/60fps合计4050个采样状态逐项相等，4项新增测试通过；原20项归档和2项数学测试通过，共26项局部测试（五个测试模块，不是全仓测试）。归档、数学、时间轴+数学日志SHA256分别 f7e9a3bc9629d4c2af57ee768390ed1b395bfadf1b6d20e36d634cd6473e7898、bc2f3b9a7b2c56b5c41c549acb34b9b85e0e6b5f59a4525132d604e1c57d49fd、6259a7b159543d3b60bdda6fbb3c318a1051bc31ba490083bda593341fa430b6。旧/新版分别实际渲染18–18.1秒540×960/60fps六帧，解码像素序列完全相同SHA256 d7435b2b006435c204dd2f1f63dd929acc1de591c04c72bd37765b010d50d0ff；小样不计入生产新增帧，新版未执行4K生产片段，Blender/Manim尚未实际接入。

复用join_preview位置参数模式实际拼接六段0–21秒1260帧，逐帧解码YUV像素一致，PTS严格60fps，完整PCM源[0,1008000)样本一次AAC编码，start_pts=0、duration_ts=1008000、time_base=1/48000；严格解码、限定亮像素横向零越界，-14.98 LUFS-I/-3.56 dBTP。11848953字节，SHA256 5bf04aec7bdc628fd0229c2a35f6e88337d8144759bc53050c6bcf99a4ea1fbd，解码序列SHA256 fb1c8628acfced9ba32b81be3e13b7db8ad25225e9409709228deb85b952fa80。凭据ZIP77项完整性通过，30637308字节，SHA256 4b99a7eb8a5003bd6a7bb3bd5d34bd02819b4b134826ccbd3932d87bfc527c30，含六段原件及报告、21秒合并片段、TeX/PDF/日志、NPZ、PCM、截图、旧版源码和重构版源码、回归小样与日志。会话交付，普通Git保存源码和收据。累计1260/2700帧（46.67%），剩1440帧。正式Blender/Manim/Sculta、全长、线性色彩、物理真机、艺术90分及发布未验收，PREVIEW_RENDERED，正式0/5、0/100。

复现：旧渲染器锁定blob下运行 `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 LP_NUM_THREADS=2 python -m engine.lorenz_preview --width 2160 --fps 60 --start 18 --end 21 --out renders/EP021_M237/4k18-21`；新版使用相同命令但须记录新blob。按时间顺序使用join_preview拼接六个原件与完整score.wav；`python -m unittest discover -s tests -p test_lorenz_timeline.py -v`。仅新增180帧。


## M2.38 Blender Cycles 本地实测接入与21–24秒低分辨率原生有声段

基线 main 338e8feec027457986b3bb7f5c02d84a8b8f3065。复验 M2.37 ZIP SHA256 4b99a7eb8a5003bd6a7bb3bd5d34bd02819b4b134826ccbd3932d87bfc527c30 及六个原段和21秒拼接散列，未重绘旧4K。此次为会话Linux容器、非用户电脑。本地 Blender 4.3.2 可执行；EP001 既有非Sculta场景540×960静帧真实Cycles渲染成功（16 samples）。VTK 9.3.1 无此前9.6.2 EGL入口，xvfb-run 不存在，Xorg dummy socket 创建失败；未产生本轮VTK连续4K视频。本集Sculta CLI、Manim未安装，未声称二者已集成。

新增 engine/blender_lorenz.py：使用已验证NPZ和既有 lorenz_timeline.frame_state；真实Blender曲线路径、青圆/金方、Cycles/AgX、透明PNG、保守相机投影断言、逐帧数学采样点及PNG散列收据。engine/compose_lorenz_blender.py：重新求解和核对NPZ、校验收据/逐帧PNG、实际Alpha范围、共用公式图层、音轨与BT.709编码；只允许连续原生帧进入MP4。提取 engine/lorenz_graphics.py 供 VTK 和 Blender 共用，公式与文字/时间图层表达式不变；7个全局帧状态覆盖6个分镜，以同一实际透明PNG为几何输入，旧/新RGBA逐像素一致；未重新运行VTK三维画面A/B。新增验证NPZ命令，导出与历史NPZ byte-for-byte一致。将共享色彩LUT/亮像素bbox由cv2改为等价NumPy，实际补丁测试和本段媒体检查通过；其他历史视频未重渲染。

数学：7001时刻×2条轨迹与历史归档逐元素一致，dt=.005，0–8模型时间的DOP853参考误差4.948803922315022e-5，四步长误差与历史一致，初始距离1e-5，首距>1在模型时间21.56；21–24视频秒对应模型时间16–19，此段不是长期精确轨迹/李雅普诺夫指数证明。7个局部测试模块共实际32项通过（上一轮26，新增6）；仅本地摘录相关源码，非全仓安装/CI测试。实际保存源码SHA见manifest。

| 输出 | 结果 | 验收范围 |
|---|---|---|
| 21–24秒 Blender 540×960/60fps | 180个原生透明PNG，16 samples，100.554秒；实际H.264/AAC视频3.000秒，335750 bytes | 全180帧PNG hash、Alpha bbox并集 [127,318,349,582]（xmin,xmax,ymin,ymax）、数学采样、完整解码、严格PTS及音轨144000样本时间网格，亮像素横向越界0 |
| 原生2160×3840关键帧 | global f1260/1350/1439，32 samples，77.347秒，3个真实独立PNG与3张真实合成PNG | Alpha bbox并集 [510,1274,1360,2326]；并非连续4K视频，不计连续4K进度 |
| LaTeX | 两个输出各三条实际pdfLaTeX编译、无Missing character/LaTeX Error | 本机TeX Live2025格式数据库缺失，通过本地pdfTeX -ini -etex、现有宏包及Latin Modern字库、临时TEXMF/TEXFORMATS修复；没有静默替换。F03两行4K合成1307×332 |
| 音频/色彩 | -14.83 LUFS-I / -4.49 dBTP，实际BT.709标签；三张编码参考帧MAE最大0.406681、p95最大2 | 原创PCM与历史SHA256一致；非显示器标定或线性光学终审 |
| 移动端 | 真实解码360×640首中末截图 + 3张4K缩小截图 | 双行公式/水印完整、双翼辨识度较旧暗色VTK提高；轨迹1/2标记偏小、距离图字细、留白较多；非物理手机人工观看/90分评审 |

3秒MP4 SHA256 c13a6140f97c5cdb91b9819213cd446adc2e621ecfaa10da0cd60aacc7d781bb。因分辨率、后端/视效不同，绝不拼入旧原生4K连续视频。原连续4K仍1260/2700帧、21/45秒（46.67%），差1440帧；正式标杆0/5、百集0/100，状态PREVIEW_RENDERED。后续以本次实际Blender路径进行品质精修、测4K60预算，或在兼容EGL后端继续VTK工程段；主线需统一后端与Manim/Sculta合成、全长渲染、真实手机与正式验收。原始证据包包括180张540p PNG、3张4K PNG、合成结果、三条公式PDF/PNG/日志、实际math/QA/回归结果及源码快照；大文件不进Git。

复现（仓库根目录、正常配置的TeX/FFmpeg/字体与Blender 4.3.2）：
```sh
python -m engine.lorenz --out renders/EP021_M238/trajectory.npz
blender -b -t 5 --python-exit-code 1 -P engine/blender_lorenz.py -- --trajectory renders/EP021_M238/trajectory.npz --out renders/EP021_M238/blender-540 --width 540 --fps 60 --samples 16 --interval 21 24
blender -b -t 3 --python-exit-code 1 -P engine/blender_lorenz.py -- --trajectory renders/EP021_M238/trajectory.npz --out renders/EP021_M238/blender-4k --width 2160 --fps 60 --samples 32 --frames 1260 1350 1439
python -m engine.compose_lorenz_blender --geometry renders/EP021_M238/blender-540 --trajectory renders/EP021_M238/trajectory.npz --out renders/EP021_M238/composite-540 --video
python -m engine.compose_lorenz_blender --geometry renders/EP021_M238/blender-4k --trajectory renders/EP021_M238/trajectory.npz --out renders/EP021_M238/composite-4k
python -m engine.qa_story --path renders/EP021_M238/composite-540/preview.mp4 --width 540 --fps 60 --start 21 --end 24
```


## M2.39 原生 Blender 4K60 断点续渲染与同质片段约束

基线 main b4766fc1f505857451f08aaa063fc95583cbc805。未重新生成旧VTK 0–21秒，复验历史M2.37归档六段原件和21秒拼接散列、M2.38归档散列一致。优先复用已验证Lorenz NPZ、数学时间轴、公式及图层。本轮新实渲21–22视频秒（模型时间16–17）：Blender 4.3.2 Cycles CPU、AgX、32 samples、8 threads，2160×3840/60fps透明原生PNG 60张，非升频或插帧。

- 新增单写者原子检查点、严格job身份和输入/源码/逐帧原生RGBA8 PNG散列校验；同job实际先渲2帧停机，再复用2帧并新渲58帧，完整验证后才有最终report。孤立PNG保留供排查，不被静默接受；不保证并发写入或断电事务。
- 保守相机投影+16像素边界的原生不裁切render border，全60张实际Alpha范围距离边界至少46像素，bbox并集 [510,1274,1394,2326]（xyxy右下端点不含）；60张散列均不同。几何渲染总314.578秒，均5.243秒/帧。同一全画幅f1260旧32 samples vs 新32 samples实测Alpha逐像素一致、4个RGB像素有差异，最大1码值；新边界占全幅13.51%，26.367秒(3线程) vs 5.561秒(8线程)。线程数不同，不可将时间差归因于render border单因素，也非对所有镜头的像素等价证明。
- 合成端验证完整收据；新增同质片段join身份约束，拒绝混用异后端/异配置。新混接约束实际单元测试通过，本轮没有执行新的多片段Blender拼接，也没有将1秒Blender片段并入旧21秒VTK。
- QA色彩CLI支持全局参考帧编号偏移；第一次调用未指定偏移时找不到本地frame_0000，修正后3参考帧CLI结果与直接接口输出字节一致。实际BT.709编码标记及抽帧色差最大MAE 0.203489、p95最大1，非显示校准验收。
- 7001时刻×2轨迹重新求解一致，dt=.005，0–8模型时间DOP853参考误差4.948803922315022e-5，初距1e-5，首距>1在模型时间21.56；非长期精确轨迹或李雅普诺夫指数证明。三条公式本地pdfLaTeX真实编译，PDF/PNG/日志齐全，F03为两行1307×332。45项相关局部测试实际通过（新增13），非全仓CI。

| 验收项 | 实际结果 |
|---|---|
| 真实视频 | H.264 yuv420p 2160×3840/60fps、60帧、1.000秒，严格PTS、解码计数通过；AAC立体声48k、mux时间戳48000样本（不声称AAC解码无尾填充） |
| 声音与安全区 | -16.33 LUFS-I/-4.49 dBTP、亮像素横向越界0；1秒片段略低于母版-16至-14 LUFS-I要求，全长响度未验收 |
| 移动端 | 360×640实际解码首中末3截图人工抽看，双行公式、题名、水印完整，亮轨可辨；距离图标注细小、暗线偏暗及较多留白仍需精修；非物理手机或90分艺术验收 |
| 凭据 | 81项主ZIP和60张原生帧分3 ZIP，141项CRC校验通过；清单列文件名/大小/SHA256/区间，四包解压到同一根目录恢复。大文件会话交付，不进Git |

视频SHA256 a63af353a259e51020f3ee6d6ae8270b6707b6430cfc2f9d5621a5d56cbaba9f。旧VTK连续原生4K仍1260/2700帧（21/45秒）；独立Blender段60/2700帧（1秒），两个互不重叠的工程段合计1320/2700（48.89%），但不同后端、构图/材质不能当作连续同质母版。正式标杆0/5，百集0/100。Sculta/Manim、全长同质Blender/正式声音、真机和艺术终审未完成；下一轮优先统一高质量Blender镜头语言和手机图表可读性、真实续渲，不降低标准。复现脚本、源快照、数学NPZ、实际试验日志及收据见凭据包；详见manifest。


## M2.40 手机尺寸排版改版、真实 Blender 复渲与 Sculta 本地联通检查

基线 main `cc3988a01496caf6b2060437461af030e185691e`。复用现有 RK4、镜头采样及 Cycles 透明几何入口，不改初值、参数、距离定义和时间映射。提亮参考轨迹并微增管径，重排距离图标签，增大字与曲线，区分图例和字幕，保留「三千弱水杂谈」水印。共享 TeX 编译器改为基本 article 的紧边界单页 PDF，仍用 pdfLaTeX；非空墨迹、缺字和触边检查失败即停止。没有改公式真源。

- 实际本地 Blender 4.3.2 Cycles CPU/16 samples 复渲视频时间 [21,24) 秒的 180 张 540×960 原生帧（几何 217.904 秒），再合成独立 3 秒、60fps 的 H.264/AAC 预览。每帧几何凭据、透明边界、视频完整解码和帧时序通过；限定亮像素带横向越界 0 帧；-14.83 LUFS-I、-4.49 dBTP。三参考帧 BT.709 编码色彩比对通过，非校准显示验收。
- 实际重新计算两条各 7001 个采样点的轨迹，步长 0.005；DOP853 独立参考仅比较模型时间 0–8，第一条轨迹最大误差约 4.95×10⁻⁵；不作长期轨迹精度或李雅普诺夫指数结论。真实编译本集 3 个最终图层及五个标杆目录的 19 条原始表达式。公式尺寸、PDF/PNG/日志散列见合成报告。51 项 Python 单测通过。
- 手机尺寸验收：抽看最终编码的首、中、末三幅 360×640 截图及原生 4K 第 1320 帧的同尺寸缩图。公式、标注、图例、水印完整；参考双翼较清楚。未执行物理真机播放、校准显示、完整母版或 90 分艺术终审；距离轴仍是较小的辅助信息。
- 本地实测 Sculta 0.4.7 对 EP001 球体严格导出 GLB 2.0，Blender 导入单网格，包围盒 1×1×1、中心为原点。该最小检查不代表 EP021 使用 Sculta。当前没有本地 Manim/EP021 合成通过的证据。
- 原生试作以 32 samples 渲染，独立核验 2160×3840 第 1320 帧及合成静帧。凭据另存本轮 [22,22.5) 秒的部分渲染检查点（文件数见清单）；它不是完整的 30 帧片段，未计入连续 4K 进度。旧 VTK 的 21 秒与旧 Blender 的 1 秒也不与本轮改版混拼。正式进度仍为 0/5、0/100。

复现（Linux，已配置 pdfLaTeX 格式、Pillow/NumPy/SciPy、FFmpeg 与思源同源 CJK 字体）：

```sh
python -m engine.lorenz --out renders/M240/trajectory.npz
blender -b -t 5 --python-exit-code 1 -P engine/blender_lorenz.py -- --trajectory renders/M240/trajectory.npz --out renders/M240/geometry-540 --width 540 --fps 60 --samples 16 --interval 21 24 --border
python -m engine.compose_lorenz_blender --geometry renders/M240/geometry-540 --trajectory renders/M240/trajectory.npz --out renders/M240/composite-final --video
python -m engine.qa_story --path renders/M240/composite-final/preview.mp4 --width 540 --fps 60 --start 21 --end 24
```

4K 检查点：将所有证据分包恢复到同一根目录，使用同版本/构建、输入与 4 线程配置，执行同一 Blender 入口，参数为 `--out renders/M240/geometry-4k --width 2160 --fps 60 --samples 32 --interval 22 22.5 --border`；如计算或字节级来源不同，按检查点报错处理，不略过。媒体附件不上普通 Git。


## M2.41 距离首次超过 1：解释段关键镜头

基线 `89b2e8e15246441e890b0b817817aba5ed1309bb`。沿用双轨迹 RK4 数据、公式和 Cycles 几何。读取首次严格满足距离大于 1 的采样索引，在主解释镜头显示一次短字幕，并点亮对数距离图的零线。代码在阈值后保留提示约 2 秒；本工程预览到 27.5 秒为止，只验证提示开始及该片段内的显示，不声称验证过全片提示退场。

- RK4 步长 0.005：在模型时刻 21.555 的距离为 0.983839，21.560 为 1.025144；前者不超过 1，后者为该网格首次超过。分别求解两条轨迹，两组 DOP853 容差 (2e-12、2e-13，绝对容差为相对容差的十分之一)，在同一网格上得到相同首次索引 4312。两个紧容差参考与 RK4 的模型时刻 35 距离明显分歧，不据此断言长期精确值、精确过阈时刻或李雅普诺夫指数。
- 共享时间轴在 60fps 第 1593 帧不显示，1594 帧开始显示（全局帧号从 0 起）；仅对正片解释段生效，不在开头回顾提前给出结论。
- 复现：沿用 M2.40 的数学和合成命令，几何任务使用 `-t 8 --width 540 --fps 60 --samples 16 --interval 25.5 27.5 --border`。验证 `python -m unittest discover -s tests -q`，媒体 QA 的时间参数为 `--start 25.5 --end 27.5`。本次不续填 M2.40 的 4K 检查点，两项任务的时间区间及验收目的不同。

实测：Blender 4.3.2 / 16 samples 的 120 张原生 540×960 几何帧耗时 82.396 秒；合成 2 秒、60 fps H.264/48 kHz AAC 有声预览。3 条公式经真实 pdfLaTeX 编译、54 项单测通过，逐帧解码与 PTS 检查通过，限定亮像素横向越界 0，-14.36 LUFS-I、-3.34 dBTP，三个参考帧的 BT.709 编码比对通过。实际解码 360×640 抽看过阈前、首个带提示帧、末帧：公式、阈值字幕和水印可读。真机、艺术终审、正式全长及本轮 Manim/Sculta 集成未执行。


## M2.42 原生 4K60 检查点续渲

基线 `499ff3d3ca66aa333939546dcb209b84d6c3ef07`。沿用 M2.40 的同一数学 NPZ、Blender 源码、构建与渲染配置。实机 Linux CPU / Blender 4.3.2，4 线程、32 samples、Cycles、原生 2160×3840。编号 1320–1349（22.000–22.500 视频秒）；重新核验并复用旧落盘的 16 帧（其中 8 帧已在 M2.40 交付），实际新渲染其余 14 帧，耗时 278.729 秒。无孤儿 PNG，无插帧、升频或重渲已核验的帧。

合成端新增可复用的渲染边界验收：把 Blender 左下原点的渲染矩形映射到解码 PNG 的左上原点；边框元数据非法、透明几何触边或越界即失败。沿用 M2.41 排版与公式，三条公式实编，54 项既有及 2 项新增单测通过。本段位于过阈字幕前，无需在 22 秒提前展示过阈结论。

复现：按 M2.40 恢复同一任务检查点，在仓库根目录运行 Blender 原命令，参数 `-t 4 --width 2160 --fps 60 --samples 32 --interval 22 22.5 --border`；合成用 `python -m engine.compose_lorenz_blender --geometry … --trajectory … --out … --video`；对应 `qa_story` 使用 `--width 2160 --fps 60 --start 22 --end 22.5`。另存的 FFV1 BGRA 是逐帧像素无损备份，不是可替换原 PNG SHA-256 的检查点。

本轮不与旧 VTK、旧 Blender 的 M2.39 或不同规格的预览拼接，也不计作完整母版；正式 0/5、0/100。全长同质 4K60、物理真机、艺术终审与 EP021 正式 Manim/Sculta 合成仍未验收。

实测成品：30 帧完整解码与精确时序验证通过，音轨 48 kHz AAC。全部透明几何距实际渲染边界最少 46 原生像素；限定亮像素横向越界 0。3 张实际编码的 360×640 抽帧中，公式、距离图、字幕和水印完整。三参考帧 BT.709 编码比对通过；-14.85 LUFS-I、-7.87 dBTP 仅为 0.5 秒片段实测。FFV1 全包及四分包解码的 30 帧 BGRA 像素散列与源 PNG 逐帧一致。


## M2.43 真实 LaTeX 矢量公式接入 Manim 合成

基线 `28f77efada872b6afd1ab34fdb887b5d5e718c47`。以同一份 `formulas.tex` 为真源：复用 pdfLaTeX 紧边界编译，经 Poppler 把实际 PDF 字形转为 SVG 路径，经 Inkscape 将分数横线等描边展开为填充轮廓，再由 Manim Community 0.19.0 的 Cairo 渲染器输出透明覆盖率图层，按系列配色合入已有 Blender 帧。此路径不是 Manim MathTex，当前公式是静态图层，不宣称制作了公式变形动画。默认 LaTeX 栅格路径仍可复现历史版，指定 Manim 时失败即停止，不回退。

首轮肉眼对照发现 F02 的分数横线在暗底上不可读：SVG 将横线表示为描边，不能只修改填充色。先将有厚度的描边转成矢量填充轮廓，再对 Manim 实渲的覆盖率统一赋正片的浅色直通 Alpha，保留横线的有效笔画厚度。除整体字形的双向像素覆盖外，人工并排核对横线、上下标、负号与两行间距；在最终视频解码帧复核字幕、公式、标注与水印。用实际低分辨率与原生 4K 工程段验证，但不计为新增 Blender 几何帧或正式母版。

复现：可在正常的 Python 环境安装 Manim 0.19.0、Pango/Cairo 开发包及该 Python 的头文件；需要现有 TeX、Poppler（含 `pdftocairo`）、Inkscape、FFmpeg、数值依赖和品牌字体，不需要 `dvisvgm`。在当前云计算环境只向独立工作目录解包 Debian 开发包、构建 Manim 依赖，未替换系统库。合成沿用 M2.42 命令，加 `--formula-backend manim`；分段拼接须使用相同公式后端和同质渲染身份。

实测 Python 3.13.5、Poppler 25.03、Inkscape 1.4、Manim 0.19.0/Cairo 1.18.4。三个公式资产均实际编译并后端对照；两个视频镜头实际显示 F03，F01 和 F02 的核验限独立公式资产。两次合成分别复用原 540×960 的 120 帧和原生 2160×3840 的 30 帧，逐帧几何 SHA-256 与采样索引对照一致。完整解码、60fps 媒体时序及三参考帧 BT.709 抽检通过；手机尺寸实解码画面已人工抽看，限定亮像素横向越界 0；59 项单测通过。物理真机、Sculta 本集正式合成、公式动画和全长母版仍未验收。


## M2.44 Manim 公式换镜淡入与停留

基线 `ab2062c71386276215ef42b0fffb3ac62f6a5958`。依共享分镜保持 9.000 视频秒的实际切点：F01 洛伦兹方程组切出，F02 经典参数淡入，不让数学意义不同的符号彼此形变。不在 22 秒的 F03 稳态片段人工重播入场。首页第一帧及后续不换公式的切点不淡入。

选取以前没有同段 Blender 透明几何的 8.75–11.5 秒，保留新版已经验过的 21 秒以后片段，不重渲它们。复用原数学 NPZ、RK4 证据、相机与几何入口。公式仍从真实 pdfLaTeX PDF 的字形路径取得；由 Manim 0.19.0 的 `FadeIn` 在全局帧时刻逐样本渲染透明覆盖率。对齐规范色，不重画公式；检查 Alpha 单调、不得越界、终点与稳定层逐像素相同。合成身份单独记录动画模式，避免混拼静态模式。

复现：按本集现有 Blender 命令配置 540×960、60fps、16 samples、`--interval 8.75 11.5 --border`。合成开启 `--formula-backend manim --formula-motion fade`。最终视频使用 `python -m engine.qa_formula_motion VIDEO --width 540 --fps 60 --first-frame 525 --cue-frame 540 --fade-frames 24 --hold-frames 126` 复验。

实测：540×960/60fps 的 165 张新 Blender 帧耗时 84.254 秒。三条公式实编，61 项单测通过。实际解码的 F02 在 24 帧淡入后稳定显示 126 帧（2.1 秒）；合成首中末、字幕与水印抽看通过，限定亮像素横向越界为 0；三参考帧 BT.709 编码比对通过。旧过阈段选 3 帧逐像素 A/B 复核，静态模式与动画模式在稳态输出相同。两份 FFV1 透明几何无损存档逐帧解码对照源 PNG 一致。真机、4K 本镜头、完整母版和本集 Sculta 正式合成未运行。


## M2.45 同质 540p60 连续叙事：方程到双翼

基线 `f4b944a05f194824b253d7cb51f2ebe507670497`。按现有分镜取 3.000–15.000 视频秒，使用半开全局帧区间：新渲 [180,525)（345 帧）和 [690,900)（210 帧），原样接入 M2.44 [525,690)（165 帧），共 720 帧。仅补缺段，不重渲已核验的中段。几何为同配置 Cycles，公式为同版本 pdfLaTeX 字形和 Manim 淡入合成。

拼接复用 `engine.join_preview`：验身份、时间区间、逐帧 ID、源媒体散列、PCM 音源散列，视频轨不重编码；从原来同一份 48 kHz 立体声 PCM 取 [144000,720000) 样本，只为连续交付音轨编码一次 AAC。检查输出逐帧 PTS 是否精确落在 1/60 秒网格，解码 YUV 帧序列是否和三个源片段逐项相等。

公式验收按原分镜的 3 秒、9 秒切点计算：两式均淡入 24 帧；后续停留窗口分别为 [204,540) 和 [564,900)，淡入不计入停留。手机尺寸实际解码检查公式、图表、品牌及 8.75/11.5 秒接缝；接缝的 RGB 和最终 AAC 解码 PCM 量测是工程诊断，不替代真机播放或艺术终审。新旧 4K 仍不与本 540p 链路混拼。

复现：用 M2.44 同样参数、同一数学 NPZ 和对应两个区间执行 Blender 与 Manim fade 合成。按 before、M2.44、after 的顺序传给 `python -m engine.join_preview --score FULL_SCORE.wav --out STITCHED BEFORE EXISTING AFTER`。合成文件可用 `python -m engine.qa_seams STITCHED/preview.mp4 --joined-at 345 510` 复测；两个公式分别用 `qa_formula_motion` 的全局起始帧 180、切换帧 180/540、淡入 24、停留 336 帧核验。

实测：新渲 555 帧共 294.564 秒，旧 165 帧与源片逐帧一致，720 帧的精确 PTS 与 H.264 无二次编码校验通过。两组公式各稳定停留 336 帧（5.6 秒），淡入另计；限定亮像素横向越界 0。音轨精确封装 576000 源样本，解码允许 512 尾填充；-14.96 LUFS-I、-3.70 dBTP。63 项单测通过。

8.75/11.5 秒的编码接缝 RGB 代理 MAE 约 0.572/0.432 码值，高于各自附近帧；未编码 RGB 参考约 0.062/0.051。手机尺寸实际解码抽帧未见公式、图表或品牌截断，但这些结果不证明接缝无感，也不单独证明差异归因。拼接音轨的两处实测跳变量低于各自邻域 P95。后续正式母版应从统一无损序列一次编码，并作真机与艺术复审。


## M2.46 开头 3 秒：原始透明帧统一编码

基线 `d9760c126993206e56cb8df3177ccfc3bda8cdd6`。新工作环境能恢复 M2.45 的工程视频和验收包，但该包没有 [3,8.75)、[11.5,15) 两侧的原始透明 PNG；未以有损 MP4 作为原始帧，也未重渲这些前轮区间。对仍缺同款 Blender 开头的 [0,3) 单独实渲，取两个新作业 [0,90) 与 [90,180) 的全局帧。此段是分镜规定的开头预告，不提前显示正片过阈字幕；未宣称完成前 15 秒统一编码。

合成器现可重复传 `--geometry`，按顺序读取原作业报告和逐帧摘要。检查空/重目录、跨作业身份、间隙、重叠、时间状态与原生透明几何规格；不合成伪造的统一检查点。通过后从 RGBA 只启动一次统一视频编码，音轨按全局 PCM 样本切片后一次 AAC 编码。等时间记录了同源 A/B：同一批 180 张 PNG 分开编码后无重编码拼接，以及统一编码；不新增比较用 Blender 帧。

复现：使用同一已核验数学 NPZ，按现有 Blender 入口在 540×960、60fps、16 samples、8 线程下分别输出 `--interval 0 1.5` 与 `--interval 1.5 3`。合成调用 `python -m engine.compose_lorenz_blender --geometry OPEN_A --geometry OPEN_B --trajectory TRACK --out OUTPUT --video --formula-backend manim --formula-motion fade`；对统一和分段版本均执行 `qa_seams VIDEO --joined-at 90`。四包保留原始 PNG 字节：A1/A2 同解压根恢复 open-a，B1/B2 恢复 open-b；各第一包含完整原作业报告。包内 PNG 逐一验收据 SHA-256。

实测：180 张新 Blender 帧共 87.454 秒，3 条公式实编，66 项单测通过。统一版完整解码、60fps 帧时序、144000 PCM 源样本封装与三参考帧 BT.709 编码比对通过；限定亮像素横向越界 0；已人工抽看 360×640 实际解码画面。两个对照都读取同一批几何摘要和采样索引，三张编码前参考 RGBA 逐像素相同；1.5 秒边界，分段编码版 RGB 代理 MAE 约 0.445，统一版约 0.135（下降约 70%，落在相邻帧量测范围）。此 A/B 仅证明新开头这一个边界，未复现旧 12 秒的两个接缝；真机、全长同质母版、艺术终审及正式 Sculta 合成仍未验收。


## M2.47 前 15 秒原始几何统一编码

基线 `a01784a94ca5afad1022dacf5038b43d3882a35f`。按 60 fps 全局帧号复用 M2.46 [0,180) 的原 PNG，补渲 [180,525) 和 [690,900) 共 555 张无法取回的原始透明帧。M2.44 的 [525,690) 共 165 帧从当时留存的透明 FFV1 恢复；对照仓库清单的 FFV1 分包及验收 ZIP SHA-256，再核验验收包中从原 PNG 导出的逐帧 BGRA 像素摘要。恢复 PNG 有新文件散列，不借用旧 PNG 的字节散列。原始几何作业与收据字节保留，合成器在读取每张恢复图时再次验证像素。全程不使用上一版压缩成片作为几何输入。

五个空间与时间配置一致的几何来源送同一个合成进程。Manim 与已实编公式继续使用全局时间轴，视频从未压缩的合成 RGB 只编码一次，音轨从原 PCM 精确取 [0,720000) 样本、只编码一次。用精确帧时序、公式淡入与停留、实际手机尺寸画面及旧接缝前后取样验收。旧 12 秒的两个接缝在新输出对应全局帧 525、690。

复现中段：`python -m engine.recover_lorenz_geometry --entry manim_m244 --evidence M244验收.zip --out MIDDLE PART01.mkv PART02.mkv`，参数用清单规定的文件和顺序。然后向 `compose_lorenz_blender` 依序传五个 `--geometry`，选择 `--formula-backend manim --formula-motion fade`。本轮新原始帧分包（连同 job/checkpoint/report）保留原字节；解压到同一根后使用各自 before/after 子目录。恢复来源的 PNG 永远区别于原文件。正式成片和真机审查单列。

实测：900 帧完整解码，PTS 精确 60fps，视频与音轨各从原始输入一次编码。3 条公式实编，68 项单测通过。第一版 H.264 CRF18 的 F01 停留轮廓重叠最低 0.942，未达到既有 0.95 门槛；不改门槛，只用同一几何改为 `--crf 14`。F01/F02 最低约 0.975/0.987，分别淡入后稳定 5.6 秒。3 张 BT.709 参考帧与手机尺寸实解码抽帧通过，限定亮像素横向越界 0。

两处旧接缝的 RGB 代理相邻帧 MAE，从此前约 0.572/0.432 变为本版约 0.057/0.039 码值。因为两侧有补渲且编码配置不同，这是跨版本量测，不是同源单变量实验，也不证明所有设备上无感。两处的解码音频跳变量低于各自邻域 P95；AAC 标记封装 720000 个源样本，解码尾填充单列。全长 4K60、物理真机、艺术终审、正式 Sculta 合成仍未验收，正式 0/5、0/100。


## M2.48 一次编码延长至 21 秒

基线 `5b25bd9b5c6acae440b70bff216f2197fe40ef8a`。继续使用 M2.47 已验收的前 900 张几何（原始 PNG 及逐像素核验恢复段），仅补渲 [900,1260) 的 360 帧。视频 15.000 秒切到双轨迹距离解释并淡入 F03；模型时钟由约 9.983 进到 10.000，不因合成边界重置。21 秒以前没有到达模型时间 21.56 的首次过阈采样，不增加过阈提示，也不把短段增长当成单调增长或指数定律。

验收命令新增 `python -m engine.qa_formula_program VIDEO --width 540 --fps 60 --first 0 --count 1260`，从共享分镜推导换式和可见停留窗口，并在最终视频重新读出各式的淡入和稳定字形。不换公式的镜头不重启淡入；截断到读不足两秒的条目不记通过。对物理接缝（全局 525、690）和有意的 900 标题/公式切镜分别量测；缩小后的几何区域抽检和全屏切镜变化分别保留，不把整页文字变化归为几何突跳。

实测：新增 360 帧耗时 173.3 秒。旧 900 帧的全局编号、采样号和几何摘要与 M2.47 一致；输出 1260 帧音视频一次编码，解码、精确帧时序、48 kHz 音轨 [0,1008000) 源样本和 BT.709 抽检通过。三式实编，全套 71 项单测通过；三次淡入各 24 帧，最终视频三式各验证完整静止 336 帧（5.6 秒）。实解码手机尺寸抽看开场至新切点，限定亮像素横向越界 0。

全屏 900 切镜包含有意的标题与公式替换，RGB 代理 MAE 约 1.797 码值；限定几何区域约 0.181，处于该区域相邻帧范围 0.179–0.228。旧 525、690 两处全屏代理约 0.057、0.039。模型采样的两轨迹距离最大约 0.00136，未到 1；不能把画面第 21 秒和模型第 21 秒混为一谈。新增原始 PNG 与收据分 7 个包按 SHA-256 归档，先前恢复方案保持不变。真机、原生全长 4K60、艺术终审和本集 Sculta 正式合成尚未验收；正式 0/5、0/100。


## M2.49 前 29 秒与原创高亢配乐

基线 `f9e89aae5a37fa1e095ccd5cb8cea7f7c2c06f13`。复用前 21 秒同一批几何（1260 帧，不重跑 Blender），只补 [21,29) 秒的 480 张透明帧，从同一条 RGBA 时间线单次编码。数学仍用核验过的 RK4 采样，由 `frame_state` 及 `crossing_cue` 找到字幕首帧 1594（26.5667 视频秒；模型网格首次严格大于 1 在 21.56）。本段不能证明长期精确轨迹或李雅普诺夫指数。

新增 EP021 可选 `kinetic` 原创合成配乐：144 BPM，开头鼓点直接进场，合成低频与脉冲旋律为主，事件前 0.24 秒收音，主重击从全局 PCM 样本 1275200 发声。振荡器、固定种子噪声、合成鼓、和弦与旋律由项目代码生成；未加载录音、循环素材或外部采样，无旁白。其他项目的旧配乐默认不变。45 秒 PCM 母轨独立保留；预览在 29 秒前仅作 0.12 秒音频收尾淡出，不写入可续编母轨。合成一次 AAC，报告记录配乐来源、参数和散列。手机频段代理为 180 Hz–8 kHz 折叠单声道，不能代替真机听测；不保证平台传播表现。

复现：补段用同一 Blender 参数 `--interval 21 29`。统一合成由前七个连续几何作业输入，在 M2.48 参数上追加 `--score-preset kinetic --audio-tail .12`。用 `python -m engine.qa_lorenz_score VIDEO --score-receipt OUT/score.json --trajectory TRACK.npz` 检查字幕与重击帧绑定和最终解码音频（立体声与小扬声器代理）。余下 29–45 秒、正式 Sculta 集成、真机和 4K 母版单列。

实测：480 张新 Blender 帧耗时 197.672 秒；前 1260 张的几何散列、全局帧号和采样号逐项相同。1740 帧时序和一次编码通过，音轨按精确源区间 [0,1392000) 封装；三式实编，74 项单测通过。最终手机尺寸解码前后帧确认第 1593 帧没有金色阈值字幕，第 1594 帧出现，与采样级配乐重击同一时点。三处公式稳定显示区分别为 5.6、5.6、13.6 秒（不含 0.4 秒淡入）。

最终 AAC 重测 -15.11 LUFS-I、-1.76 dBTP；以重击前收音乐窗为参照，重击后短窗立体声 RMS 上升约 22.4 dB，单声道 180 Hz–8 kHz 代理上升约 21.0 dB。增量描述的是该两个短窗，不是把总体音量抬高 21 dB，也不是实际手机听感。BT.709 参考帧比对通过，限定亮像素横向越界 0。9 包原始透明帧按字节摘要归档；未发布或采集流量，正式验收 0/5、0/100。


## M2.50 完整 45 秒工程版与配乐收束

基线 `b8eee15f7ea3bd7bfca250ad7269b0c72d7c499f`。前 1740 张几何按原作业复用；仅补 Blender [1740,2700) 的 960 张图，用同规格统一合成，不用上一版有损 MP4 作为源。结尾从「规则确定，远期难预测」落到有限时间数值演示；未把给定模型的距离曲线当作混沌证明、长期轨迹预测或李雅普诺夫指数。

沿用 144 BPM 原创母轨的前 29 秒（源 PCM 字节一致），正式 45 秒取消工程短片在 29 秒的收尾淡出。终止重音落在第 2640 帧（44.000 秒，2,112,000 PCM 样本）；最后半秒自然衰减，不声称专为无缝循环制作。首过阈重击仍为第 1594 帧。没有引入外部音频素材。对实际 AAC 解码的立体声与 180 Hz–8 kHz 单声道代理分别验收重击、结尾收束、全片音量；真机听感单列。

复现：按 M2.49 的参数新渲 `--interval 29 45`，按时序传全部几何作业给合成器，使用 `--score-preset kinetic`，不加 `--audio-tail`。全片评分用 `qa_story --start 0 --end 45`，逐式用 `qa_formula_program --first 0 --count 2700`，音画用 `qa_lorenz_score VIDEO --score-receipt MIX.json --trajectory TRACK.npz --full`。这里只是工程验收，尚不是正式评分 90 分质量门。

实际完成 540×960/60fps、45.000 秒、2700 帧的有声工程版。前 1740 帧几何摘要与采样索引逐一相同；三条公式实编，75 项单测通过，F01/F02/F03 在最终解码分别稳定显示 5.6、5.6、29.6 秒。逐帧 PTS、三个 BT.709 参考帧、实际手机尺寸抽帧通过，限定亮像素横向越界为 0。29 秒处整帧 RGB 代理差约 0.081 码值，处于附近帧约 0.052–0.119 的范围；不是对所有设备无感的保证。

45 秒单次编码的 AAC 实测 -14.80 LUFS-I、-1.76 dBTP，封装恰好 2,160,000 个源 PCM 样本。重击与终止重音均通过解码立体声和限带单声道动态检查；尾窗立体声 RMS 约为终止重音窗口的 1.4%。配乐源前 29 秒的 PCM 字节逐一相同。末段 960 帧的 FFV1 分 12 包，解码 BGRA 与源 PNG 逐帧匹配；清单项 `ending_lossless_m250` 可按 M2.47 的恢复入口使用 `source-alpha.md5` 重新核验。该段为有限精度演示，在所示后段既有距离上升也有下降，不能声称长期逐点准确。原生 4K60、正式 Sculta 合成、真机、艺术终审及平台发布均未验收；正式 0/5、0/100。

## M2.51 原生 1080p60 兼容版开场与验收工具

基线 `2c046b3e43ed39a99de30b8fefbfea41423954dd`。几何规格 1080×1920、恒定 60 fps、Blender 4.3.2 Cycles CPU（16 采样，完整画布中的保守透明边界，不缩放旧帧）。沿用真实 Lorenz 数值轨迹与 144 BPM 原创母轨；不混入旧有损帧。

- **数学与时钟。** 50 位十进制标量 RK4 独立复算：门槛前第 4311 个模型采样距离约 0.98383909，第 4312 个约 1.02514360。首个超阈网格时刻是 21.560；首次把提示画入片中的第 1594 帧采样为 21.565（片中 26.5667 秒），字幕分开标注，未声称求出连续时间的根或证明混沌。实际用 7,001 点双轨迹继续绘图。
- **中文排版与公式。** 1080p 及以上检查字形的真实像素范围，而非仅检查文本锚点。移动署名和说明行，限制公式宽度，并在原生开场每帧合成时拦截碰撞。额外用相同合成代码对整片 2,700 个字幕/公式状态做源层预检；这些状态**不是**已渲染的 2,700 帧视频。另渲 10 张不连续的原生关键帧，抽查三条方程、参数分式、过阈前后及片尾在 360×640 模拟画面中的辨识度。
- **配乐。** 保留 144 BPM 原创合成声部；开场节选做 0.12 秒收尾，不更改 45 秒母轨。修正音轨 QA 将片段误判为全长的参数覆盖问题：片段只按实际全局索引验证重击和真峰值，不用节选响度代替全片响度，也不要求不存在的片尾。M2.49、M2.50 已编码 AAC 分别复验通过。

复现入口（先生成已验证的轨迹）：

```bash
python -m engine.lorenz --out renders/EP021/track.npz
blender -b -t 8 --python-exit-code 1 -P engine/blender_lorenz.py -- --trajectory renders/EP021/track.npz --out renders/EP021/native-intro --width 1080 --fps 60 --samples 16 --interval 0 3 --border
python -m engine.compose_lorenz_blender --trajectory renders/EP021/track.npz --geometry renders/EP021/native-intro --out renders/EP021/native-intro-composite --video --formula-backend manim --formula-motion fade --crf 14 --score-preset kinetic --audio-tail .12
python -m engine.qa_lorenz_layout --trajectory renders/EP021/track.npz --out renders/EP021/native-overlay --width 1080 --fps 60
python -m engine.archive_lorenz_geometry --geometry renders/EP021/native-intro --out renders/EP021/native-intro-archive
```

**实测结果。** 开场 0–3 秒、180 帧实际渲染和一次编码；几何渲染合计 310.98 秒。解码帧数与 PTS、三张 BT.709 参考帧和移动尺寸截图抽查通过。此段 F03 连续清晰显示 3.0 秒，解码字形与首帧的最小 IoU 为 0.99984；没有声称其余两式已在 1080p 视频中通过持帧验收。源层全片预检使用 [87,231,864,1497] 像素安全区，限定视频亮像素带横向越界 0；两项均不是实体手机测试。解码 AAC -15.65 LUFS-I、-2.89 dBTP（仅开场节选）；80 项单测通过。完整 1080p、原生 4K60 正式母版、正式 Sculta 合成、实体手机、艺术终审、发布均未确认；正式计数 0/5、0/100。

180 张原生透明几何封存为 8 个 FFV1 分卷。归档程序逐帧比对解码 BGRA 和原始 PNG 的 BGRA，180/180 像素一致；恢复所得 PNG 不承诺文件字节相同。可通过清单项 `native_opening_m251` 和证据包使用 `engine.recover_lorenz_geometry` 接回原生合成。

## M2.52 原生参数切换、过阈重击与续跑

基线 `f6d73fdc6b1949f58bc8e88b5c23aac875103539`。沿用已排定的同规格 Blender 作业，不重渲 M2.51 开场、不改原始 144 BPM 配乐。索引从 0 起，视频时间与 RK4 模型时间分开。

- 参数段 [8.75,11.5) 秒，对应 [525,690)。F02 在全局 540 帧切入，0.4 秒淡入后稳定 126 帧（2.1 秒）。核对模型常量 `(10, 28, 8/3)` 与 LaTeX 源；在最终 H.264 解码的 126 帧中，分子笔画最小覆盖 99.73%，横线与分母 100%（相对经验证的源图层核心不透明像素）。这不是在所有设备上对可读性的保证。
- 过阈段 [25.5,28) 秒，对应 [1530,1680)。全局 1594 帧等于片内第 64 帧（从 0 计）；48 kHz 重击的计划位置是全局样本 1275200、片内 51200。不用四舍五入为 26.57 秒的时间去对齐。对最终解码图逐帧检查金色提示首帧，对实际 AAC 检查短窗动态和与原始 PCM 重击波形的偏移。
- 续跑入口 `python -m engine.lorenz_native_plan --root RENDER_DIR --trajectory TRACK.npz` 只读进度，分开记录已封存帧与未封存检查点。追加 `--run` 才会复用一致作业并补渲缺失区间；不要与正在向同一目录写入的 Blender 作业同时使用。完整区间封存之后才合成；合成器复核全部源像素散列及作业身份，有效的同一全片也不会重复编码。此入口不替代最终媒体、公式、真机和艺术验收。

M2.51 开场的 8 个独立 FFV1 分卷已再次经生产恢复入口重建，180/180 BGRA 像素通过固定凭据，恢复文件并非原 PNG 字节。新片段继续在源层核对透明边界、数学采样号及帧散列，H.264 本身没有透明通道。

过阈段初版 AAC 真峰值达到 +0.39 dBTP，未通过，未交付。仅对这段从原始 48 kHz PCM 重新截取并衰减 2.5 dB 后重编音轨；H.264 数据直接复制，包摘要、帧检索及音轨长度复核，未重渲画面，也未改变全片原创母轨。最终解码复测 -15.41 LUFS-I、-4.88 dBTP。两段原生透明几何均另外通过 FFV1→BGRA 的逐帧无损对照；仍然只保留实际渲染的非连续片段，不计全片、真机、艺术终审或正式标杆。

实测：过阈段解码中，前 64 帧目标区未检出金色提示，恰从片内第 64 帧开始出现并延续到片尾；AAC 鼓点与源 PCM 在 ±20ms 搜索内的最大相关落在 0 样本偏移（相关系数 0.9934），限带单声道短窗的重击提升约 21.1 dB。上述是解码与代理信号测量，不代替真机听看。两段共 315 个新原生画面、两个独立有声视频；连同已验收的开场，累计 495/2700 个连续片段内的原生帧，跨段空缺不计入。85 项单测通过。

## M2.53 执行环境恢复与原生片尾

基线 `f45287ecacd83c6ce125c263f600bdad554bc686`。执行环境回收，未归档的中间进度无法回读，不纳入完成数。重新取已固定散列的三个无损分段，恢复开场 180、参数 165、过阈 150 帧；依据 FFV1 解码后的 BGRA 摘要核验像素，不冒称恢复了旧 PNG 字节。重算轨迹 NPZ 的 SHA-256 与旧作业完全相同；去除帧区间后的 Blender 作业签名在恢复三段和新片尾之间相同。新环境实编三条 TeX，并从恢复的第 1594 帧完成真实 Manim 合成截图。

修复续跑入口无法识别合法恢复目录的问题。现在复用合成器同一套凭据验证；`--verify` 会打开每张已封存图像，检查原件 SHA-256 或恢复像素摘要，以及原生 RGBA 与透明边界。没有封存的检查点仅用于显示进度。此轮只重渲没有可验副本的区间。

片尾 [43,45) 秒对应 [2580,2700)，120 个原生 1080×1920/60 fps 帧，Blender 实渲 259.225 秒。此段刻意将模型时钟定在 35，镜头继续移动；字幕标为「有限时间数值演示」。保持原 144 BPM 母轨且 WAV SHA-256 逐字节相同，不另加片尾淡出。实际 2 秒节选解码为 -14.44 LUFS-I、-3.84 dBTP，限定亮像素范围未越界。移动尺寸抽帧不是实体真机验收。当前核验的 615/2700 帧来自四段互不相邻的片段，未跳段拼接、不计全片上架或正式 4K60 验收；其余区间从已验证的原生规格继续渲染。87 项单测通过。

最后一式 F03 连续稳定显示 2.0 秒，解码字形最小 IoU 为 0.99984。终止重音在第 2640 帧（44.000 秒，片内第 60 帧）；限带单声道短窗约提升 21.3 dB，尾窗立体声 RMS 约为重音窗的 1.40%，保留可听的收束过程。使用 5 个 FFV1 分卷另行归档此段，每帧 BGRA 与原生 PNG 像素核对一致，可通过清单项 `native_ending_m253` 重建。

## M2.57 45 秒原生 1080p60 兼容版

基线 `20e620d861c28126e4608210c1e67af3ef61dad0`。本次独立生成完整 45.000 秒、1080×1920、60 fps、2700 帧有声兼容版，源渲染 264.80 秒。未放大旧视频，也未拼接独立 Blender 分段。实际使用 VTK 本色几何、Sculta 0.4.7 球体 GLB、Blender 4.3.2 Cycles 渲染距离读数珠；Manim 0.19.0 加载真实 TeX 公式矢量并输出透明层。不是全长 Blender 正式管线。首次短预检因几何靠下被拒，调整相机后重跑通过，才启动全片。

| 验收项 | 结论与凭据 |
|---|---|
| 数学 | 独立重算 14,000 步 RK4；另用 DOP853 确认两条轨迹的首个大于 1 的距离采样是样本 4312，模型时刻 21.560。不是连续时间精确首越时刻，不用距离图估算李雅普诺夫指数。 |
| 原生画面 | VTK 相机裁剪子视口但保持最终每像素尺度；把几何按原像素位置贴合到原生竖屏，不放大几何。逐帧核对 2700 连续 PTS、透明几何和文字安全区。解码抽检 12 张 BT.709 参考帧，分量 MAE 最大 0.255 码值。 |
| 公式与移动尺寸 | 3 条实编、4 次稳定持留（3.0、5.6、5.6、29.6 秒）；检查稳定段的 β 分式及全部 2700 张 360×640 解码画面，亮像素越界 0 帧。这是移动尺寸检查，不是实体手机观看。 |
| 音频 | 144 BPM 原创母轨 SHA-256 与旧版一致，无外部采样。AAC 解码 -14.72 LUFS-I、-2.38 dBTP；第 1594 帧采样提示与 48 kHz 音频样本 1275200 对齐，重击在小喇叭限带代理窗约提升 21.0 dB。第 2640 帧终止重音通过复核。 |
| 回归与归档 | 102 项 Python 单测通过。完整视频 SHA-256：`46965707b4c6683d2d9f3c8abce167bb738f8fbad1db44da9efb067fc744ffd5`。实际工具版本、源 blob、公式产物和解码测量见 [清单](manifest_m257.json)。 |
| 未验 | 原生全长 4K60 正式母版、实体手机看听、艺术评分与平台发布。以前的 Blender 1080p60 仍是 615 帧已验证归档，不用新 VTK 帧补写它的进度。 |

复现命令（安装已锁定的实际工具链后，从仓库根目录运行）：

```sh
python -m engine.sculta_smoke --out renders/sculta_smoke
blender -b -t 5 --python-exit-code 1 -P engine/blender_probe.py -- renders/sculta_smoke/sphere.glb renders/sculta_smoke/probe.png
python -m engine.lorenz_preview --native --width 1080 --fps 60 --glb renders/sculta_smoke/sphere.glb --probe renders/sculta_smoke/probe.png --out renders/EP021_native_vtk
python -m engine.qa_lorenz_episode --video renders/EP021_native_vtk/preview.mp4 --receipt renders/EP021_native_vtk/report.json --out renders/EP021_native_vtk/decoded
```
