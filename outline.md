# 标题: 给中学生的代数组合入门科普——排序不等式的加细

## 0 注意
这是介绍代数组合的入门视频，针对关键的概念必须慢下来，把概念的定义讲清楚是非常重要的。

我希望能够让概念的引入是自然的，不能为了逻辑自洽而牺牲直观动机。

除去形式的定义，介绍例子以及用图表去进行可视化是视频制作的核心。

## 1 介绍

### 1.1 排序不等式回顾
在中学数学中，排序不等式说的是对于两组有序数组$a_i$和$b_i$,
有 顺序和 $\ge$ 乱序和 $\ge$ 逆序和
使用数学语言，定义$[n] = \{1,2,\dots,n\}$
用 $S_n$ 表示 $[n]$ 的所有排列组成的集合，即
$$S_n = \{w:[n]\rightarrow[n]\mid w\text{ 是双射}\}.$$
这些排列也构成了对称群，但本视频先把它们看成一个集合。
对于排列$w\in S_n$，定义配对和
$$F_{a,b}(w)=\sum_{i=1}^n a_i b_{w(i)}.$$
下标 $a,b$ 提醒我们：配对和既依赖排列，也依赖所选的两组数组。
全文采用列置换矩阵约定：
$$
P_w=\sum_{i=1}^n E_{w(i),i},\qquad
P_we_i=e_{w(i)},\qquad (uv)(i)=u(v(i)).
$$
因此 $P_{uv}=P_uP_v$，且将 $a,b$ 视为列向量时，
$$
F_{a,b}(w)=b^{\mathsf T}P_wa.
$$
点阵的列表示输入位置，行表示输出值；行从上往下数，列从左往右数。双轨连线仍是上轨 $i$ 连到下轨 $w(i)$。
有
$$\sum a_ib_i \ge \sum a_ib_{w(i)}\ge \sum a_ib_{n+1-i}$$

核心问题：对于不同的排列 $w$，乱序和 $F_{a,b}(w)$ 之间能否互相比较？

形式上讲，怎样的排列$u$和$v$, 满足对任意有序数组
$a_1\le a_2\le \dots\le a_n$和
$b_1\le b_2\le \dots\le b_n$, 都有$F_{a,b}(u) \ge F_{a,b}(v)$?

### 1.2 排列(置换)的表示
对于排列$w$, $w$的one line notation表示是 $$w(1) w(2) ... w(n)$$

假设 $w$ 交换i, j, 且保持其他元素不变，我们称这个置换是一个对换，
用$(i\  j)$表示。


### 1.3 例子: n=3


这样我们就可以写出 $S_3$ 的元素了。
$S_3 = \{123, 132, 213, 231, 312, 321 \}$
除了one line notation, 我们还可以用连线去表示一个排列。
(双轨连线模型)
123: 
1 2 3
| | |
1 2 3
321: 有三对线相交，对应三个逆序对；画图时将三线共点稍微错开。对换表示交换两个位置的搭档，不一定只增加一个逆序对。

排序不等式告诉我们，$F_{a,b}(123) \ge F_{a,b}(w) \ge F_{a,b}(321)$

但排列 $u = 132$, $v = 213$是不可比的! 
沿用开场三张券，固定 $b=(0.1,0.2,0.3)$。价格 $a=(10,20,40)$ 时，$15=F_{a,b}(u)<F_{a,b}(v)=16$ 元。
只把第二件商品从 20 元改成 30 元，两排仍各自有序，这时 $18=F_{a,b}(u)>F_{a,b}(v)=17$ 元。

## 2 概念引入：偏序集与Bruhat order

由于存在不可比的元素，这很自然地引申出偏序集的概念。

### 2.1 偏序集的概念与性质
一个**偏序集** $(P, \le)$是一个有序结构$\le$的集合，满足如下条件：
(1)自反性   $x\le x$
(2)反对称性 $x\le y, y\le x\Rightarrow x = y$
(3)传递性。 $x\le y, y\le z \Rightarrow x\le z$

例子：$\mathbb{N}$, $\mathbb{R}$(全序集)
包含关系$\subset$, 整除关系$\mid $

称 x, y 可比，如果 $x\le y \ or \ y\le x$
否则称 x, y 不可比

称 $x<y$, 如果$x\le y$且$x\ne y$.

$(P, \le)$的**Hasse diagram**: 
我们用点表示$P$的元素，如果$x< y$且不存在$z\in P$使
$x< z< y$ (即 y **覆盖** x), 则我们把y画在x上方，且连一条边。
这样画出的图表称作 $(P,\le)$ 的**Hasse diagram**.

(此处可以放一些偏序集的Hasse diagram例子，比如Bool lattice的Hasse diagram是一个"立方体")

可以看出，若$x\le y$, 那么 y 一定在 x 的"上方"。(反之不一定成立)

**最大元**与**最小元**
x被称为最大元，如果$\forall y\in P$, 有$x\ge y$
x被称为最小元，如果$\forall y\in P$, 有$x\le y$

**极大元(maximal)**与**极小元(maximal)** (本节下面三个概念可能跳过，相对technical)
x被称为极大元，如果不存在$y\in P$,使$x\le y $
x被称为极大元，如果不存在$y\in P$,使$x\ge y $

注意区分**最大**与**极大**的概念区别


**分次偏序集**

称 $P,\le$ 是分次的，如果存在**秩函数** $\rho: P\rightarrow \mathbb{N}$, 满足如下性质：
(1)如果$ x<y\in P $ , 则$\rho(x) < \rho(y) $
(2)如果y 覆盖 x, 则 $\rho(y) = \rho(x)+1$

**由一些关系生成的偏序** 
假设 $R$ 是一个二元关系(未必是偏序)，使得不存在非平凡的圈: 不存在x_1,\dots,x_n互不相同, 使
$$x_1 R x_2, x_2 R x_3,\dots, x_{n-1} R x_n, x_n R x_1$$
定义$x\le y$ 当且仅当: $y=x$ 或 
存在一条链$x=x_0 ,x_1,\dots, x_{n-1} ,x_n = y$, 使得 $x_{i-1} R x_i $ 对任意$ 1\le i \le n$成立。
我们称此偏序 $\le$ 由关系 $R$ 生成。

例如：对于(局部)有限偏序集$(P,\le)$，一个偏序由它的覆盖关系(Hasse diagram中的边)生成。

### 2.2 问题的转化/翻译：研究偏序集的结构

我们在 $S_n$ 上定义偏序 $\le_F$ 如下：
定义 $u\le_F v$ 当且仅当:
对任意有序数组 $a_1\le a_2\le \dots\le a_n$和
$b_1\le b_2\le \dots\le b_n$, 都有$F_{a,b}(u) \ge F_{a,b}(v)$
自反性与传递性直接成立；反对称性可在第 3 节用左上矩形计数还原点阵得到。因此 $(S_n,\le_F)$ 是偏序集。
排序不等式等价于$1\ 2\dots n$是最小元，$n\ n-1 \dots 1$是最大元.
接下来我们的目标变为研究偏序 $\le_F$ 的结构。

(这里画出 n = 2, 3的Hasse diagram)

### 2.3 "显然"的关系：乘以对换/连线的交叉

若 $w'=w t$, 其中 $t=(i\ j)$是一个对换，满足$i<j$，且
$w(i)<w(j)$, 
则$$
\begin{aligned}
    F_{a,b}(w)-F_{a,b}(w') &= a_ib_{w(i)} + a_jb_{w(j)} - a_ib_{w(j)} - a_jb_{w(i)} \\&= (a_i - a_j)(b_{w(i)}-b_{w(j)})\\
    &\ge 0 
\end{aligned}
    $$

(这里我们可以再画一下双轨连线图: 如 w = 3124, t = 24, w' = 3421
画出来w'在w基础上进行了一步交叉)

从而必有 $w\le_F w'$。
直观上讲，$w'$的"交点"比$w$更多，我们可以用**长度**来刻画"交点"的数量。

定义 $I_R(w) = \{(i\ j)\mid i<j, w(i)> w(j)\}$是逆序对构成的集合(right inversion set),
$w$ 的长度 $\ell(w) = |I_R(w)|$为 $w$ 的逆序对的个数。

引理: $\ell(w')> \ell(w) $
具体地，
$$
\ell(w')-\ell(w)
=1+2\#\{k:i<k<j,\ w(i)<w(k)<w(j)\}>0.
$$
旧的逆序对不一定全部保留，例如本例中的 $(1,2)$ 会消失。

(这里我们带着读者算一遍 w 和 w' 的inversion set 和 长度, 根据刚才
的例子 w = 3124, t = 24, w' = 3421)

于是关系 $w\le_F w'$ 也可以理解为"长度增加的交叉"。



### 2.4 Bruhat 序 简介

受此启发，我们定义 $u\le_{\mathrm{Br}}v$ 当且仅当存在一条链 $u=w_0,w_1,\dots,w_m=v$，使得 $w_i=w_{i-1}t_i$（$t_i$ 是对换）且 $\ell(w_i)>\ell(w_{i-1})$。
换句话说，偏序 $\le_{\mathrm{Br}}$ 由第 2.3 节中"长度增加的交叉"生成。
我们称此偏序 $\le_{\mathrm{Br}}$ 是 $S_n$ 的 **强 Bruhat 序**，下文简称 Bruhat 序。

由定义可以看出，若 $u<_{\mathrm{Br}}v$，则 $\ell(u)<\ell(v)$。
实际上，$(S_n,\le_{\mathrm{Br}})$ 是分次偏序集，秩函数取为长度 $\ell$。

此外Bruhat 序 也有一种更直接的定义, 我们略去两种定义等价性的证明。

**Rank matrix 刻画** 
采用列置换矩阵，记左上角前 $p$ 行、前 $q$ 列子矩阵的秩为
$$
R_w(p,q)=\operatorname{rank}P_w[1:p,1:q]
=\#\{i\le q:w(i)\le p\}
=|[p]\cap w([q])|.
$$
这里 $p$ 始终是行（输出值）的阈值，$q$ 始终是列（输入位置）的阈值；由于每行每列至多一个非零元，秩就是左上矩形的点数。
   $$u\le_{\mathrm{Br}}v
   \iff
   R_u(p,q)\ge R_v(p,q)\quad(\forall p,q),
   $$
   等价地，
   $$
   u\le_{\mathrm{Br}}v
   \iff
   u[k]\le v[k]\quad(\forall k),
   $$
   这里 $u[k]=\{u(1),\dots,u(k)\}$ 按递增顺序排列，$\le$ 表示逐元素比较。

(这里我们可以算出刚才的例子w和w'的rank matrix, 给观众一些直观感受)

## 3 核心定理

定理：$\le_F$ 和 $\le_{\mathrm{Br}}$ 是 $S_n$ 上的同一个偏序，
$u\le_{\mathrm{Br}}v\iff u\le_F v$。
换句话说，$u\le_{\mathrm{Br}}v$ 当且仅当对任意非降数组 $a,b$，都有排序不等式 $F_{a,b}(u)\ge F_{a,b}(v)$ 成立。

证明：
(1)若 $u\le_{\mathrm{Br}}v$，不妨设$u\ne v$,
则存在一条链$
u=w_0, w_1,\dots, w_m = v$, 使得
$w_i = w_{i-1}t_i$ 且 $\ell(w_{i-1})< \ell(w_{i})$.
根据 2.3 的讨论，$w_{i-1}\le_F w_i$，
从而由传递性有 $u\le_F v$。

(2)若 $u\le_F v$,

固定 $p,q\in\{1,\dots,n\}$。取特殊的非降 $0$-$1$ 序列
$$
a_i=
\begin{cases}
0,& i\le q,\\
1,& i>q,
\end{cases}
\qquad
b_j=
\begin{cases}
0,& j\le p,\\
1,& j>p.
\end{cases}
$$
显然 $a_1\le\cdots\le a_n$，$b_1\le\cdots\le b_n$。

对任意 $w\in S_n$，
$$
F_{a,b}(w)=\sum_{i=1}^n a_i b_{w(i)}
=\#\{i>q: w(i)>p\}.
$$

这个计数可以直接用 rank matrix 表示。因为值大于 $p$ 的总数为 $n-p$，所以
$$
\begin{aligned}
F_{a,b}(w)
&=\#\{i>q:w(i)>p\}\\
&=(n-p)-\#\{i\le q:w(i)>p\}\\
&=(n-p)-\bigl(q-R_w(p,q)\bigr)\\
&=n-p-q+R_w(p,q).
\end{aligned}
$$

由条件 $F_{a,b}(u)\ge F_{a,b}(v)$，得到
$$
\#\{i>q:v(i)>p\}
\le
\#\{i>q:u(i)>p\}.
$$

因此
$$
R_v(p,q)\le R_u(p,q).
$$

由 rank matrix 刻画，$u\le_{\mathrm{Br}}v$。
## 4 总结




