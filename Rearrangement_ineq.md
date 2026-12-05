# 排序不等式的 Bruhat 加细

设
\[
a_1\le a_2\le\cdots\le a_n,\qquad b_1\le b_2\le\cdots\le b_n.
\]
对每个排列 \(w\in S_n\)，定义
\[
S(w)=\sum_{i=1}^n a_i b_{w(i)}.
\]
本文采用列置换矩阵与通常的函数复合约定：
\[
P_w=\sum_{i=1}^n E_{w(i),i},\qquad
P_we_i=e_{w(i)},\qquad
(uv)(i)=u(v(i)),\qquad P_{uv}=P_uP_v.
\]
将 \(a,b\) 视为列向量，则 \(S(w)=b^{\mathsf T}P_wa\)。点阵的行对应输出值，列对应输入位置；行从上往下数，列从左往右数。全文用大写 \(R_w(p,q)\) 表示前 \(p\) 行、前 \(q\) 列的秩计数。
我们要证明：

\[
\boxed{
\tau\le \sigma\ \text{在 Bruhat order 下}
\quad\Longrightarrow\quad
S(\sigma)\le S(\tau).
}
\]

并且逆命题也成立：

\[
\boxed{
\text{若对任意非降序列 }a,b\text{ 都有 }S(\sigma)\le S(\tau),
\text{ 则 }\tau\le\sigma.
}
\]

---

## 0. 用到的 Bruhat order 刻画

根据 `AC_sol1.md` 中 Problem 1 和 Problem 2 的结果，\(S_n\) 上的强 Bruhat order 有三个等价的刻画（这里只引用，不重复证明）：

1. **生成关系刻画**  
   \(u\le w\) 当且仅当 \(w\) 可由 \(u\) 通过一系列长度增加的 transposition 得到；也就是说，Bruhat order 由关系 \(w< w t\) 生成，其中 \(t=(i\ j)\)，\(i<j\)，且 \(w(i)<w(j)\)。这里的关系不一定是 Hasse 图中的覆盖关系；若要成为覆盖，还须满足 \(\ell(wt)=\ell(w)+1\)。这是 Problem 1 中证明的基础。

2. **Rank matrix 刻画**（Problem 1）  
   \[
   u\le w
   \iff
   R_u(p,q)\ge R_w(p,q)\quad(\forall p,q),
   \]
   其中
   \[
   R_x(p,q)=\operatorname{rank}P_x[1:p,1:q]
   =\#\{t\le q:x(t)\le p\}
   =|[p]\cap x([q])|.
   \]
   因为每行每列至多有一个非零元，该子矩阵的秩等于其中的点数。
   等价地，
   \[
   u\le w
   \iff
   u[k]\le w[k]\quad(\forall k),
   \]
   这里 \(u[k]=\{u(1),\dots,u(k)\}\) 按递增顺序排列，\(\le\) 表示逐元素比较。

3. **Subword 刻画**（Problem 2）  
   \[
   u\le w
   \iff
   \text{每个 }w\text{ 的约化词都包含 }u\text{ 的某个约化词作为子词}.
   \]

下面主要使用第 1 条（生成关系）证明正命题，使用第 2 条（rank 刻画）证明逆命题。第 3 条在主证明中不会用到，但能给出 Bruhat order 的另一种组合解释。

---

## 1. 正命题：\(\tau\le\sigma\Rightarrow S(\sigma)\le S(\tau)\)

回忆 Bruhat order 的生成关系：若 \(w'=w t\)，其中 \(t=(i\ j)\)，\(i<j\)，且
\[
w(i)<w(j),
\]
则交换位置 \(i,j\) 后长度增加，因此
\[
w<w'.
\]
也就是说，Bruhat order 中每往上走一步，都是把一对“顺序”的值 \(w(i)<w(j)\) 交换成“逆序”。

现在比较这一步对 \(S\) 的影响。设 \(w'=w t\)，则
\[
w'(i)=w(j),\qquad w'(j)=w(i).
\]
于是
\[
\begin{aligned}
S(w)-S(w')
&=\bigl(a_i b_{w(i)}+a_j b_{w(j)}\bigr)
-\bigl(a_i b_{w(j)}+a_j b_{w(i)}\bigr)\\
&=(a_j-a_i)\bigl(b_{w(j)}-b_{w(i)}\bigr).
\end{aligned}
\]
因为 \(i<j\)，且 \(a_1\le\cdots\le a_n\)，所以
\[
a_j-a_i\ge 0.
\]
又因为 \(w(i)<w(j)\)，且 \(b_1\le\cdots\le b_n\)，所以
\[
b_{w(j)}-b_{w(i)}\ge 0.
\]
因此
\[
S(w)-S(w')\ge 0,
\]
即
\[
S(w')\le S(w).
\]
也就是说，在 Bruhat order 中每往上走一步，\(S\) 不增。

若 \(\tau\le\sigma\)，则存在一条 Bruhat 链
\[
\tau=w_0<w_1<\cdots<w_m=\sigma.
\]
沿链逐步应用上述结论：
\[
S(\sigma)=S(w_m)\le S(w_{m-1})\le\cdots\le S(w_0)=S(\tau).
\]
因此
\[
\boxed{S(\sigma)\le S(\tau).}
\]

---

## 2. 逆命题：若对所有非降 \(a,b\) 有 \(S(\sigma)\le S(\tau)\)，则 \(\tau\le\sigma\)

固定 \(p,q\in\{1,\dots,n\}\)。取特殊的非降 \(0\)-\(1\) 序列
\[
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
\]
显然 \(a_1\le\cdots\le a_n\)，\(b_1\le\cdots\le b_n\)。

对任意 \(w\in S_n\)，
\[
S(w)=\sum_{i=1}^n a_i b_{w(i)}
=\#\{i>q: w(i)>p\}.
\]
由假设 \(S(\sigma)\le S(\tau)\)，得到
\[
\#\{i>q:\sigma(i)>p\}
\le
\#\{i>q:\tau(i)>p\}.
\]
事实上，这个计数就是点阵右下矩形的点数，可以直接用 rank matrix 表示。因为值大于 \(p\) 的总数为 \(n-p\)，所以
\[
\begin{aligned}
S(w)
&=\#\{i>q:w(i)>p\}\\
&=(n-p)-\#\{i\le q:w(i)>p\}\\
&=(n-p)-\bigl(q-R_w(p,q)\bigr)\\
&=n-p-q+R_w(p,q).
\end{aligned}
\]
因此 \(S(\sigma)\le S(\tau)\) 立即给出
\[
R_\sigma(p,q)\le R_\tau(p,q).
\]
即
\[
R_\tau(p,q)\ge R_\sigma(p,q)
\qquad(\forall p,q).
\]
由第 0 节中的 rank matrix 刻画，这等价于
\[
\tau\le\sigma.
\]
逆命题证毕。

### 2.1 行列索引的非对称核对

以 \(w=3124\)、\(p=1,q=2\) 为例。前一行、前两列里有一个点，即第 \(2\) 列、第 \(w(2)=1\) 行的点，因此
\[
R_w(1,2)=\#\{i\le2:w(i)\le1\}=1.
\]
对应的阶跃数组为 \(a=(0,0,1,1)\)、\(b=(0,1,1,1)\)，于是
\[
S(w)=2=4-1-2+R_w(1,2).
\]
这里选 \(p\ne q\) 是为了检查行列阈值；只检查 \(p=q\) 无法发现转置错误。

---

## 3. 有限 Coxeter 群上的单调性

正向的单调性可以推广到任意有限 Coxeter 群，但逆命题不成立。

设 \((W,S)\) 是有限 Coxeter 系统，\(T=\{wsw^{-1}:w\in W,\ s\in S\}\) 为反射集。本文采用如下定义：**强 Bruhat 序**是由 \(w<wt\)（\(t\in T\) 且 \(\ell(wt)>\ell(w)\)）生成的偏序，其中 \(\ell\) 是关于 \(S\) 的字长。这些生成关系不一定是覆盖关系；不同的等长元素必不可比。

设 \(\Phi\) 为根系统，\(\Delta\) 为单根集，\(V\) 为反射表示空间，\(\langle\cdot,\cdot\rangle\) 为 \(W\)-不变内积。令
\[
C=\{x\in V:\langle x,\alpha^\vee\rangle\ge 0,\ \forall \alpha\in\Delta\}
\]
为基本闭室（fundamental closed chamber）。取 \(\lambda,\mu\in C\)，对 \(w\in W\) 定义
\[
F(w)=\langle\lambda,w\mu\rangle.
\]
则有与排序不等式平行的单调性：
\[
\boxed{
\tau\le\sigma
\quad\Longrightarrow\quad
F(\sigma)\le F(\tau).
}
\]
证明思路如下。若 \(w<w'\) 是 Bruhat 覆盖，则可写
\[
w'=w t_\alpha,
\]
其中 \(t_\alpha\) 是对应正根 \(\alpha\) 的反射，且 \(w(\alpha)>0\)。于是
\[
\begin{aligned}
F(w')-F(w)
&=\langle\lambda,w t_\alpha\mu\rangle-\langle\lambda,w\mu\rangle\\
&=-\langle\mu,\alpha^\vee\rangle\langle\lambda,w\alpha\rangle.
\end{aligned}
\]
因为 \(\mu\in C\)，\(\langle\mu,\alpha^\vee\rangle\ge 0\)；又因为 \(w(\alpha)>0\) 且 \(\lambda\in C\)，所以 \(\langle\lambda,w\alpha\rangle\ge 0\)。因此
\[
F(w')-F(w)\le 0,
\]
即 \(F(w')\le F(w)\)。沿 Bruhat 链累加，即得 \(\tau\le\sigma\Rightarrow F(\sigma)\le F(\tau)\)。

当 \(W=S_n\)（即 \(A_{n-1}\) 型）时，取
\[
\lambda=-a=(-a_1,\dots,-a_n),\qquad
\mu=-b=(-b_1,\dots,-b_n),
\]
在标准单根 \(\alpha_i=e_i-e_{i+1}\) 的约定下，\(-a,-b\) 均在基本闭室中，且列置换矩阵作用给出
\[
F(w)=\sum_i a_i b_{w^{-1}(i)}=S(w^{-1}).
\]
由于取逆保持 Bruhat order，这与经典排序不等式的 Bruhat 加细等价。
若希望直接得到 \(S(w)\)，也可以在上式中交换 \(\lambda,\mu\)，取 \(\lambda=-b,\mu=-a\)，此时 \(F(w)=b^{\mathsf T}P_wa=S(w)\)。

### 3.1 逆命题的反例：\(B_4\) 型

令 \(W(B_4)\) 为 \(\mathbb R^4\) 上的带符号置换群。简单反射 \(s_i\)（\(i=1,2,3\)）交换第 \(i,i+1\) 个坐标，\(s_4\) 将第四个坐标变号。Coxeter 图是一条链，三条边依次标为 \(3,3,4\)；不相邻的生成元交换。基本闭室为
\[
C=\{x\in\mathbb R^4:x_1\ge x_2\ge x_3\ge x_4\ge 0\}.
\]
取
\[
\tau(y)=(-y_4,y_3,y_2,y_1),\qquad
\sigma(y)=(-y_1,y_2,y_3,y_4).
\]
对任意 \(x,y\in C\)，令 \(F(w)=\langle x,wy\rangle\)，则
\[
F(\tau)-F(\sigma)
=(x_1+x_4)(y_1-y_4)-(x_2-x_3)(y_2-y_3)\ge 0,
\]
因为 \(x_1+x_4\ge x_2-x_3\ge 0\)，且 \(y_1-y_4\ge y_2-y_3\ge 0\)。

然而，\(\ell(\tau)=\ell(\sigma)=7\)：

- \(\tau=s_1s_2s_1s_3s_2s_1s_4\)，乘积从右向左作用。忽略符号后，\(\tau\) 将四个坐标的顺序完全反转，因此至少需要 \(\binom{4}{2}=6\) 次相邻交换；此外还需至少一次变号。
- \(\sigma=s_1s_2s_3s_4s_3s_2s_1\)。只有 \(s_4\) 能变号，因此第一个输入坐标必须先移动到第四个位置，变号后再回到第一个位置。这至少需要六次相邻交换和一次变号。

两个元素不同且等长，故在强 Bruhat 序中不可比。即使对所有 \(x,y\in C\) 都有 \(F(\sigma)\le F(\tau)\)，也不能推出 \(\tau\le\sigma\)。

### 3.2 正确的推广：极大抛物双陪集矩阵

对每个 \(s\in S\)，记 \(P_s=\langle S\setminus\{s\}\rangle\)。定义矩阵的条目为
\[
D_{s,t}(w)=P_s w P_t \qquad(s,t\in S).
\]
每个双陪集都有唯一最短代表元；在同一个双陪集空间 \(P_s\backslash W/P_t\) 中，按最短代表元的强 Bruhat 序比较条目。则
\[
\boxed{
u\le_{\mathrm{Br}} v
\quad\Longleftrightarrow\quad
D_{s,t}(u)\le_{\mathrm{Br}} D_{s,t}(v)
\quad\text{对所有 }s,t\in S.
}
\]

**证明。** Deodhar 的投影判据表明，\(u\le_{\mathrm{Br}}v\) 当且仅当对每个 \(t\)，\(uP_t\) 的最短代表元不大于 \(vP_t\) 的最短代表元。固定 \(t\)，再对这两个代表元应用左侧版本的判据（由取逆得到）。先取右陪集的最短代表元，再取其左陪集的最短代表元，所得正是 \(P_s w P_t\) 的最短代表元。因此这两次投影给出上面的充要条件。

**为何在 \(A\) 型只需数值？** 对 \(S_n\)，记 \([p]=\{1,\dots,p\}\)。\(P_p\) 保持 \([p]\) 和它的补集（此处 \(P_p\) 是抛物子群，区别于列置换矩阵 \(P_w\)）。双陪集 \(P_p w P_q\) 由 \([q]\) 中有多少元素被 \(w\) 送到 \([p]\) 完全决定，即由 \(R_w(p,q)=|[p]\cap w([q])|\) 决定：两个输入块到两个输出块的四个计数，只要知道其中一个，就能由块的大小算出其余三个。固定 \(p,q\) 时，这些双陪集构成一条链，Bruhat 序与 \(R_w(p,q)\) 的数值顺序相反。因此通常的秩矩阵就是双陪集矩阵在 \(A\) 型的数值编码。

**反例中丢失了什么？** 取 \(\omega_2=e_1+e_2\)，其稳定子是 \(P_2=\langle s_1,s_3,s_4\rangle\)。双陪集 \(P_2 w P_2\) 对应 \(w\omega_2\) 的 \(P_2\)-轨道。上例中，\(\tau\omega_2=e_3+e_4\)，而 \(\sigma\omega_2=-e_1+e_2\)。两者与 \(\omega_2\) 的内积均为零，但 \(P_2\) 不会在两个坐标块之间移动非零坐标，因此它们属于不同的轨道。标量配对没有保留完整的双陪集信息。

实际上，这两个双陪集不可比。各自最短代表元作用在 \(\omega_2\) 上，得到对应轨道中唯一的 \(P_2\)-支配点（见下方参考中的 Proposition 1.5），分别是 \(e_3+e_4\) 和 \(e_1-e_2\)。这两点之差 \((-1,1,1,1)\) 与闭室中的 \(e_1\) 和 \((1,1,1,1)\) 的内积一负一正。因此无论哪一方在前，都不满足第 3 节的必要不等式。

参考：John R. Stembridge, *Tight Quotients and Double Quotients in the Bruhat Order*, Electron. J. Combin. 11(2), R14, §1，特别是 Theorem 1.3、Corollary 1.4、Proposition 1.5 和 Proposition 1.8。
