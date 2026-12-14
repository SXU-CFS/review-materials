---
title: 03 理想玻色气体与BEC
tags:
  - 复习大纲
  - 量子统计物理
  - 量子统计物理/BEC
---

# 03 理想玻色气体与 BEC

> [!info] 一句话定位
> 六年五考，是整份大纲的第一重点。核心只有一条：**化学势被钉在 0，激发态装不下，多余粒子宏观占据基态**。围绕它可以出条件、粒子数、相图、势阱四类题。

## 核心概念

- **玻色分布**：$\bar n_i=1/(z^{-1}e^{\beta\varepsilon_i}-1)$，要求 $\mu\le0$（$0\le z\le1$）。
- **激发态容量有限**：$g_{3/2}(z)$ 在 $z=1$ 取最大值 $\zeta(3)\approx2.612$，故存在最大激发态密度 $n_c=\zeta(3)/\lambda^3$。
- **BEC 判据**：$n\lambda^3>\zeta(3)$，等价于 $T<T_c$ 或 $v<v_c$。
- **两相共存**：凝聚区里 $P$ 只依赖 $T$，与 $v$ 无关 → $p\text{-}v$ 等温线出现水平平台。
- **束缚势中的 BEC**：能级间隔有限，$T_c\propto N^{1/3}$（自由气体是 $T_c\propto n^{2/3}$），凝聚同时发生在动量空间与坐标空间。

## 必背公式

状态方程（$z=e^{\beta\mu}$）：
$$
\frac{P}{k_BT}=\frac{1}{\lambda^3}g_{5/2}(z)-\frac{1}{V}\ln(1-z),
\qquad
\frac1v=\frac{1}{\lambda^3}g_{3/2}(z)+\frac{1}{V}\frac{z}{1-z}.
$$

临界条件与临界温度（三维自由气体）：
$$
n_c(T)=\frac{\zeta(3)}{\lambda^3},\qquad
k_BT_c=\frac{h^2}{2\pi m}\left(\frac{n}{\zeta(3)}\right)^{2/3},
\qquad
v_c=\frac{\lambda^3}{\zeta(3)}.
$$

凝聚粒子数与物态方程（$T<T_c$）：
$$
\frac{N_0}{N}=1-\left(\frac{T}{T_c}\right)^{3/2},
\qquad
P_c(T)=\frac{k_BT}{\lambda^3}\zeta(5/2)\propto T^{5/2}.
$$

内能与比热（自由气体，$T<T_c$）：
$$
U=0.770\,Nk_BT\left(\frac{T}{T_c}\right)^{3/2},
\qquad
C_V=\frac{\partial U}{\partial T}\propto T^{3/2}.
$$

三维谐振势阱（$\bar\omega=(\omega_x\omega_y\omega_z)^{1/3}$）：
$$
k_BT_c=\hbar\bar\omega\left(\frac{N}{\zeta(3)}\right)^{1/3},
\qquad
N_0=N\left[1-\left(\frac{T}{T_c}\right)^3\right],
\qquad
N_{ex}=N\left(\frac{T}{T_c}\right)^3.
$$

相图要点：
- $p\text{-}v$：$v>v_c$ 为气体支（$p$ 随 $v$ 下降），$v<v_c$ 为 $p=p_c(T)$ 的平台；
- $p\text{-}T$：饱和曲线 $p_c(T)\propto T^{5/2}$，状态点落在曲线上即发生凝聚。

## 推导主线（考试可直接套）

1. 由 $\frac NV=\frac{1}{\lambda^3}g_{3/2}(z)$ 出发，注意 $g_{3/2}$ 在 $z=1$ 饱和；
2. 令 $z\to1^-$，得最大激发态密度 $n_c=\zeta(3)/\lambda^3$；
3. 多余粒子记作 $N_0=N-N_{ex}$，$N_{ex}=V\zeta(3)/\lambda^3\propto T^{3/2}$；
4. 除以 $N$ 即得 $N_0/N=1-(T/T_c)^{3/2}$。

## 题型套路

> [!example] 题型 1：讨论 BEC 条件（给 $T$ 或给 $v$）
> 1. 写状态方程与 $g_{3/2}(1)=\zeta(3)$；
> 2. 指出 $z\le1$ 的约束；
> 3. 分别给出 $n>n_c(T)$、$T<T_c$、$v<v_c$ 三种等价表述；
> 4. 补一句 $\mu\to0^-$、$N_0$ 宏观占据。

> [!example] 题型 2：求 $N_0/N$
> 用 $N_{ex}=V\zeta(3)/\lambda^3$ 与 $N_{ex}(T_c)=N$ 相比，直接得 $N_0/N=1-(T/T_c)^{3/2}$（势阱中指数改为 3）。

> [!example] 题型 3：画 $p\text{-}v$、$p\text{-}T$ 相图
> 坐标轴标 $p,v$（或 $p,T$）；画单调下降的气体支；在 $v_c$ 处接水平平台并标 $p_c(T)$；$p\text{-}T$ 图画 $T^{5/2}$ 曲线，标注凝聚区与非凝聚区。

> [!example] 题型 4：谐振势阱中的凝聚
> 1. 写能级 $\varepsilon=\hbar\omega(n_x+n_y+n_z)+3\hbar\omega/2$；
> 2. 求和 $N_{ex}^{\max}=\zeta(3)(k_BT/\hbar\bar\omega)^3$；
> 3. 得 $T_c$ 与 $N_0(T)$；
> 4. 讨论动量空间（$\vec p=0$）与坐标空间（中心尖峰、宽度 $a_{ho}$）的双重凝聚。

## 真题索引

| 真题 | 题号 | 考查点 |
| --- | --- | --- |
| [[2013-2014学年真题]] | 计算 1 | 由状态方程讨论 BEC 条件 |
| [[2013-2014学年真题]] | 简答 3（4） | 谐振子势阱中的 $N_0$ |
| [[2017-2018学年真题]] | 计算 1 | 简谐势阱中的凝聚分布特点 |
| [[2019-2020学年真题]] | 计算 1 | BEC 条件 + 相图 |
| [[2020-2021学年真题]] | 题 3、4 | 势阱双重凝聚；BEC 条件与相图 |
| [[2021-2022学年真题]] | 简答 2、4 | 势阱凝聚粒子数；$N_0/N$ 与条件 |

## 易错点

- 自由气体指数是 $3/2$，谐振势阱是 $3$，别混。
- $T_c$ 公式里自由气体用 $n$，势阱用 $N$ 与 $\bar\omega$。
- 凝聚区 $P$ **只**依赖 $T$，不是只依赖 $v$；$p\text{-}v$ 图上才是平台。
- $g_{3/2}(1)=\zeta(3)\approx2.612$，别写成 $\zeta(3/2)$。
- 玻色气体 $z\le1$（$\mu\le0$），费米气体 $z$ 可任意大。

---

[[量子统计物理复习大纲|大纲]] · 上一章 [[02-量子统计分布与物态方程]] · 下一章 → [[04-理想费米气体与金属电子气]]
