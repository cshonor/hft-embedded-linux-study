# 第 26 章：TCP 输出 —— tcp_output 与选项的发送路径

> 按书节速记：[26.1 引言](26.1~26.3-引言-tcp_output概述与发送判断-判断该不该发.md#261-引言) · [26.2 tcp_output](26.1~26.3-引言-tcp_output概述与发送判断-判断该不该发.md#262-tcp_output-概述与发送判断) · [26.3 是否发送](26.1~26.3-引言-tcp_output概述与发送判断-判断该不该发.md#263-判断该不该发) · [26.4 TCP 选项](26.4~26.6-TCP选项-窗口缩放-时间戳选项.md#264-tcp-选项) · [26.5 窗口缩放](26.4~26.6-TCP选项-窗口缩放-时间戳选项.md#265-窗口缩放) · [26.6 时间戳选项](26.4~26.6-TCP选项-窗口缩放-时间戳选项.md#266-时间戳选项rfc-1323) · [26.7 发送报文段](26.7~26.10-发送报文段-tcp_template-tcp_respond-小结.md#267-发送报文段) · [26.8 tcp_template](26.7~26.10-发送报文段-tcp_template-tcp_respond-小结.md#268-tcp_template) · [26.9 tcp_respond](26.7~26.10-发送报文段-tcp_template-tcp_respond-小结.md#269-tcp_respond) · [26.10 小结](26.7~26.10-发送报文段-tcp_template-tcp_respond-小结.md#2610-小结) · [QUICKREF §26](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/tcp_output.c`、`netinet/tcp_var.h`、`netinet/tcp.h`

## 本节核心目标

搞懂一条 TCP 段是怎么被"决定发不发、带什么选项、怎么发出去"的。`tcp_output` 是 TCP 唯一的发送总闸：Nagle、窗口、延迟 ACK、窗口缩放、时间戳都在这里汇合。HFT 关心的三件事——**小订单会不会被 Nagle 拦住、窗口会不会让发送停顿、时间戳对 RTT/重传的影响**——答案都在这一章。

---

<a id="ch26-why"></a>

## 1. tcp_output 是发送总闸

| 谁调用 tcp_output | 场景 |
|-------------------|------|
| `tcp_usrreq`（ch30） | 应用 `send`/`write` 把数据交给 TCP 后 |
| `tcp_fasttimo`（ch25） | 延迟 ACK 到期，需要发纯 ACK |
| `tcp_timers`（ch25） | 重传、persist 探查、保活探测 |
| `tcp_input`（ch28/29） | 收到乱序段要立即 ACK、窗口更新等 |

**关键**：不是"有数据就一定发"。`tcp_output` 先做一长串判断（§26.3），决定**发多少、发不发、带什么标志**。Nagle 算法、拥塞窗口、通告窗口、延迟 ACK 全在这关。

### 新手易懂版

**生活类比**：`tcp_output` 是发货站的**总调度**。有人来托运行李（应用 send），调度员不是立刻发车，而是先看：仓库还有没有位置（窗口）、路上堵不堵（拥塞窗口）、货够不够一整车（Nagle）、有没有加急件（ACKNOW）。决定了才发车，发车时还顺手贴上"规格条款"（选项）。

---

<a id="ch26-output"></a>

## 2. 是否发送的判断（书 §26.3）

### 2.1 核心判定表

| 条件 | 判断 | 不满足时的处理 |
|------|------|----------------|
| 有数据可发 | `snd_nxt < snd_max?`（实际看发送缓冲未发数据） | 只发纯 ACK/窗口更新 |
| 对端窗口 | `snd_wnd > 0`，且可发长度受其限制 | 窗口为 0 → 不发，启动 persist |
| 拥塞窗口 | 在途量受 `snd_cwnd` 限制 | 满 → 不发，等 ACK 推进 cwnd |
| **Nagle** | 若待发数据 `< t_maxseg` 且仍有在途未确认数据，且未设 `TF_NODELAY`/`t_force` → **暂缓** | 攒到 ACK 回来或凑够 MSS |
| 延迟 ACK | `TF_ACKNOW` → 立即回 ACK；`TF_DELACK` → 等 `tcp_fasttimo` | 见 ch25 |
| 窗口更新 | 本端 `rcv_wnd` 增长到阈值才发纯 ACK | 避免 silly window syndrome |

### 2.2 Nagle 的细节（HFT 重点）

```text
要发的数据 < t_maxseg
且 snd_una < snd_max（有未确认数据在途）
且 !(t_flags & TF_NODELAY)
且 !t_force
    → 不发，等 ACK
```

| 设置 | 小订单行为 |
|------|-----------|
| 默认（Nagle 开） | 小订单被攒住，直到前一个包的 ACK 回来 → **多等一个 RTT** |
| `TCP_NODELAY`（`TF_NODELAY`） | 小订单立刻发 → **订单通道必设** |
| `t_force`（persist） | 强行发 1 字节探查，绕开窗口与 Nagle |

### 2.3 延迟 ACK 与 Nagle 的叠加陷阱

| 组合 | 后果 |
|------|------|
| Nagle 开 + 延迟 ACK 开（默认双方） | 小包等 ACK，ACK 又被延迟最多 ~200ms → **数百毫秒级停顿** |
| 本端 NoDelay + 对端延迟 ACK | 小包立刻发，但 ACK 仍可能延迟；对后续发送影响小 |
| 两端都 NoDelay（HFT 目标） | 没有"等 ACK"环节，延迟由网络 RTT 主导 |

---

<a id="ch26-options"></a>

## 3. TCP 选项与 RFC 1323（书 §26.4–26.6）

### 3.1 选项在哪里构造

`tcp_output` 在组包时按 `t_flags` 决定往首部后追加哪些选项，并用 **NOP（1 字节）补齐到 4 字节对齐**：

| 选项 | 何时出现 | tcpcb 依据 |
|------|----------|-----------|
| MSS | SYN 报文 | `t_maxseg` |
| 窗口缩放 (WS) | SYN / SYN+ACK | `TF_REQ_SCALE`、`t_requested_scale` |
| 时间戳 (TS) | 协商成功后**每个段** | `TF_REQ_TSTMP`/`TF_RCVD_TSTMP` |
| NOP/EOL | 填充/结束 | 无 |

> 选项的**解析**（收包侧）在 ch28 的 `tcp_dooptions`；本章只讲"怎么发出去"。

### 3.2 窗口缩放选项（书 §26.5）

| 要点 | 内容 |
|------|------|
| 目的 | 16 位通告窗口最大 65535B，高带宽链路上限太小（带宽时延积） |
| 协商 | 只在 SYN 中带，双方各自声明移位位数（RFC 1323 上限 14） |
| 存储 | `t_requested_scale`（本端请求）、`t_rcv_scale`（对端实际使用） |
| 关键 | `snd_wnd` 在 tcpcb 里**已经是放大后的值**；缩放只作用于线上 16 位字段 |

**HFT 含义**：高带宽行情回传（大文件/日志）不开窗口缩放会卡在 64KB 窗口，吞吐上不去；但交易订单本身很小，窗口缩放更多影响"大量数据在途"的场景。

### 3.3 时间戳选项与 RFC 1323 两种算法（书 §26.6）

时间戳选项带两个 32 位值：**TSval（本端时间戳）** 与 **TSecr（回显对端时间戳）**。RFC 1323 用它实现两个独立算法：

| 算法 | 全称 | 怎么用时间戳 | 收益 |
|------|------|-------------|------|
| **RTTM** | Round-Trip Time Measurement | ACK 回显收到段的 TSval；发送端用"当前时间 − TSecr"得到精确 RTT | RTT 样本更准 → `tcp_xmit_timer` 算出的 RTO 更贴合真实链路 |
| **PAWS** | Protection Against Wrapped Sequence Numbers | 要求时间戳**单调递增**；把 TSecr 与 `ts_recent` 比较，丢弃"老时间戳"的迟到重复段 | 高速链路上序号回绕时，防止旧重复段被当成新数据 |

**与延迟 ACK 的关系**：

| 机制 | 交互 |
|------|------|
| RTTM | ACK 回显时间戳时，延迟 ACK 会把回显推迟最多 ~200ms，RTT 样本包含这段等待——这是"真实 ACK 返回时间"，算法本身正确，但交易系统要意识到 RTT 采样被 ACK 延迟抬高 |
| PAWS | 依赖时间戳单调递增；与 ACK 延迟无关，但要求时钟稳定 |
| 关闭时间戳 | 退回到"仅靠序号做 RTT 采样与重复检测"，RTO 更粗糙、高速链路更易误判 |

---

<a id="ch26-send"></a>

## 4. 发送报文段与两个辅助函数

### 4.1 发送动作（书 §26.7）

| 步骤 | 动作 |
|------|------|
| 1 | 用 `t_template` 拷贝出 IP+TCP 首部雏形 |
| 2 | 填 `snd_nxt`（序号）、`rcv_nxt`（确认号）、`snd_wnd`/`rcv_wnd`（窗口） |
| 3 | 追加选项（MSS/WS/TS/NOP） |
| 4 | 挂数据 mbuf，计算 TCP 校验和（含伪首部，类似 UDP，ch23） |
| 5 | 更新 `snd_nxt`、`snd_max`；若重传定时器未启动则启动 `TCPT_REXMT` |
| 6 | 调 `ip_output` 发出（ch8） |

### 4.2 tcp_template（书 §26.8）

预置一个 IP+TCP 首部 mbuf 模板（`t_template`），发送时直接拷贝修改，**避免每次重建首部**。

| 收益 | HFT 含义 |
|------|----------|
| 少一次结构填充/内存分配 | 首包发送路径更短、更稳定 |
| 对端地址/MSS 变化 | 模板会随之更新（连接级缓存） |

### 4.3 tcp_respond（书 §26.9）

不依赖完整连接状态就能发一个控制段（RST/ACK），常用于：

| 调用者 | 用途 |
|--------|------|
| `tcp_input`（ch28） | 收到无法归属的段 → 回 RST |
| `tcp_drop`（ch27） | 连接复位时发 RST |
| 保活探测 | 发探测报文 |

**HFT 含义**：异常连接能被"一脚踢开"（RST），不用走完整挥手——这对快速清理半开连接很有价值。

---

<a id="ch26-hft"></a>

## 5. HFT 关联：Nagle / 窗口 / 时间戳对延迟的影响

| 机制 | 默认行为 | 交易系统的选择与理由 |
|------|----------|---------------------|
| Nagle | 小数据攒到 ACK | **必须设 `TCP_NODELAY`**：小订单不等 RTT，直接发 |
| 延迟 ACK | 最多约 200ms | 对端若开启，可能抬高 RTT 采样；关键链路评估是否调整（Net/3 无 quickack） |
| 发送窗口 | `snd_wnd`/`snd_cwnd` 限流 | 窗口打满 → 下单停顿；保证对端及时读、避免零窗口 |
| 窗口缩放 | SYN 协商 | 大流量场景开；小订单影响有限 |
| 时间戳/RTTM | 协商后每段带 | RTO 更准 → **重传更快、少误重传**；对订单确认延迟有正面作用 |
| PAWS | 靠单调时间戳 | 高速链路防旧段污染，保障数据正确性 |
| `t_template` | 首部模板复用 | 降低首包组包开销，延迟更可预测 |
| `tcp_respond` | 快速 RST | 异常连接快速清理，避免 FIN_WAIT_2 长期占位 |

**一句话**：TCP 输出把"何时发"的决定权交给 Nagle/窗口/ACK 策略——HFT 要做的就是**明确关掉会引入等待的策略（Nagle），打开能提升精度的策略（时间戳）**，并用应用层心跳/超时补足内核定时器的粗粒度。

---

<a id="ch26-exam"></a>

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| 总闸 | `tcp_output` 是唯一发送入口，被应用/定时器/输入三路调用 |
| 发送判断 | 窗口(`snd_wnd`/`snd_cwnd`) + Nagle(`TF_NODELAY`) + ACK 标志(`TF_ACKNOW`/`TF_DELACK`) |
| Nagle | 小段 + 在途未确认 + 未设 NoDelay → 暂缓；HFT 必设 `TCP_NODELAY` |
| 选项 | MSS(SYN)、WS(SYN)、TS(每段)，NOP 补齐 4 字节对齐 |
| 窗口缩放 | RFC1323；`t_requested_scale`/`t_rcv_scale`；`snd_wnd` 已是放大值 |
| 时间戳 | RFC1323 两算法：**RTTM**（精确 RTT）、**PAWS**（防序号回绕） |
| 辅助函数 | `tcp_template`（首部模板）、`tcp_respond`（无状态发 RST/ACK） |
| 校验和 | TCP 也用伪首部（源/目的 IP + 协议 6 + TCP 长度） |
| HFT | Nagle vs NoDelay、延迟 ACK 叠加、窗口停顿、时间戳改善 RTO |

### 易混淆陷阱

1. **`tcp_output` 不只在应用 send 时调用**：定时器（重传/延迟 ACK/persist）和输入（窗口更新）也会调。
2. **Nagle 看的是"在途未确认数据"**：`snd_una < snd_max`，不是"有没有数据"。
3. **窗口缩放只在 SYN 协商**：中间段不带 WS 选项；`snd_wnd` 已放大，别再乘一次。
4. **时间戳两个算法是独立的**：RTTM 测 RTT，PAWS 防回绕；别把 PAWS 当成 RTT 算法。
5. **`tcp_respond` 不需要完整 tcpcb**：它用模板直接发控制段，与 `tcp_output` 路径不同。
6. **关闭时间戳 ≠ 关闭序号重复检测**：只是退化为纯序号判断，精度下降而非消失。

---

## 延伸阅读

- 节级：[26.2 tcp_output 与发送判断](26.1~26.3-引言-tcp_output概述与发送判断-判断该不该发.md#262-tcp_output-概述与发送判断) · [26.6 时间戳选项](26.4~26.6-TCP选项-窗口缩放-时间戳选项.md#266-时间戳选项rfc-1323)
- 上一章：[ch25 TCP 定时器](../chapter25-tcp-timers/study.md)（延迟 ACK / 重传的驱动）
- 状态容器：[ch24 tcpcb 结构](../chapter24-tcp/24.4~24.6-TCP首部-TCP控制块-TCP状态转移图.md#245-tcp-控制块tcpcb)
- 收包侧选项解析：[ch28 tcp_dooptions](../chapter28-tcp-input/study.md)
- 模板使用方：[ch27 tcp_respond 相关](../chapter27-tcp-functions/study.md)
- 一页速览：[QUICKREF 第 26 章](../QUICKREF.md)
