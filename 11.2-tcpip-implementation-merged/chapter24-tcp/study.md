# 第 24 章：TCP —— 传输控制协议

> 按书节速记：[24.1 引言](24.1~24.3-引言-代码介绍-TCP的protosw.md#241-引言) · [24.2 代码介绍](24.1~24.3-引言-代码介绍-TCP的protosw.md#242-代码介绍) · [24.3 TCP protosw](24.1~24.3-引言-代码介绍-TCP的protosw.md#243-tcp-的-protosw) · [24.4 TCP 首部](24.4~24.6-TCP首部-TCP控制块-TCP状态转移图.md#244-tcp-首部) · [24.5 TCP 控制块](24.4~24.6-TCP首部-TCP控制块-TCP状态转移图.md#245-tcp-控制块tcpcb) · [24.6 状态转移图](24.4~24.6-TCP首部-TCP控制块-TCP状态转移图.md#246-tcp-状态转移图) · [24.7 TCP 序号](24.7~24.9-序号-tcp_init-小结.md#247-序号) · [24.8 tcp_init](24.7~24.9-序号-tcp_init-小结.md#248-tcp_init) · [24.9 小结](24.7~24.9-序号-tcp_init-小结.md#249-小结) · [QUICKREF §24](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/tcp_var.h`、`netinet/tcp_fsm.h`、`netinet/tcp_timer.h`、`netinet/tcp_subr.c`

## 本节核心目标

搞懂一件事：**一条 TCP 连接在内核里到底是什么**。答案是 `struct tcpcb`——序号、窗口、MSS、重传状态、定时器和选项协商结果全集结于此，与 ch22 的 `inpcb` 双向绑定。理解 `tcpcb` 的字段分组和 11 状态状态机，才能解释订单连接为什么有"状态容器"的成本，以及为什么 FIN_WAIT_2 会泄漏、窗口和 Nagle 会让下单停顿。

---

<a id="ch24-why"></a>

## 1. TCP 与 UDP 的分工：为什么要一个"控制块"

| 维度 | UDP（ch23） | TCP（本章） |
|------|-------------|-------------|
| 控制块 | 只有 `inpcb`，`inp_ppcb == NULL` | `inpcb` + `tcpcb`，`inp_ppcb → tcpcb`，`t_inpcb → inpcb` |
| 状态 | 无状态 | **11 个状态**，`t_state` 记录 |
| 序号 | 无 | `snd_*` / `rcv_*` 三组序号管理发送与接收 |
| 可靠性 | 无 | ACK + 重传 + 排序 + 流量控制 |
| 每条连接内存 | 一个 inpcb（约 84B） | inpcb + **tcpcb（数百字节）** + 缓冲 + 定时器 |

**关键**：`tcpcb` 是 TCP 的" session 状态容器"。HFT 的订单通道每条连接都要付这份内存和缓存成本；连接数一多，`tcpcb` 的缓存行迁移与查找就成了真实开销（查找路径见 ch22）。

### 新手易懂版

**生活类比**：UDP 像**明信片**，写完地址丢邮筒就行；TCP 像**带回执的快递合同**，得有一本台账（tcpcb）记着"发到哪了、对方收到哪了、还剩多少额度、上次什么状态、什么时候该催"。每开一单就得多一本台账，这就是 HFT 说的"状态容器"。

---

<a id="ch24-tcpcb"></a>

## 2. tcpcb 结构全字段（书 §24.5）

> 下表按用途分组；字段名以 4.4BSD-Lite 源码为准，个别 RTT 辅助变量在不同衍生版本命名略有差异。

| 分组 | 字段 | 作用 |
|------|------|------|
| 归属 | `t_inpcb` | 回指 `inpcb`，形成双向绑定（ch22） |
| 归属 | `t_state` | 当前 TCP 状态（`TCPS_*`，见下一节） |
| 归属 | `t_flags` | 位标志：ACK 立即/延迟、FIN 已发、窗口缩放与时间戳协商、`TF_NODELAY` 等 |
| 发送序号 | `snd_una` | 最早**未被确认**的字节序号 |
| 发送序号 | `snd_nxt` | **下一个要发送**的序号 |
| 发送序号 | `snd_max` | **已发出过的最高**序号（`snd_max > snd_una` 即"在途数据"） |
| 发送序号 | `snd_up` | 发送紧急指针 |
| 发送序号 | `iss` | 初始发送序号（ISN），建连时生成 |
| 接收窗口 | `snd_wnd` | 对端通告的接收窗口（**已按窗口因子放大后**的值） |
| 接收窗口 | `snd_wl1` / `snd_wl2` | 上次窗口更新的序号/确认号，用于判断是否需要发窗口更新 |
| 拥塞控制 | `snd_cwnd` | 拥塞窗口 |
| 拥塞控制 | `snd_ssthresh` | 慢启动阈值 |
| 接收序号 | `rcv_nxt` | 下一个**期望收到**的字节序号 |
| 接收序号 | `rcv_wnd` | 本端通告的接收窗口 |
| 接收序号 | `rcv_up` | 接收紧急指针 |
| 接收序号 | `irs` | 初始接收序号（对端 ISN） |
| MSS | `t_maxseg` | 本连接最大报文段长度（由 `tcp_mss` 计算，ch27） |
| 定时器 | `t_timer[TCPT_NTIMERS]` | 4 个定时器的剩余 tick（见 ch25） |
| 定时器 | `t_rxtcur` | **当前重传超时（RTO）** |
| 定时器 | `t_rxtshift` | 指数退避次数（`1 << t_rxtshift` 倍） |
| RTT | 平滑 RTT / RTT 方差 / 最小 RTT | Jacobson 算法的采样状态，喂给 `tcp_xmit_timer`（ch25） |
| 选项 | `t_requested_scale` / `t_rcv_scale` | 本端请求的窗口移位 / 对端实际使用的移位 |
| 选项 | 时间戳相关状态 | PAWS/RTTM 用的最近时间戳（见 ch26 §26.6） |
| 重组 | `t_segq` / `t_segqlen` | 乱序报文重组队列及其长度（ch27 §27.9） |
| 快路径 | `t_template` | 预置好的 IP+TCP 首部模板（`tcp_template`，ch26） |
| 杂项 | `t_force` | 强制发送（persist 探查等） |
| 杂项 | `t_dupacks` | 连续重复 ACK 计数 |

**序号关系速记**：

```text
snd_una ≤ snd_nxt ≤ snd_max
          └─ 已发未确认 = [snd_una, snd_max)
   可发窗口 = snd_wnd（流控）与 snd_cwnd（拥塞）取小者，再扣除在途数据
rcv_nxt + rcv_wnd = 本端允许对端发送的上界
```

---

<a id="ch24-state"></a>

## 3. TCP 状态机（书 §24.6）

### 11 个状态（`tcp_fsm.h` 的 `TCPS_*`）

| 值 | 状态 | 含义 |
|----|------|------|
| 0 | `TCPS_CLOSED` | 无连接 |
| 1 | `TCPS_LISTEN` | 被动打开，等 SYN |
| 2 | `TCPS_SYN_SENT` | 已发 SYN，等 SYN+ACK |
| 3 | `TCPS_SYN_RECEIVED` | 收到 SYN 并回 SYN+ACK，等最后 ACK |
| 4 | `TCPS_ESTABLISHED` | 数据传输态 |
| 5 | `TCPS_CLOSE_WAIT` | 收到对端 FIN，本端仍可发（半关闭） |
| 6 | `TCPS_FIN_WAIT_1` | 本端已发 FIN，等 ACK/FIN |
| 7 | `TCPS_CLOSING` | 双方同时关闭，等自己 FIN 的 ACK |
| 8 | `TCPS_LAST_ACK` | 被动关闭方已发 FIN，等最后 ACK |
| 9 | `TCPS_FIN_WAIT_2` | 自己 FIN 已被确认，等对方 FIN |
| 10 | `TCPS_TIME_WAIT` | 等 2MSL，确保最后 ACK 到达、旧重复段失效 |

### 关键迁移

| 从 | 到 | 触发 |
|----|----|------|
| CLOSED | LISTEN / SYN_SENT | 被动打开 / 主动打开 |
| LISTEN | SYN_RECEIVED | 收到 SYN，回 SYN+ACK |
| SYN_SENT | ESTABLISHED | 收到 SYN+ACK（回 ACK） |
| SYN_RECEIVED | ESTABLISHED | 收到第三个 ACK |
| ESTABLISHED | CLOSE_WAIT | **收到** FIN |
| ESTABLISHED | FIN_WAIT_1 | **主动发出** FIN |
| FIN_WAIT_1 | FIN_WAIT_2 | 收到自己 FIN 的 ACK |
| FIN_WAIT_1 | CLOSING | 收到对端 FIN 但自己 FIN 未确认 |
| FIN_WAIT_1 | TIME_WAIT | 同时收到 FIN+ACK（同时关闭） |
| FIN_WAIT_2 | TIME_WAIT | 收到对端 FIN |
| CLOSING | TIME_WAIT | 收到自己 FIN 的 ACK |
| TIME_WAIT | CLOSED | **2MSL 定时器到期**（ch25） |
| CLOSE_WAIT | LAST_ACK | 本端发出 FIN |
| LAST_ACK | CLOSED | 收到 FIN 的 ACK |
| 任意 | CLOSED | RST 或 `tcp_drop`（ch27） |

**记忆口诀**：**主动关闭**走 FIN_WAIT_1 → FIN_WAIT_2 → TIME_WAIT；**被动关闭**走 CLOSE_WAIT → LAST_ACK。TIME_WAIT 出现在**主动关闭方**。

---

<a id="ch24-options"></a>

## 4. TCP 选项在 PCB 里的表示（书 §24.4 / §26.4–26.6）

选项在 SYN/SYN+ACK 中**协商**（解析在 ch28 的 `tcp_dooptions`），协商结果**存进 tcpcb**，后续每个报文按这些标志决定如何组包：

| 选项 | tcpcb 中的表示 | 作用 |
|------|----------------|------|
| 窗口缩放 (RFC 1323 WS) | `t_flags` 的 `TF_REQ_SCALE`（本端请求）/ `TF_RCVD_SCALE`（对端接受）；`t_requested_scale`、`t_rcv_scale` | 把 16 位窗口左移放大，突破 65535B 限制 |
| 时间戳 (RFC 1323 TS) | `t_flags` 的 `TF_REQ_TSTMP` / `TF_RCVD_TSTMP`；时间戳状态 | 每包带时间戳，支撑 RTTM 与 PAWS |
| MSS | `t_maxseg` | 决定每段数据量，直接影响每包开销 |
| Nagle 开关 | `t_flags` 的 `TF_NODELAY`（由 `TCP_NODELAY` 插口选项置位） | 绕过 Nagle，小包立即发（ch26） |
| 延迟 ACK | `t_flags` 的 `TF_DELACK` / `TF_ACKNOW` | ACK 攒一会儿还是立即发（ch25 的 fasttimo） |

**关键点**：`snd_wnd` 存的是**已经乘过窗口因子的值**；`t_rcv_scale` 只在收包时用来解读对端通告的原始窗口字段。别把"线上 16 位"和"tcpcb 里的实际窗口"混为一谈。

---

<a id="ch24-hft"></a>

## 5. HFT 关联：订单 TCP 的状态容器

| 场景 | tcpcb 机制 | 交易系统影响 |
|------|-----------|--------------|
| 每笔订单一条连接 | 连接 = inpcb + tcpcb + 缓冲 | 连接数即内存与缓存压力；复用连接/长连接是常态 |
| 下单路径 | `snd_una/snd_nxt/snd_max` 管理在途订单 | 未确认数据堆积 → 触发重传（`t_rxtcur`），订单可能重复到达，需幂等 |
| 状态机 | `t_state` 决定能否发数据 | 状态卡在 FIN_WAIT_2 → 连接句柄/端口长期占用（ch25） |
| 流量控制 | `snd_wnd`、`snd_cwnd` | 窗口小/零窗口 → 发送停顿，下单延迟毛刺 |
| Nagle vs NoDelay | `TF_NODELAY` | 默认 Nagle 会把小订单攒到 ACK 才发（+RTT 级延迟）；订单通道必须设 `TCP_NODELAY` |
| 窗口缩放 | `TF_REQ_SCALE` + `t_rcv_scale` | 大带宽行情回传不开缩放会卡在 64KB 窗口，吞吐受限 |
| 时间戳 | `TF_REQ_TSTMP` | RTT 采样更细 → RTO 更准 → 重传更快；PAWS 防序号回绕误判 |
| 主动关闭 | TIME_WAIT 2MSL | 高频短连接会堆 TIME_WAIT，占满四元组；订单系统倾向长连接 + 优雅关闭 |

**一句话**：TCP 为可靠性维护了一整套状态，这套状态既是订单可靠送达的保障，也是延迟与资源成本的来源。HFT 的做法不是去掉状态，而是**控制连接数量、关掉 Nagle、开时间戳、复用长连接**。

---

<a id="ch24-exam"></a>

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| 控制块 | `tcpcb` 通过 `inp_ppcb` / `t_inpcb` 与 `inpcb` 双向绑定 |
| 核心字段 | `t_state`、`snd_una/snd_nxt/snd_max`、`rcv_nxt/rcv_wnd`、`snd_wnd/snd_cwnd`、`t_maxseg`、`t_rxtcur`、`t_timer[]`、`t_flags` |
| 序号关系 | `snd_una ≤ snd_nxt ≤ snd_max`；在途 = `[snd_una, snd_max)` |
| 状态数 | **11 个** `TCPS_*` 状态；主动关闭走 FIN_WAIT_1/2 → TIME_WAIT |
| TIME_WAIT | 出现在**主动关闭方**，等 2MSL（ch25 的 `TCPT_2MSL`） |
| 选项存放 | 协商结果落在 `t_flags` 与 `t_requested_scale`/`t_rcv_scale`/`t_maxseg` 等字段 |
| 快路径 | `t_template` 预置首部，供 `tcp_output`/`tcp_respond` 复用 |
| HFT | 状态容器成本、Nagle/NoDelay、窗口缩放、时间戳、TIME_WAIT 堆积 |

### 易混淆陷阱

1. **`snd_max` 不是"能发到的地方"**：它是**已发出**的最高序号；上限由 `snd_wnd`/`snd_cwnd` 决定。
2. **`rcv_wnd` vs `snd_wnd`**：前者是**本端通告**给对端的，后者是**对端通告**给本端的；方向相反。
3. **CLOSE_WAIT 是被动方，FIN_WAIT_1 是主动方**：状态名容易记反。收到 FIN 才进 CLOSE_WAIT。
4. **TIME_WAIT 属于主动关闭方**：被动方走完 LAST_ACK 就直接 CLOSED。
5. **`snd_wnd` 已含窗口因子**：别再手工乘一次 `t_rcv_scale`；缩放只在解读线上 16 位字段时用。
6. **`TF_DELACK`（延迟 ACK）不等于"不 ACK"**：它只是把 ACK 推迟到 fasttimo 扫描时发（ch25）。

---

## 延伸阅读

- 节级：[24.5 tcpcb 结构](24.4~24.6-TCP首部-TCP控制块-TCP状态转移图.md#245-tcp-控制块tcpcb) · [24.6 TCP 状态转移图](24.4~24.6-TCP首部-TCP控制块-TCP状态转移图.md#246-tcp-状态转移图)
- 上一章：[ch23 UDP](../chapter23-udp/study.md)（对照"最薄传输层"）
- 控制块公共部分：[ch22 inpcb](../chapter22-protocol-control-block/study.md)
- 定时器如何驱动状态迁移：[ch25 TCP 定时器](../chapter25-tcp-timers/study.md)
- 首部与选项解析：[ch28 tcp_dooptions](../chapter28-tcp-input/study.md)
- 一页速览：[QUICKREF 第 24 章](../QUICKREF.md)
