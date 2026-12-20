# 第 27 章：TCP 的函数 —— 关闭、MSS、控制输入与重组

> 按书节速记：[27.1 引言](27.1~27.3-引言-tcp_drain-tcp_drop.md#271-引言) · [27.2 tcp_drain](27.1~27.3-引言-tcp_drain-tcp_drop.md#272-tcp_drain) · [27.3 tcp_drop](27.1~27.3-引言-tcp_drain-tcp_drop.md#273-tcp_drop) · [27.4 tcp_close](27.4~27.6-tcp_close函数-tcp_mss-tcp_ctlinput.md#274-tcp_close-函数含-tcp_drain--tcp_drop) · [27.5 tcp_mss](27.4~27.6-tcp_close函数-tcp_mss-tcp_ctlinput.md#275-tcp_mss) · [27.6 tcp_ctlinput](27.4~27.6-tcp_close函数-tcp_mss-tcp_ctlinput.md#276-tcp_ctlinput) · [27.7 tcp_notify](27.7~27.11-tcp_notify-tcp_quench-TCP_REASS宏-tcp_trace-小结.md#277-tcp_notify) · [27.8 tcp_quench](27.7~27.11-tcp_notify-tcp_quench-TCP_REASS宏-tcp_trace-小结.md#278-tcp_quench) · [27.9 tcp_reass](27.7~27.11-tcp_notify-tcp_quench-TCP_REASS宏-tcp_trace-小结.md#279-tcp_reass-宏与-tcp_reass-函数) · [27.10 tcp_trace](27.7~27.11-tcp_notify-tcp_quench-TCP_REASS宏-tcp_trace-小结.md#2710-tcp_trace) · [27.11 小结](27.7~27.11-tcp_notify-tcp_quench-TCP_REASS宏-tcp_trace-小结.md#2711-小结) · [QUICKREF §27](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/tcp_subr.c`、`netinet/tcp_input.c`、`netinet/tcp_var.h`

## 本节核心目标

搞懂 TCP 的"边缘函数"：连接怎么被释放（`tcp_drain`/`tcp_drop`/`tcp_close`）、MSS 怎么算（`tcp_mss`）、ICMP 差错怎么影响连接（`tcp_ctlinput`/`tcp_notify`/`tcp_quench`）、乱序数据怎么拼回去（`TCP_REASS`/`tcp_reass`），以及调试钩子 `tcp_trace`。这些函数不都在热路径上，但决定了**连接资源是否干净释放、窗口/MSS 是否被网络事件悄悄改变、乱序是否吃掉 CPU**。

---

<a id="ch27-why"></a>

## 1. 这一章在 TCP 全景里的位置

| 类别 | 函数 | 何时出现 |
|------|------|----------|
| 资源/生命周期 | `tcp_drain`、`tcp_drop`、`tcp_close` | 内存紧张、复位、正常关闭 |
| 参数计算 | `tcp_mss`、`tcp_setpersist`（ch25） | 建连、ICMP 分片通知 |
| 控制面 | `tcp_ctlinput`、`tcp_notify`、`tcp_quench` | ICMP 差错到达 |
| 数据路径 | `TCP_REASS` 宏、`tcp_reass` | 收到乱序段 |
| 调试 | `tcp_trace` | 编译开启跟踪时 |

**主线关系**：

```text
tcp_input（ch28） ──乱序──► TCP_REASS / tcp_reass（本章）
ICMP（ch11） ──► tcp_ctlinput ──► tcp_notify / tcp_quench / tcp_mss（本章）
close/RST ──► tcp_drop ──► tcp_close（本章） ──► in_pcbdetach（ch22）
mbuf 紧张 ──► tcp_drain（本章）
```

---

<a id="ch27-close"></a>

## 2. 连接的清理三兄弟（书 §27.2–27.4）

### 2.1 tcp_drain（§27.2）

内核 mbuf 内存不足时，协议层的 drain 回调被调用。TCP 的处理很直接：**丢弃所有连接的重组队列（`t_segq`）**，把 mbuf 还给系统。

| 特点 | 后果 |
|------|------|
| 全局、粗暴 | 乱序未拼完的数据全丢，靠对端重传恢复 |
| 不区分连接 | 所有 TCP 连接的 segq 都被清 |
| HFT 含义 | 内存压力下乱序行情/订单数据被清空 → 重传放大延迟，避免让系统进入这种状态 |

### 2.2 tcp_drop（§27.3）

复位连接：

| 步骤 | 动作 |
|------|------|
| 1 | 取消定时器（`tcp_canceltimers`，ch25） |
| 2 | 用 `tcp_respond` 发一个 RST（ch26 §26.9） |
| 3 | 调 `tcp_close` 释放资源 |

**触发场景**：SYN 重传次数超限、RST 收到、保活失败、应用强制关闭。对端 `recv` 得到 `ECONNRESET`。

### 2.3 tcp_close（§27.4）—— 资源释放的全套动作

| 释放项 | 说明 |
|--------|------|
| 定时器 | `tcp_canceltimers` 清 `t_timer[]` |
| 重组队列 | 释放 `t_segq` 上的 mbuf |
| 首部模板 | 释放 `t_template`（ch26 §26.8） |
| **路由缓存** | 释放 inpcb 的 `inp_route` 中缓存的路由（`rtfree`）——这就是"路由特性"：每个连接缓存一条到对端的路由，重定向时失效（ch22） |
| 控制块 | `in_pcbdetach`（ch22）从 `tcb` 链表摘除，释放 inpcb |
| tcpcb | `FREE` 掉 tcpcb |

**生命周期铁律**：`tcp_attach` 创建的 inpcb/tcpcb 必须由 `tcp_close` 成对释放；少一次就泄漏 `M_PCB` 内存，且链表里留下僵尸节点拖慢每次 `in_pcblookup`。

---

<a id="ch27-mss"></a>

## 3. tcp_mss：最大段长从哪来（书 §27.5）

| 来源 | 处理 |
|------|------|
| 外出接口 MTU | `MSS = MTU − IP 首部 − TCP 首部`（典型以太网 1500−20−20=1460） |
| `TCP_MAXSEG` 插口选项 | 用户可覆盖（上限受 MTU 约束） |
| SYN 中的 MSS 选项 | 取对端通告与本端计算值的较小者 |
| ICMP "需要分片" | 调小 `t_maxseg`，避免继续触发分片 |

**调用时机**：建连（收发 SYN）时、路由变化或收到 ICMP 分片通知时。结果写入 `t_maxseg`，直接影响 `tcp_output` 的凑包与 Nagle 判断（ch26）。

| HFT 影响 | 说明 |
|----------|------|
| MSS 决定每包数据量 | 太小 → 包数多、每包首部开销占比高、PPS 压力大 |
| 分片要避免 | MSS 超过路径 MTU → IP 分片（ch10）→ 丢包放大、重组延迟 |
| `TCP_MAXSEG` | 交易系统常显式设为 MTU 允许的最大值，减少包数 |

---

<a id="ch27-ctl"></a>

## 4. ICMP 差错如何影响连接（书 §27.6–27.8）

| 函数 | 角色 | 典型触发 |
|------|------|----------|
| `tcp_ctlinput(cmd, sa, ip)` | ICMP 差错的 TCP 入口，按 `cmd` 分派；通过 `in_pcbnotify` 找到相关连接 | 收到 ICMP 差错（ch11） |
| `tcp_notify` | 通用处理：网络/主机不可达等 → 给连接置错或断开 | `PRC_UNREACH_NET`、`PRC_HOSTDEAD` 等 |
| `tcp_quench` | 源抑制（source quench）→ 当作拥塞信号，**收紧拥塞窗口** | `PRC_QUENCH` |
| `tcp_mss` | "需要分片"→ 调小 MSS | `PRC_MSGSIZE` |

### tcp_quench 的动作

```text
收到 ICMP source quench
    → snd_ssthresh = snd_wnd / 2（减半）
    → snd_cwnd = t_maxseg（回到慢启动）
```

**关键点**：ICMP 差错是**旁路事件**，不带数据序号。它能在应用毫无察觉的情况下改变连接的窗口和 MSS——这就是"隐藏的延迟来源"。

### HFT 视角

| 风险 | 应对 |
|------|------|
| 网络抖动触发 ICMP → 窗口被悄悄缩小 | 监控/诊断链路的 ICMP，避免误判 |
| PMTUD 触发 MSS 调小 | 合理设 MSS + 允许 ICMP，或固定 MTU 避免探测 |
| 差错导致连接被 `tcp_drop` | 应用要有重连与幂等机制 |

---

<a id="ch27-reass"></a>

## 5. TCP_REASS 宏与 tcp_reass（书 §27.9）

### 5.1 为什么要重组

IP 层不保证按序交付（ch10），更关键的是 **TCP 自己会因丢包/重传收到乱序段**。序号连续的数据才能交给应用；乱序段必须先缓存。

### 5.2 数据结构与算法

```text
tcpcb.t_segq ──► [乱序段#1] ──► [乱序段#2] ──► ...
tcpcb.t_segqlen = 段数
```

| 步骤 | 动作 |
|------|------|
| 1 | 若段序号 == `rcv_nxt` → 直接交付，并检查 segq 里有没有能接着拼的 |
| 2 | 若段序号 > `rcv_nxt` → 按序号插入 `t_segq`，合并重叠部分 |
| 3 | 拼出连续区间后 → 推进 `rcv_nxt`，把连续数据交给插口 |
| 4 | 队列长度受限（`t_segqlen` 上限），防止恶意/异常数据耗尽内存 |

### 5.3 `TCP_REASS` 宏

`tcp_input` 用 `TCP_REASS` 宏调用 `tcp_reass` 并处理返回值（是否完全交付、`rcv_nxt` 是否推进），是收包热路径的一部分。**注意**：ch2 讲过 TCP 重组刻意避免 `m_pullup`，以减少首部拷贝（§2.6.5）——同一思想的延续。

| 成本 | 后果 |
|------|------|
| 遍历 segq 找插入点 | 乱序严重时 O(段数) |
| mbuf 分配/合并 | 内存与拷贝开销 |
| 队列长度限制 | 超出则丢弃，等待重传 |

---

<a id="ch27-trace"></a>

## 6. tcp_trace（书 §27.10）

调试跟踪钩子：在关键事件（状态迁移、收发段、超时）记录连接信息，用于排查协议行为。通常需要编译选项开启。

| 用途 | 说明 |
|------|------|
| 调试 | 跟踪连接生命周期与异常 |
| 开销 | 开启时有记录成本；HFT 生产环境默认关闭，只在排障时短时启用 |

---

<a id="ch27-hft"></a>

## 7. HFT 关联

| 机制 | 交易系统关注点 |
|------|---------------|
| `tcp_close`/`tcp_drop` | 连接清理必须干净；泄漏的 tcpcb 会拖慢每次查找（ch22） |
| TIME_WAIT → `tcp_close` | 主动关闭方等 2MSL 才真正释放，短连接会堆四元组；用长连接规避 |
| `tcp_drain` | 内存压力下清空重组队列 → 数据缺失/重传；通过控制 buffer 占用避免触发 |
| `tcp_mss`/`TCP_MAXSEG` | 显式设大 MSS 减少包数与 PPS，避免分片 |
| ICMP 差错 | 悄悄改窗口/MSS 甚至断连 → 链路要稳定，必要时监控 ICMP |
| `tcp_reass` | 乱序/丢包时吃 CPU + mbuf；尽量让链路有序、少丢包 |
| `tcp_trace` | 只在排障时开，避免生产路径的跟踪开销 |

**一句话**：本章的函数大多不在"每包必经"的最小路径上，但它们决定连接能否干净收尾、参数是否被网络事件悄悄改写、乱序代价有多大——这些正是 HFT 稳定性与尾延迟的关键。

---

<a id="ch27-exam"></a>

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| `tcp_drain` | 内存不足时清所有连接的重组队列 |
| `tcp_drop` | 复位：清定时器 + `tcp_respond` 发 RST + `tcp_close` |
| `tcp_close` | 清定时器/segq/template/路由缓存 + `in_pcbdetach` + `FREE(tcpcb)` |
| `tcp_mss` | `MTU − IP头 − TCP头`，受 `TCP_MAXSEG` 与 ICMP 影响，写入 `t_maxseg` |
| `tcp_ctlinput` | ICMP 差错入口，经 `in_pcbnotify` 找连接 |
| `tcp_notify` | 不可达等差错 → 置错或断连 |
| `tcp_quench` | source quench → 窗口减半、cwnd 回 1 MSS |
| `TCP_REASS`/`tcp_reass` | 乱序段按序号插入 `t_segq`，拼连续后推进 `rcv_nxt` |
| `tcp_trace` | 调试跟踪钩子，生产默认关闭 |
| HFT | 资源释放、MSS/包数、ICMP 隐藏延迟、乱序 CPU 成本 |

### 易混淆陷阱

1. **`tcp_drop` 与 `tcp_close`**：drop 是异常复位（发 RST）后调 close；close 只做资源释放，不发 RST。
2. **`tcp_drain` 丢的是重组队列**，不是整个连接；对端会重传。
3. **`tcp_mss` 算出的值受 ICMP 与对端 MSS 共同约束**，不是单看本地 MTU。
4. **`tcp_notify` 管不可达差错，`tcp_quench` 管源抑制**——别把两者职责对调。
5. **`t_segq` 只存乱序段**：按序数据直接交付，不会进队列。
6. **路由缓存属于 inpcb（`inp_route`），由 `tcp_close` 连带释放**——别以为 TCP 层单独缓存路由。

---

## 延伸阅读

- 节级：[27.4 tcp_close](27.4~27.6-tcp_close函数-tcp_mss-tcp_ctlinput.md#274-tcp_close-函数含-tcp_drain--tcp_drop) · [27.9 TCP_REASS 与 tcp_reass](27.7~27.11-tcp_notify-tcp_quench-TCP_REASS宏-tcp_trace-小结.md#279-tcp_reass-宏与-tcp_reass-函数)
- 上一章：[ch26 TCP 输出](../chapter26-tcp-output/study.md)
- ICMP 差错来源：[ch11 ICMP](../chapter11-icmp/study.md)
- 控制块释放：[ch22 in_pcbdetach](../chapter22-protocol-control-block/study.md)
- 重组对照：[ch10 IP 分片重组](../chapter10-ip-fragment-reassembly/study.md)
- 下一章：[ch28 TCP 输入](../chapter28-tcp-input/study.md)（`tcp_input` 调用重组）
- 一页速览：[QUICKREF 第 27 章](../QUICKREF.md)
