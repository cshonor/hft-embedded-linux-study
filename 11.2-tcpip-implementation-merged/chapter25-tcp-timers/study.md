# 第 25 章：TCP 定时器 —— 重传、保活与 2MSL 的节拍器

> 按书节速记：[25.1 引言](25.1~25.3-引言-代码介绍-tcp_canceltimers.md#251-引言) · [25.2 代码介绍](25.1~25.3-引言-代码介绍-tcp_canceltimers.md#252-代码介绍) · [25.3 tcp_canceltimers](25.1~25.3-引言-代码介绍-tcp_canceltimers.md#253-tcp_canceltimers) · [25.4 tcp_fasttimo](25.4~25.6-tcp_fasttimo-tcp_slowtimo-tcp_timers函数.md#254-tcp_fasttimo) · [25.5 tcp_slowtimo](25.4~25.6-tcp_fasttimo-tcp_slowtimo-tcp_timers函数.md#255-tcp_slowtimo) · [25.6 tcp_timers](25.4~25.6-tcp_fasttimo-tcp_slowtimo-tcp_timers函数.md#256-tcp_timers-函数含-fasttimoslowtimo-驱动) · [25.7 重传定时器计算](25.7~25.9-重传定时器计算-tcp_newtcpcb-tcp_setpersist.md#257-重传定时器计算) · [25.8 tcp_newtcpcb](25.7~25.9-重传定时器计算-tcp_newtcpcb-tcp_setpersist.md#258-tcp_newtcpcb) · [25.9 tcp_setpersist](25.7~25.9-重传定时器计算-tcp_newtcpcb-tcp_setpersist.md#259-tcp_setpersist) · [25.10 tcp_xmit_timer](25.10~25.13-tcp_xmit_timer函数-重传超时-一个RTT例子-小结.md#2510-tcp_xmit_timer-函数rto-计算) · [25.11 重传超时](25.10~25.13-tcp_xmit_timer函数-重传超时-一个RTT例子-小结.md#2511-重传超时) · [25.12 RTT 例子](25.10~25.13-tcp_xmit_timer函数-重传超时-一个RTT例子-小结.md#2512-一个-rtt-例子) · [25.13 小结](25.10~25.13-tcp_xmit_timer函数-重传超时-一个RTT例子-小结.md#2513-小结) · [QUICKREF §25](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/tcp_timer.h`、`netinet/tcp_var.h`、`netinet/tcp_subr.c`

## 本节核心目标

搞懂一件事：**TCP 的可靠性是"定时器 + 状态机"驱动的**。两条周期性扫描（`tcp_fasttimo`、`tcp_slowtimo`）推动每条连接的 4 个定时器（`t_timer[]`）前进，超时后由 `tcp_timers` 按 `t_state` 决定重传、探查、保活或关闭。RTO 由 `tcp_xmit_timer` 根据 RTT 样本动态计算。HFT 关心的核心结论是：**定时器的 tick 粒度就是延迟抖动的底噪**。

---

<a id="ch25-why"></a>

## 1. 两个时钟源与它们的粒度

| 函数 | 频率常量 | 典型周期 | 主要职责 |
|------|----------|----------|----------|
| `tcp_fasttimo` | `PR_FASTHZ`（Net/3 常为 5） | **200 ms** | 扫描 `TF_DELACK`，把延迟 ACK 发出去 |
| `tcp_slowtimo` | `PR_SLOWHZ`（Net/3 常为 2） | **500 ms** |递减 `t_timer[]`，到 0 调 `tcp_timers` |

### 为什么是"扫描"而不是"每连接一个闹钟"

Net/3 没有 per-connection 的高精度定时器堆——`tcp_slowtimo` 每次把**所有** tcpcb 的 4 个计数器各减 1。

```text
每 500ms：for (每条 TCP 连接 tp)
              for (i = 0; i < TCPT_NTIMERS; i++)
                  if (tp->t_timer[i] && --tp->t_timer[i] == 0)
                          tcp_timers(tp, i);
```

| 特性 | 后果 |
|------|------|
| 精度 = 一个 tick（500ms） | 任何定时动作都有 **0～500ms 的量化误差** |
| 每 tick 扫全部连接 | 连接数 N 大时，扫描本身 O(N)，在软中断上下文占用 CPU |
| 无高精度时钟 | 毫秒级 SLA 的延迟敏感路径不能依赖这些定时器 |

---

<a id="ch25-drive"></a>

## 2. tcp_fasttimo 与延迟 ACK（书 §25.4）

`tcp_fasttimo` 走一遍 TCP 的 PCB 链表，检查 `t_flags`：

| 标志状态 | 动作 |
|----------|------|
| `TF_DELACK` 置位 | 清 `TF_DELACK`，置 `TF_ACKNOW`，调 `tcp_output` 立即发 ACK |
| 未置位 | 跳过 |

**关键**：ACK 不是收到数据就立刻回，而是由 `tcp_input` 置 `TF_DELACK` 挂起，最多等一个 fasttimo 周期（约 200ms）才发。

| 场景 | ACK 延迟 |
|------|----------|
| 数据恰好触发 `TF_ACKNOW` | 立即（无延迟） |
| 走 `TF_DELACK` 路径 | 0～200ms 不等 |
| 与 Nagle 叠加 | 小包等 ACK + ACK 被延迟 → **可达数百毫秒的停顿** |

这就是"关掉 Nagle（`TCP_NODELAY`）"在 HFT 里是硬要求的原因之一：不开 NoDelay 时，小订单可能被 Nagle 拦住等 ACK，而 ACK 又被延迟 ACK 拖住。

---

<a id="ch25-array"></a>

## 3. t_timer[] 数组（书 §25.2 / §25.5）

`tcpcb.t_timer[TCPT_NTIMERS]` 是 4 个以 tick 为单位的倒计时器：

| 下标常量 | 值 | 管什么 | 超时处理入口 |
|----------|----|--------|-------------|
| `TCPT_REXMT` | 0 | 重传 / SYN、FIN 超时 | `tcp_timers(tp, TCPT_REXMT)` |
| `TCPT_PERSIST` | 1 | 零窗口探查（persist） | `tcp_timers(tp, TCPT_PERSIST)` |
| `TCPT_KEEP` | 2 | 保活探测 | `tcp_timers(tp, TCPT_KEEP)` |
| `TCPT_2MSL` | 3 | TIME_WAIT 等待 | `tcp_timers(tp, TCPT_2MSL)` → `tcp_close` |
| `TCPT_NTIMERS` | 4 | 数组长度 | — |

相关工作函数：

| 函数 | 作用 |
|------|------|
| `tcp_canceltimers(tp)` | 连接关闭/复位时把 4 个定时器全清零（书 §25.3） |
| `tcp_setpersist(tp)` | 设置/重启 persist 定时器，带指数退避（书 §25.9） |
| `tcp_newtcpcb(inp)` | 新建 tcpcb 时初始化定时器与初始 RTO（书 §25.8） |

**常量参考**（`tcp_timer.h`，以 tick 为单位）：

| 常量 | 含义 | 典型值 |
|------|------|--------|
| `TCPTV_MSL` | 一个 MSL | 30 秒 |
| `TCPTV_REXMTMAX` | 重传超时上限 | 64 秒 |
| `TCPTV_KEEP_IDLE` | 保活空闲门槛 | 2 小时 |
| `TCPTV_KEEPINTVL` | 保活探测间隔 | 75 秒 |

---

<a id="ch25-timers"></a>

## 4. tcp_timers：按状态分派的超时处理（书 §25.6 / §25.11）

`tcp_timers(tp, timer)` 先按 `timer` 分类，再按 `t_state` 细分：

### 4.1 `TCPT_REXMT`（重传）

| 状态 | 行为 |
|------|------|
| `SYN_SENT` | 重发 SYN；超过次数上限 → `tcp_drop(...ETIMEDOUT)`，连接建立失败 |
| `ESTABLISHED` | 重发最早未确认报文；`t_rxtshift++`，RTO 指数退避；`snd_cwnd` 重置为 1 MSS，`snd_ssthresh` 减半 |
| `FIN_WAIT_1` / `LAST_ACK` | 重发 FIN（受 `TF_SENTFIN` 保护，避免重复发） |

退避公式（典型 Net/3 行为）：

```text
t_rxtshift++                         /* 退避次数 */
t_rxtcur = min(t_rxtcur << 1, TCPTV_REXMTMAX)   /* 翻倍，封顶 64s */
```

### 4.2 `TCPT_PERSIST`（零窗口）

对端通告 `snd_wnd == 0` 时启动。到期后用 `t_force = 1` 让 `tcp_output` 违背窗口限制发出**1 字节探查报文**，逼对端回窗口更新；没响应就按退避延长间隔。

| 现象 | HFT 影响 |
|------|----------|
| 对端应用卡住不读 | 本端发送冻结，订单堵在缓冲里 |
| persist 间隔指数退避 | 窗口恢复后可能还要等一个退避周期，**延迟毛刺** |

### 4.3 `TCPT_KEEP`（保活）

只有设了 `SO_KEEPALIVE` 的连接才走。空闲超过 `TCPTV_KEEP_IDLE`（典型 2 小时）后发探测；无响应则按 `TCPTV_KEEPINTVL`（典型 75 秒）重试，多次失败后 `tcp_drop` 断开。

**HFT 注意**：默认 2 小时的门槛对交易连接**毫无保护意义**——半开连接要靠应用心跳（秒级）自己检测。

### 4.4 `TCPT_2MSL`

仅在 `TCPS_TIME_WAIT` 生效：定时器到 0 → `tcp_close(tp)`，释放四元组。

### 4.5 FIN_WAIT_2 的空白

**Net/3 没有 FIN_WAIT_2 的独立超时**（不同于 Linux 的 `tcp_fin_timeout`）。对端不发 FIN，连接就一直挂在 `TCPS_FIN_WAIT_2`，占着 tcpcb 和端口。这是"连接泄漏"的经典来源。

---

<a id="ch25-rto"></a>

## 5. RTO 计算与 RTT 采样（书 §25.7 / §25.10 / §25.12）

### 5.1 tcp_xmit_timer(rtt)

当 ACK 确认了"被测序号"的数据时调用，用 Jacobson 算法更新三个状态：

```text
srtt   ← srtt  + (rtt - srtt) / 8       /* 平滑 RTT */
rttvar ← rttvar + (|rtt - srtt| - rttvar) / 4   /* 平滑方差 */
rxtcur ← srtt + 4 * rttvar              /* 新 RTO */
rxtcur ← clamp(rxtcur, 下限, TCPTV_REXMTMAX)
```

| 状态 | 作用 |
|------|------|
| 平滑 RTT | 抑止单次样本抖动 |
| RTT 方差 | 网络越抖，RTO 越保守 |
| `t_rxtcur` | 决定重传等待时间；超时后退避，ACK 回来后按新样本收敛 |

### 5.2 超时后的拥塞控制动作

| 事件 | 动作 |
|------|------|
| RTO 到期 | `snd_ssthresh = max(snd_wnd / 2, 2 * t_maxseg)`；`snd_cwnd = t_maxseg`（回到慢启动）；RTO 退避 |
| 慢启动阶段每收一个 ACK | `snd_cwnd += t_maxseg`（指数增长） |
| 拥塞避免阶段每收一个 ACK | `snd_cwnd += t_maxseg² / snd_cwnd`（线性增长） |

### 5.3 RTT 例子（书 §25.12）

书中用一串 RTT 样本展示 `srtt`、`rttvar`、`rxtcur` 逐步收敛的过程。要点：

| 阶段 | 现象 |
|------|------|
| 刚开始 | 样本少，方差大 → RTO 偏保守（较长） |
| 稳定传输 | srtt 收敛，方差缩小 → RTO 贴近真实 RTT + 4×抖动 |
| 发生超时 | 指数退避，RTO 陡增；后续 ACK 样本再把它拉回 |
| 网络抖动大 | rttvar 抬升 → RTO 长时间偏高，丢包恢复慢 |

**HFT 结论**：RTO 的下限受 tick 粒度与算法下限约束（百毫秒量级），远大于交易系统能容忍的订单往返时间。这意味着**靠 TCP 自己重传兜底订单是不可靠的**——应用需要超时重发 + 幂等设计。

---

<a id="ch25-hft"></a>

## 6. HFT 关联：定时器粒度 = 延迟抖动源

| 抖动源 | 量级 | 交易系统对策 |
|--------|------|-------------|
| 延迟 ACK（`TF_DELACK`） | 最多约 200ms（一个 fasttimo 周期） | 关键连接关 Nagle + 必要时 `TCP_QUICKACK`（Linux 衍生，非 Net/3） |
| tick 量化误差 | 0～500ms（slowtimo 周期） | 不依赖内核定时器做微秒级时序；用应用层 busy-poll + TSC 时间戳 |
| RTO 下限与退避 | 百毫秒起步，超时后翻倍到 64s 封顶 | 应用级快速超时 + 双路重发，序号幂等去重 |
| persist 探查退避 | 零窗口恢复延迟 | 保证接收侧及时 `recv`，别让 `so_rcv` 打满 |
| 2MSL | 固定 60s | 用长连接，避免高频短连接堆 TIME_WAIT |
| FIN_WAIT_2 无超时 | 无限 | 应用心跳 + 主动 RST 清理半开连接 |
| 每 tick 全表扫描 | 与连接数 N 成正比 | 控制连接数；这是 O(N) 扫描在软中断上下文的隐藏成本 |

**一句话**：TCP 定时器是"以毫秒到百毫秒为单位的粗粒度节拍器"。它保证可靠性，但它的节拍本身就是抖动——HFT 要么绕开（UDP/用户态协议栈），要么用应用层机制覆盖（心跳、快速超时、幂等）。

---

<a id="ch25-exam"></a>

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| 两个扫描 | `tcp_fasttimo`（~200ms，延迟 ACK）；`tcp_slowtimo`（~500ms，递减 `t_timer[]`） |
| `t_timer[]` | 4 个：`TCPT_REXMT/PERSIST/KEEP/2MSL`，`TCPT_NTIMERS = 4` |
| 分派函数 | `tcp_timers(tp, timer)`，先按 timer 再按 `t_state` 分派 |
| 辅助函数 | `tcp_canceltimers`、`tcp_setpersist`、`tcp_newtcpcb` |
| 重传 | 指数退避，`t_rxtcur` 翻倍封顶 `TCPTV_REXMTMAX`（64s）；拥塞窗口重置 |
| persist | `t_force = 1` 强制发 1 字节探查，破零窗口 |
| 保活 | `SO_KEEPALIVE`，空闲门槛典型 2 小时，间隔 75s |
| 2MSL | `TCPTV_MSL=30s` → 60s 后 `tcp_close`，TIME_WAIT 才结束 |
| RTO | `tcp_xmit_timer` 用 srtt/rttvar（Jacobson），`rxtcur = srtt + 4*rttvar` |
| HFT | 定时器粒度 = 抖动底噪；NoDelay + 应用心跳 + 幂等重发 |

### 易混淆陷阱

1. **fasttimo 只管延迟 ACK，不递减 `t_timer[]`**：递减是 `tcp_slowtimo` 的职责。
2. **`t_timer[]` 单位是 tick，不是秒**：Net/3 的 `PR_SLOWHZ` 常为 2（500ms/tick）。
3. **FIN_WAIT_2 在 Net/3 无独立超时**：别把 Linux 的 `tcp_fin_timeout` 套过来。
4. **`TCPT_KEEP` 默认 2 小时才第一次探测**：对交易连接等于"不保护"。
5. **RTO 退避后不会一直大**：ACK 样本回来后 `tcp_xmit_timer` 会重新收敛。
6. **`tcp_canceltimers` 是清零而非释放**：释放 tcpcb 是 `tcp_close` 的事（ch27）。

---

## 延伸阅读

- 节级：[25.6 tcp_timers](25.4~25.6-tcp_fasttimo-tcp_slowtimo-tcp_timers函数.md#256-tcp_timers-函数含-fasttimoslowtimo-驱动) · [25.10 tcp_xmit_timer](25.10~25.13-tcp_xmit_timer函数-重传超时-一个RTT例子-小结.md#2510-tcp_xmit_timer-函数rto-计算)
- 上一章：[ch24 TCP 的 tcpcb / 状态机](../chapter24-tcp/study.md)
- 状态机与定时器对应：[ch24 状态转移图](../chapter24-tcp/24.4~24.6-TCP首部-TCP控制块-TCP状态转移图.md#246-tcp-状态转移图)
- 定时器的载体：[ch24 tcpcb 结构](../chapter24-tcp/24.4~24.6-TCP首部-TCP控制块-TCP状态转移图.md#245-tcp-控制块tcpcb)
- 下一章：[ch26 TCP 输出](../chapter26-tcp-output/study.md)（ACK/窗口更新的实际发送）
- 一页速览：[QUICKREF 第 25 章](../QUICKREF.md)
