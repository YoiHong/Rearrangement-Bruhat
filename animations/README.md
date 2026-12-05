# 动画与本机复现

当前粗剪入口：[十一节连续粗剪](output/rough-ch01-11-v02.mp4) · [仅看第 10–11 节](output/ending-ch10-11-v02.mp4) · [粗剪工作单与渲染命令](粗剪说明.md)。第 07 节 5:41 起用 \(S_4\) 全图及相邻两层说明可达性，第 09 节在 8:04 接入完整深色宋体 V05；9:04 起完成双向刻画，回到优惠券收尾。只有第 09 节有正式原声。以下记录保留了早期白底片和局部试镜的独立复现方法。

## V05 · 用零和一，把点积变成数点

仅制作 \(w=3124,\ p=q=2\) 的一分钟低清审核片。左图保持第 \(i\) 列、第 \(w(i)\) 行的点位和对应输入色；右侧推导随实际口播逐步出现。全片、高清、最终字幕和发布均不在此流程内。

## 风格试镜（11 月 28 日）

[深色点阵试镜](output/V05-color-study-v02.mp4) · [与白底片同一时刻的对照](output/V05-color-study-v02.png)。这是独立的 720p、30 fps、约 22 秒试镜，复用原音 38.483 秒至片尾；完整白底片保持不动。仓库根目录运行 `.venv/bin/python animations/v05_style.py` 可重新生成，自动另存。

建议让点阵成为主要画面，原来的输入色只表示点的身份。蓝、粉两种划线分别表示删上行与删左列，并对应算式中的两个减项；用方向和文字同时区分，避免只凭颜色理解。薄荷绿的 `+1` 纠正重复扣除，金色保留给右下点数。试镜约第 9 至 14 秒可检查：放大的是原点的副本，图中的点始终留在原格，补回后仍净扣一次。结尾按项把数值换成一般式。

**技术来源与取舍。** `sample/` 的两张参考图只用于观察构图：第一张的图形和公式共享强调色，第二张的主体与读数各有空间。片中没有使用其图像、角色或标识。只读对照了社区仓库 `adithya-s-k/manim_skill` 的两个 skill（固定提交 `cef04501`），没有安装第三方 skill 或运行其脚本：

- [manim-composer：视觉分镜](https://github.com/adithya-s-k/manim_skill/blob/cef045011722d285692e3381d12d4d637da56e18/skills/manim-composer/references/visual-techniques.md)。取逐项揭示和局部放大，舍去与本段无关的相机运动。
- [manimce-best-practices：对象变换](https://github.com/adithya-s-k/manim_skill/blob/cef045011722d285692e3381d12d4d637da56e18/skills/manimce-best-practices/rules/transform-animations.md)。`TransformFromCopy` 从原点阵引出减项，`ReplacementTransform` 把两个 `−2` 分别变成 `−p` 和 `−q`。沿用本项目 Manim Community/Cairo，无需改装 ManimGL。

**字体对照。** 作者已认可上述深色方向。[宋体试片](output/V05-songti-study.mp4)仅把中文标签从 `Hiragino Sans GB` 常规体换成 `Songti SC` 粗体；LaTeX、字号、镜头和动作时间不变。[局部并排图](output/V05-songti-study.png)取自两版在原音 49.94 秒处的画面，保留原像素，方便比较“这个点扣了两次”和底部“上两行／左两列”。以 390 像素宽查看整帧，底部短标签偏小，建议正式布局时放大一级。宋体未定稿。

仓库根目录运行 `.venv/bin/python animations/v05_style.py --songti` 可重做宋体试片；如保有 `V05-color-study-v02.mp4`，亦输出同帧对照图。不加参数仍重做黑体试镜，均不覆盖已有输出。宋体版 1280×720、654 帧、21.798 秒，全段解码通过；两版的 AAC 码流 SHA-256 相同，宋体版与截取的原音同位置采样相关系数为 0.999978。

## 本机渲染

在仓库根目录运行：

```bash
.venv/bin/python animations/render_v05.py
```

成品在 `animations/output/V05-review-480p15.mp4`。重跑另存为 `-v02`、`-v03` 等；指定 `--output 新名字.mp4` 时拒绝覆盖。渲染只读 `voiceover/output/sample_v05/a8a3ceed51028bab/` 的原音频和 `timeline.json`，不读取密钥。缺失或音频指纹不匹配时停止，不重新合成。原目录里的 `subtitles.srt` 可手动加载，未烧录进画面。

- `v05.py`：Manim Cairo 场景、原图配色、点阵与动画动作。`v05_assets.py`：本地素材定位及指纹检查。
- `render_v05.py`：只渲染 `V05`，用 FFmpeg 把既有 MP3 编码为兼容播放器的 AAC；不剪音、不改变速度、不补停顿。
- `verify_v05.py`：检查封装、视频全段解码、六个段落解码音频与源音频在相同采样位置的相关性，以及选定帧的点色、遮罩和划线。

单独复验：

```bash
.venv/bin/python animations/verify_v05.py animations/output/V05-review-480p15.mp4
python3 static/verify_math.py
python3 -m unittest discover -s 配音 -v
```

## 看哪几秒

| 时间（秒） | 看点 |
| --- | --- |
| 0.00–9.11 | 列权重 \(a\) 在上、行权重 \(b\) 在左，与格子的行列编号分开。|
| 9.11–25.12 | 值为一的列和行交于右下；金点贡献 \(1\times1\)，紫点贡献 \(1\times0\)。留时间自己数黄色区域。|
| 25.12–38.48 | 四个点随“三、一、二、四”依次圈出；\(q=2\) 竖分界、\(p=2\) 横分界固定，右下只有一个点。|
| 38.48–51.78 | 先看四个点。约 40.0 秒遮上方、43.7 秒遮左侧；左上珊瑚点出现两道划线。约 50.6 秒只撤掉第二道，表示补一次后仍净扣一次。|
| 52.68–结尾 | 回到黄色右下和绿色左上，先数 \(1=4-2-2+1\)，再读阶跃权重下的一般式 \(F_{a,b}(w)=n-p-q+R_w(p,q)\)。|

段落使用缓存时间线，容斥首个删减还使用第六条字幕起点 39.852 秒。其余句内动作是根据原音短句和停顿选定的剪辑点，不是服务提供的逐词时间戳。所有动作对齐同一条 15 fps 帧轴；末帧覆盖音频尾部，不把时间线里的停顿再加一次。

## 重建独立环境

本机是 Apple Silicon、macOS 26.5.1，使用 Homebrew CPython 3.14.6、Cairo 1.18.4、Pango 1.58.0、FFmpeg/ffprobe 8.1.2、TeX Live 2023 (`latex`, `dvisvgm` 3.0.3)。中文用系统的 `Songti SC` 和 `Hiragino Sans GB`，公式用 LaTeX。Python 依赖快照在 `requirements-macos-arm64.txt`，主库 Manim Community 0.20.1。不要使用相邻项目的环境。

同配置新机器，先准备上述系统工具及 Xcode 命令行工具；从仓库根目录执行（首次安装从 Python 包索引下载，不涉及 TTS）：

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install pkgconf==3.0.7.post0
export PKG_CONFIG="$PWD/.venv/lib/python3.14/site-packages/pkgconf/.bin/pkgconf"
export PKG_CONFIG_PATH="$(brew --prefix)/lib/pkgconfig:$(brew --prefix)/share/pkgconfig:$(brew --repository)/Library/Homebrew/os/mac/pkgconfig/$(sw_vers -productVersion | cut -d. -f1)"
.venv/bin/python -m pip install -r animations/requirements-macos-arm64.txt
.venv/bin/python -m pip check
.venv/bin/python animations/render_v05.py
```

在新 checkout 上须单独恢复原音频缓存；虚拟环境、音频和审核 MP4 均不在 Git 中。

## 本次实测

- 原 MP3 的 SHA-256：`e8cc6449de5a82037cf9f9cbfc4d8a9fa5f359024d8df5d05888a5377f033fff`；源容器 60.264 秒。
- 审核 MP4：H.264、854×480、904 帧；容器 60.264714 秒。AAC-LC、32 kHz、单声道，时长 60.248 秒。MP3 编码前置样本剔除及 AAC 尾帧会影响时长读数；两轨播放起点均为零，未改变口播节奏。
- 逐段对照解码信号，同采样位置相关系数最低 0.99997（四舍五入）。全段视频解码、关键帧像素检查、数学检查、13 项配音离线测试和 `pip check` 均通过。
- 已看过覆盖六个段落的抽帧，重点复看重复扣除、补回与最终公式。是否足够易懂、节奏是否合适，仍由作者看片决定。
