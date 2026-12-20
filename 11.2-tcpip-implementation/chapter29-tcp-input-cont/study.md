# 第 29 章：TCP 的输入（续）（TCP Input, Continued）

> 按书节速记：[29.1 引言](29.1-introduction.md) · [29.2 ACK 概述](29.2-ack-processing-overview.md) · [29.3 完成建连](29.3-completion-passive-simultaneous.md) · [29.4 快速重传/恢复](29.4-fast-retransmit-recovery.md) · [29.5 ACK 处理](29.5-ack-processing.md) · [29.6 窗口更新](29.6-window-update.md) · [29.7 紧急模式](29.7-urgent-mode.md) · [29.8 tcp_pulloutofband](29.8-tcp-pulloutofband.md) · [29.9 接收数据](29.9-processing-received-data.md) · [29.10 FIN 处理](29.10-fin-processing.md) · [29.11 收尾处理](29.11-final-processing.md) · [29.12 实现改进](29.12-implementation-refinements.md) · [29.13 首部压缩](29.13-header-compression.md) · [29.14 小结](29.14-summary.md) · [QUICKREF §29](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/tcp_input.c`、`netinet/tcp_subr.c`、`netinet/tcp_fsm.h`

## 本节核心目标

接上一章：`tcp_input` 的首部预测没命中，进入完整状态机后，**ACK、窗口、数据、FIN、RST 到底按什么顺序处理，状态怎么迁移，RTT 样本怎么采**。本章输出的 `t_rtt`/`t_srtt`/`t_rxtcur` 直接决定重传超时（RTO），是 HFT 链路"偶发重传导致延迟尖刺"的根因所在。

---

<a id="ch29-order"></a>

## 1. 慢路径的处理顺序

上一章末尾的判定是：必须有 `TH_ACK`，否则丢弃。本章从 ACK 开始，按顺序推进。

| 顺序 | 小节 | 动作 |
|------|------|------|
| 1 | 29.2–29.3 | ACK 处理概述；完成被动打开 / 同时打开 |
| 2 | 29.4 | 快速重传与快速恢复（`t_dupacks` 触发） |
| 3 | 29.5 | ACK 处理：更新 `snd_una`、**RTT 采样**、拥塞窗口 |
| 4 | 29.6 | 更新窗口信息：`snd_wl1`/`snd_wl2`/`snd_wnd` |
| 5 | 29.7–29.8 | 紧急方式处理、`tcp_pulloutofband` |
| 6 | 29.9 | 处理已接收的数据（交给插口缓冲 / 重组） |
| 7 | 29.10 | FIN 处理与状态迁移 |
| 8 | 29.11 | 最后的处理：`tcp_output`、`tcp_trace` |
| 9 | 29.12–29.13 | 实现求精、首部压缩（主要为低速链路设计） |

**为什么顺序重要**：ACK 先于数据，是因为确认号决定了哪些发送缓冲可以释放、RTT 样本是否成立；窗口更新放在 ACK 之后，是因为只有合法 ACK 才携带可信的窗口通告。

---

<a id="ch29-ack"></a>

## 2. ACK 处理（29.2–29.5）

### 三种上下文

| 上下文 | 处理重点 |
|--------|----------|
| `TCPS_SYN_RCVD` | ACK 确认了 SYN → 进入 `TCPS_ESTABLISHED`，完成被动打开 |
| 同时打开 | 收到 SYN+ACK 后完成握手，状态到 ESTABLISHED |
| 其余状态 | 通用 ACK 处理：确认范围、新数据、重复 ACK、RTT |

### 通用 ACK 处理要点

| 判定 | 动作 |
|------|------|
| `ack <= snd_una` | 旧 ACK / 重复 ACK；累计 `t_dupacks`，达阈值触发快速重传 |
| `snd_una < ack <= snd_max` | 新 ACK：前进 `snd_una`，释放确认数据，更新 RTT 与拥塞窗口 |
| `ack > snd_max` | 非法 ACK：丢弃或回 ACK，防止被伪造 ACK 推进发送窗口 |
| 重复 ACK 达阈值 | 进入快速重传/快速恢复（29.4）：重传缺失段、收缩拥塞窗口 |

### 快速重传与快速恢复（29.4）

`t_dupacks` 累计到重复 ACK 阈值后，Net/3 不再等 RTO 到期：重传被认为丢失的报文段，并把 `snd_cwnd` 按快速恢复算法调整。**HFT 含义**：快速重传避免了 RTO 级别的等待，但一旦触发，说明链路已经丢包，延迟尖刺难以避免。

---

<a id="ch29-rtt"></a>

## 3. RTT 采样：本章最重要的状态更新

RTT 采样发生在 ACK 处理中，依赖 `tcpcb` 的几个字段：

| 字段 | 作用 |
|------|------|
| `t_rtseq` | 当前被计时的报文段序号 |
| `t_rtt` | 已经过去的时长（定时器单位） |
| `t_srtt` | 平滑 RTT（Jacobson 滤波器，定点缩放保存） |
| `t_rttvar` | RTT 平均偏差 |
| `t_rxtcur` | 当前重传超时（RTO），由 `t_srtt`/`t_rttvar` 推导 |
| `t_rxtshift` | 连续重传退避次数 |

### 采样规则

| 规则 | 原因 |
|------|------|
| 只对**新 ACK** 采样 | 旧 ACK 无法对应一次新的往返 |
| ACK 必须覆盖 `t_rtseq` | 确认的正是被计时的那一段 |
| 重传歧义时不采样 | 分不清 ACK 对应原传还是重传（Karn 思路） |
| 每个 RTT 只对一段计时 | 避免共享窗口的多个段互相污染样本 |

**HFT 关联**：RTT 样本质量决定 RTO。样本偏小 → RTO 过短 → 正常延迟波动被误判为丢包，触发**伪重传**，队列里出现重复包，尾延迟飙升；样本偏大 → 真丢包时恢复太慢。交易所行情链路对"伪重传"尤其敏感，因为它会制造本不该有的重传风暴。

---

<a id="ch29-window"></a>

## 4. 窗口更新（29.6）

只有合法 ACK 携带的窗口才可信。Net/3 用 `snd_wl1`/`snd_wl2` 记录上次更新窗口时的序号与确认号：

| 条件 | 结果 |
|------|------|
| `seq > snd_wl1` | 更新 `snd_wnd`，记录新的 `snd_wl1`/`snd_wl2` |
| `seq == snd_wl1` 且 `ack > snd_wl2` | 更新 |
| `seq == snd_wl1` 且 `ack == snd_wl2` 且窗口变化 | 更新 |
| 其他（序号/确认倒退） | **不更新**，防止旧 ACK 缩小发送窗口 |

这就是 TCP 窗口更新的"防止回绕/乱序"规则。窗口被错误缩小会直接卡住发送，制造延迟尖刺；被错误放大则会压垮接收方。

---

<a id="ch29-data"></a>

## 5. 数据处理与 FIN（29.7–29.10）

| 小节 | 内容 | 状态影响 |
|------|------|----------|
| 29.7 紧急方式 | 处理 `TH_URG` 与 `th_urp` | 标记带外数据位置 |
| 29.8 `tcp_pulloutofband` | 把带外数据从 mbuf 中取出 | 交给插口的 OOB 机制 |
| 29.9 已接收数据 | 按序部分挂 `so_rcv`；乱序部分入重组队列 | 推进 `rcv_nxt` |
| 29.10 FIN | 确认 FIN 后按当前状态迁移 | `CLOSE_WAIT`/`TIME_WAIT` 等 |

### FIN 与状态迁移

| 收到 FIN 时的状态 | 典型迁移 |
|-------------------|----------|
| `ESTABLISHED` | → `CLOSE_WAIT`，通知应用（read 返回 0） |
| `FIN_WAIT_1` | 若 ACK 了自己的 FIN → `TIME_WAIT`；否则 → `CLOSING` |
| `FIN_WAIT_2` | → `TIME_WAIT` |
| `TIME_WAIT` | 重发最后 ACK，重启 2MSL 计时 |

**易混**：`TIME_WAIT` 不是为了"等对方"，而是（1）可靠完成四次挥手的最后一 ACK；（2）让旧连接的迟到报文在网络中消亡，不干扰同四元组的新连接。

### 最后的处理（29.11）

根据之前累积的 `needoutput` 标志决定是否调用 `tcp_output`——ACK、窗口更新、FIN 的响应都在这里统一发出，避免每个分支各发一次。

---

<a id="ch29-hft"></a>

## HFT 关联：RTT 样本质量与状态机抖动

| 环节 | 风险 | 缓解 |
|------|------|------|
| RTT 采样 | ACK 跳跃/时间戳缺失 → 样本稀疏或偏差 | 保证 timestamps 开启，让每窗口都有样本 |
| 快速重传 | 乱序被误判为丢包 → 伪重传 | 同流同核、避免多路径乱序 |
| 窗口更新 | 旧 ACK 缩小窗口 → 发送停顿 | 序号/确认比较规则必须完整 |
| FIN/状态迁移 | TIME_WAIT 占用四元组与内存 | 连接复用；避免高频短连接 |
| 29.13 首部压缩 | 省带宽但增加每包 CPU | HFT 内网一般不用，保留认知即可 |

**结论**：本章不产生"快路径"，它决定的是**异常与收尾时的行为质量**。RTT 样本准、窗口更新稳、状态迁移干净，链路才不会在关键时刻抖一下。

---

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| 处理顺序 | ACK → 窗口 → 紧急/数据 → FIN → `tcp_output` |
| 快速重传 | `t_dupacks` 达阈值触发，不必等 RTO |
| RTT 字段 | `t_rtseq`/`t_rtt`/`t_srtt`/`t_rttvar`/`t_rxtcur` |
| 采样规则 | 新 ACK、覆盖 `t_rtseq`、无重传歧义、每段一次 |
| 窗口更新 | `snd_wl1`/`snd_wl2` 防旧 ACK 缩小窗口 |
| FIN 迁移 | `CLOSE_WAIT`/`TIME_WAIT`/`CLOSING`，2MSL 双重目的 |
| 统一输出 | `needoutput` → `tcp_output`，避免重复发 ACK |

### 易混淆陷阱

1. ACK 处理在**数据之前**：先确认发送侧，再处理接收侧，别把顺序记反。
2. `t_rxtcur`（当前 RTO）是由 `t_srtt`/`t_rttvar` 推导的，不是配置常量；观察重传行为要看这两个底层样本。
3. 重传的段**不能**作为 RTT 样本，否则 ACK 对应哪一次传输无法分辨。
4. `snd_wl1`/`snd_wl2` 比较的是序号**和**确认号，只看窗口大小会放进旧 ACK。
5. 29.13 首部压缩是低速链路优化，不是现代数据中心/HFT 的常规手段。

---

## 延伸阅读

- 节级：[29.5 ACK 处理](29.5-ack-processing.md) · [29.10 FIN 处理](29.10-fin-processing.md)
- 上一章：[ch28 TCP 输入](../chapter28-tcp-input/study.md) · 下一章：[ch30 TCP 用户需求](../chapter30-tcp-user-requests/study.md)
- 相关：[ch25 TCP 定时器](../chapter25-tcp-timers/study.md) · [ch26 TCP 输出](../chapter26-tcp-output/study.md)
- Linux 对照：`tcp_ack` / `tcp_rcv_established` 中的 RTT 采样与窗口更新
- 一页速览：[QUICKREF 第 29 章](../QUICKREF.md)
