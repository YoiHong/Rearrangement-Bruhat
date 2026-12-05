# 排序不等式与强 Bruhat 序

> 从中学的排序不等式出发，走到对称群 \(S_n\) 上的强 Bruhat 序 —— 一个面向高中生与数学爱好者的代数组合科普视频。

[![V05：用零和一数点](assets/v05-dot-matrix.png)](https://www.bilibili.com/video/BV1C11uzaENk/)

📺 **视频**：[BV1C11uzaENk](https://www.bilibili.com/video/BV1C11uzaENk/) · 11 节 · 约 12 分钟 · 2026-11-28 发布
📄 **讲义**：[Rearrangement_ineq.md](Rearrangement_ineq.md)（完整定理与证明）

## 这是什么

中学的排序不等式说：两组有序数组配起来，**顺序和 ≥ 乱序和 ≥ 逆序和**。它只告诉你谁最大、谁最小。
本视频问的是中间那一层：两个乱序和，能不能**不看具体数字**就分出高下？

答案是能，而且这个分法恰好是对称群 \(S_n\) 上的**强 Bruhat 序**。视频把这条线索画了出来：双轨连线、点阵、Hasse 图，以及用 0-1 数组"数点"的秩矩阵判据。

面向第一次接触偏序集与对称群的观众，节奏刻意放慢，概念先讲清、再讲证明。
如果你已经熟悉偏序集，可以只看下面第 07–10 节，那是核心证明的可视化部分。

## 视频

| 节 | 标题 | 节 | 标题 |
|---|---|---|---|
| 01 | 三张优惠券 | 07 | 这张图会不会漏掉什么？ |
| 02 | 给配法起个名字 | 08 | 把连线放进方格 |
| 03 | 线没动，赢家换了 | 09 | 用零和一数点 |
| 04 | 有些配法不可比 | 10 | 从一个矩形到所有矩形 |
| 05 | 只换两条线 | 11 | 回到那两张券图 |
| 06 | 给排列分层 | | |

## 数学内容

设 \(a_1\le\cdots\le a_n\)，\(b_1\le\cdots\le b_n\)，对 \(w\in S_n\) 定义配对和

\[
S(w)=\sum_{i=1}^n a_i b_{w(i)}=b^{\mathsf T}P_w a ,
\]

其中 \(P_w=\sum_i E_{w(i),i}\) 是列置换矩阵。**核心定理**：对 \(u,v\in S_n\)，以下两条等价——

1. \(u\le v\) 在强 Bruhat 序下；
2. 对**任意**非降数组 \(a,b\)，都有 \(S(u) \ge S(v)\)。

一个具体例子：\(n=3\) 时 \(132\) 与 \(213\) **不可比**。取价格 \(a=(10,20,40)\)、\(b=(0.1,0.2,0.3)\)，\(213\) 给出的和更大（\(16>15\)）；只把第二件商品从 20 元改成 30 元，两排仍各自有序，赢家就换成了 \(132\)（\(18>17\)）。同一对数，谁赢取决于具体的 \(a,b\) —— 这就是"不可比"。

证明走两条互逆的路：

- **⇒** 沿"长度增加的换位"链逐级走。一步之差是
  \[
  S(w)-S(w')=(a_j-a_i)\bigl(b_{w(j)}-b_{w(i)}\bigr)\ge 0,
  \]
  于是每上一级，\(S\) 不增。
- **⇐** 只取 0-1 数组 \(a=(0,\dots,0,1,\dots,1)\)、\(b=(0,\dots,0,1,\dots,1)\)，此时
  \[
  S(w)=n-p-q+R_w(p,q),\qquad R_w(p,q)=\#\{i\le q:w(i)\le p\},
  \]
  于是"对所有非降 \(a,b\) 成立"退化为秩矩阵判据 \(R_u(p,q)\ge R_v(p,q)\ (\forall p,q)\)，这正是 Bruhat 序的经典刻画。

秩矩阵判据、"每个约化词含子词"等刻画均为经典结果（Vince, *The rearrangement inequality and the permutahedron*, 1990；Björner–Brenti, *Combinatorics of Coxeter Groups*）。
**本仓库做的是可视化与讲解，不宣称这些定理为原创。**

## 仓库结构

| 路径 | 内容 |
|---|---|
| `Rearrangement_ineq.md` | 核心定理与完整证明（LaTeX 讲义） |
| `outline.md` | 内容大纲与设计取舍 |
| `narration-v2.md` | 11 节旁白定稿 |
| `static/` | 七页静态分镜：LaTeX 源码 + 数学核验 + 渲染脚本 |
| `animations/` | Manim 场景、渲染与画面校验脚本 |
| `voiceover/` | 配音管线：TTS 客户端、字幕与时间线对齐、离线测试 |
| `assets/` | 成品图（七页静态分镜 PDF） |

## 复现

```bash
python3 static/verify_math.py                 # 穷举核对小阶 Bruhat 序、秩判据与正文例子（纯 Python）
bash    static/render.sh                      # 生成七页 PDF 与 PNG；需要 XeLaTeX 与 Poppler
python3 -m unittest discover -s voiceover -v  # 40 个离线测试；不调用任何 API
```

动画渲染需要 Manim Community 与本地已审核的音频缓存，**音频未随仓库分发**（见 `animations/README.md`）。
因此单独 clone 无法直接重渲成片；静态分镜与数学核验可以完整复现。

## 制作

| 环节 | 负责人 |
|---|---|
| 文案 / 策划 / 数学内容 | Rick（[@YoiHong](https://github.com/YoiHong)） |
| Manim 渲染 | GPT 6.2 Astra |
| 配音 | MiniMax（TTS） |
| 配乐 | GPT 6.2 Astra |

**关于 AI**：画面代码、配音合成与配乐由 AI 工具生成；数学内容、讲稿结构与最终审定由作者完成。
这里把各环节的归属写清楚，是想让"AI 辅助"这件事可核查，而不是含混带过。

## 后续

- 本系列下一步：**Bruhat decomposition**、**Schubert cell**、**Schubert variety** —— 把 \(S_n\) 上的 Bruhat 序推到 \(G/P\)。
- 另一条线：代数数论的小问题（中心二项式系数的整除性、分圆多项式的分解）。

## 许可

- 代码（`static/`、`animations/`、`voiceover/` 中的脚本）：MIT
- 讲义、旁白与图（`*.md`、`assets/`）：CC BY 4.0
- 视频本身以 B 站发布页为准，转载或二次使用请联系作者。
