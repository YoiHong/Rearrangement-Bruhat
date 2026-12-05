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

音频缓存是付费合成产物，未随仓库分发。因此单独 clone 本仓库**无法直接重渲成片**；缺缓存或指纹不符时脚本会直接报错退出，不会自动重新合成。

## 校验

```bash
.venv/bin/python animations/verify_v05.py animations/output/V05-review-480p15.mp4
python3 static/verify_math.py
python3 -m unittest discover -s voiceover -v
```

## 画面约定

- 点阵：列 = 输入位置，行 = 输出值；行从上往下数，列从左往右数
- 颜色只表示点的身份，不表示数值大小：蓝线删上行、粉线删左列、薄荷绿 `+1` 补回重复扣除、金色留给右下点数
- 第 09 节的一分钟样片把 $w=3124,\ p=q=2$ 的秩计数做成逐段推导，末帧落到一般式 $F_{a,b}(w)=n-p-q+R_w(p,q)$

## 环境

实测环境为 Apple Silicon + macOS：CPython 3.14、Cairo 1.18、Pango 1.58、FFmpeg 8.1、TeX Live 2023，中文用系统 `Songti SC` 与 `Hiragino Sans GB`。

依赖完整快照见 `requirements-macos-arm64.txt`。本仓库只在上述环境验证过，其他平台需要自行调整，未做交叉验证。
