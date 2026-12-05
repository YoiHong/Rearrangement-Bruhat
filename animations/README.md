# 动画（Manim）

`animations/` 是视频画面部分的 Manim 实现：每个场景一个 `.py`，`render_*.py` 负责渲染，`verify_*.py` 负责校验成片。

## 文件一览

| 文件 | 用途 |
|---|---|
| `v05.py`、`v05_style.py` | 第 09 节 V05 点阵场景，以及配色与字体试片 |
| `v05_assets.py` | 定位本地已审核音频与时间线，并做 SHA-256 指纹校验 |
| `render_v05.py` | 渲染 V05 成片，用 FFmpeg 把原音频封装为 AAC |
| `verify_v05.py` | 校验封装、全段解码、音轨相关性与关键帧像素 |
| `opening_rough.py`、`order_swap_rough.py`、`rank_rough.py`、`s4_interlude.py`、`ending_rough.py` | 第 01–11 节各段的粗剪场景 |
| `render_*.py`、`verify_*.py` | 各段的渲染与校验入口 |
| `requirements-macos-arm64.txt` | 本机依赖快照（Manim Community 0.20.1） |

## 渲染

```bash
.venv/bin/python animations/render_v05.py
```

成品写到 `animations/output/`，该目录被 `.gitignore` 排除，不随仓库分发。

**前提**：Manim Community + Cairo/Pango + FFmpeg + TeX Live，以及**本地已审核的音频缓存** `voiceover/output/sample_v05/a8a3ceed51028bab/`（含 `audio.mp3` 与 `timeline.json`）。

音频是付费合成产物，未随仓库分发。因此单独 clone 本仓库**无法直接重渲成片**；缺缓存或指纹不符时脚本会直接报错退出，不会自动重新合成。

## 画面约定

- 点阵：列 = 输入位置，行 = 输出值；行从上往下数，列从左往右数
- **颜色只表示点的身份，不表示数值**：第 $i$ 列的四个点统一取输入线颜色 `#007F82`、`#D54B3D`、`#9167B0`、`#B98000`
- 蓝线删上行、粉线删左列，对应算式里的两个减项；用方向加文字同时区分，不只靠颜色
- 薄荷绿 `+1` 补回被重复扣除的那一个，金色留给右下点数
- 第 09 节的样片把 $w=3124,\ p=q=2$ 的秩计数做成逐段推导，末帧落到一般式 $F_{a,b}(w)=n-p-q+R_w(p,q)$

## 样片分段（60.264 秒，15 fps）

| 时间（秒） | 内容 |
|---|---|
| 0.00–9.11 | 列权重 $a$ 在上、行权重 $b$ 在左，与格子的行列编号分开 |
| 9.11–25.12 | 值为一的列与行交于右下；金点贡献 $1\times1$，紫点贡献 $1\times0$ |
| 25.12–38.48 | 四个点随“三、一、二、四”依次圈出；$q=2$ 竖分界、$p=2$ 横分界固定 |
| 38.48–51.78 | 约 40.0 秒遮上方、43.7 秒遮左侧；左上珊瑚点出现两道划线，约 50.6 秒只撤掉第二道 |
| 52.68–结尾 | 回到黄色右下与绿色左上，先数 $1=4-2-2+1$，再读新的 $+1$ |

## 技术来源与致谢

`sample/` 的两张参考图只用于观察构图，片中没有使用其图像、角色或标识（`sample/` 未随仓库分发）。

画面实现参考了社区仓库 `adithya-s-k/manim_skill` 的两个 skill（固定提交 `cef04501`），只读对照，未安装或运行其脚本：

- [manim-composer：视觉分镜](https://github.com/adithya-s-k/manim_skill/blob/cef045011722d285692e3381d12d4d637da56e18/skills/manim-composer/references/visual-techniques.md)。取逐项揭示与局部放大，舍去与本段无关的相机运动。
- [manimce-best-practices：对象变换](https://github.com/adithya-s-k/manim_skill/blob/cef045011722d285692e3381d12d4d637da56e18/skills/manimce-best-practices/rules/transform-animations.md)。`TransformFromCopy` 从原点阵引出减项，`ReplacementTransform` 把两个 $-2$ 分别变成 $-p$ 和 $-q$；沿用 Manim Community/Cairo，未改装 ManimGL。

字体方面，中文标签默认用 `Hiragino Sans GB` 常规体，另做过 `Songti SC` 粗体试片（LaTeX、字号、镜头与时间轴不变，仅换字体）；正式版字体尚未定稿。

## 环境与重建

实测环境为 Apple Silicon + macOS 26.5：Homebrew CPython 3.14.6、Cairo 1.18.4、Pango 1.58.0、FFmpeg/ffprobe 8.1.2、TeX Live 2023，Manim Community 0.20.1；中文用系统 `Songti SC` 与 `Hiragino Sans GB`。

同配置新机器先在仓库根目录准备系统工具与 Xcode 命令行工具，再执行（首次安装从 Python 包索引下载，不涉及 TTS）：

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install pkgconf==3.0.7.post0
export PKG_CONFIG="$PWD/.venv/lib/python3.14/site-packages/pkgconf/.bin/pkgconf"
export PKG_CONFIG_PATH="$(brew --prefix)/lib/pkgconfig:$(brew --prefix)/share/pkgconfig:$(brew --repository)/Library/Homebrew/os/mac/pkgconfig/$(sw_vers -productVersion | cut -d. -f1)"
.venv/bin/python -m pip install -r animations/requirements-macos-arm64.txt
.venv/bin/python -m pip check
.venv/bin/python animations/render_v05.py
```

新 checkout 上须单独恢复原音频缓存；虚拟环境、音频与成片 MP4 均不在 Git 中。其他平台未做交叉验证，需自行调整依赖。
