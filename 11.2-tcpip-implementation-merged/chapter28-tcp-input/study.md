# 第 28 章：TCP 的输入（TCP Input）

> 按书节速记：[28.1 引言](28.1~28.3-引言-预处理-tcp_dooptions.md#281-引言) · [28.2 预处理](28.1~28.3-引言-预处理-tcp_dooptions.md#282-预处理preliminary-processing) · [28.3 tcp_dooptions](28.1~28.3-引言-预处理-tcp_dooptions.md#283-tcp_dooptions) · [28.4 首部预测](28.4~28.6-首部预测-慢路径-完成被动主动打开.md#284-首部预测header-prediction) · [28.5 慢路径](28.4~28.6-首部预测-慢路径-完成被动主动打开.md#285-慢路径) · [28.6 完成建连](28.4~28.6-首部预测-慢路径-完成被动主动打开.md#286-完成被动主动打开) · [28.7 PAWS](28.7~28.9-PAWS-裁剪到窗口-自连与同时打开.md#287-paws防序号回绕) · [28.8 裁剪到窗口](28.7~28.9-PAWS-裁剪到窗口-自连与同时打开.md#288-裁剪到窗口) · [28.9 自连/同时打开](28.7~28.9-PAWS-裁剪到窗口-自连与同时打开.md#289-自连与同时打开) · [28.10 记录时间戳](28.10~28.12-记录时间戳-RST处理-小结.md#2810-记录时间戳) · [28.11 RST 处理](28.10~28.12-记录时间戳-RST处理-小结.md#2811-rst-处理) · [28.12 小结](28.10~28.12-记录时间戳-RST处理-小结.md#2812-小结) · [QUICKREF §28](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/tcp_input.c`、`netinet/tcp.h`、`netinet/tcp_fsm.h`、`netinet/in_pcb.c`

## 本节核心目标

搞懂一件事：**一个 TCP 报文段从 IP 层交上来后，内核怎样用最短路径把它变成"插口接收缓冲里的数据"或"一个 ACK"**。本章是全书最热的收包路径：`tcp_input` 用**首部预测（header prediction）**把绝大多数正常报文段拦在快路径上，只有异常/复杂情况才落入慢路径。HFT 关心的"每包延迟抖动"，很大一部分就取决于这条预测分支的命中率。

---

<a id="ch28-position"></a>

## 1. tcp_input 在收包链路上的位置

`ipintr` 完成验证、选项、重装后，按 `ip_p` 经 `inetsw[ip_protox[...]].pr_input` 把分组交给 TCP。TCP 的 `pr_input` 就是 `tcp_input(m, iphlen)`，运行在 `splnet` 软中断上下文。

| 环节 | 谁做 | 关键状态 |
|------|------|----------|
| 硬中断 | 网卡驱动 | 挂 `ipintrq` + `schednetisr`，尽快退出 |
| IP 输入 | `ipintr` | 校验首部、去选项、分片重装、按协议号分用 |
| TCP 输入 | `tcp_input` | 校验 TCP 校验和、找 PCB、预测/慢路径、更新状态 |
| 交付应用 | 插口层 | `sbappend` 到 `so_rcv`，唤醒阻塞在读上的进程 |

**关键认知**：`tcp_input` 的入参是**mbuf 链**，不是连续缓冲区。IP 首部可能已被 `ip_stripoptions` 处理，TCP 首部与选项可能跨 mbuf——这决定了后面为什么要"把首部放进第一个 mbuf"。

---

<a id="ch28-preproc"></a>

## 2. 预处理（28.2）：从 mbuf 到可判定的报文段

预处理段做 15 件左右的事，目标是让后续代码能"一把读到字段、一把找到连接"。

| 步骤 | 动作 | 失败/意义 |
|------|------|-----------|
| 取首部 | `ti = mtod(m, struct tcpiphdr *)` | 要求 IP+TCP 首部在第一个 mbuf 内连续 |
| 去 IP 选项 | `iphlen > sizeof(struct ip)` 时 `ip_stripoptions` | 选项属慢路径，先剥掉 |
| 算长度 | `tlen = ip->ip_len - iphlen`，即 TCP 报文段长 | 长度字段 Net/3 内核内部是主机序 |
| 校验和 | `in_cksum(m, sizeof(struct ip) + tlen)` | 失败 → `tcps_rcvbadsum++`，丢弃 |
| 检查偏移 | `off = ti->ti_off << 2`，须在范围内且 `off <= tlen` | 失败 → `tcps_rcvbadoff++`，丢弃 |
| 拆选项 | `off > sizeof(struct tcphdr)` 时保存 `optp/optlen`，`tlen -= off` | 选项交给 `tcp_dooptions` |
| 时间戳快处理 | 若选项**只有**时间戳，直接提取 `ts_val/ts_ecr` | 高频场景避开完整选项解析 |
| 规整字段 | 端口/序号/确认号/窗口/标志转主机序，保存 `tiflags` | `HTONS`/`ntohs` 边界 |
| 找 PCB | `in_pcblookup` 按本地/远端地址与端口四元组查找 | 找不到 → 回 RST（见下） |
| CLOSED 态 | PCB 存在但 `t_state == TCPS_CLOSED`（插口已建未 connect/listen） | 丢弃且不回 RST |
| 不改窗口 | 保存原通告窗口，避免后续逻辑污染 | 为 ACK 段窗口更新做准备 |
| 跟踪选项 | 若开启插口调试，保存状态与首部给 `tcp_trace` | 控制面开销，不在正常热路径 |
| 监听态建连 | LISTEN 收到 SYN → `sonewconn` 创建新插口与 PCB | 被动打开入口 |
| 窗口缩放 | 计算 `snd_scale`/`rcv_scale` | 影响窗口字段解释 |
| 复位定时器 | `t_timer[TCPT_KEEP] = tcp_keepidle`、`t_idle = 0` | 保活/空闲计时重置 |
| 解析选项 | 非 LISTEN 时调 `tcp_dooptions` | LISTEN 推迟到拿到对端地址后再解析 |

### 分用查找为什么重要

`in_pcblookup` 是**每包一次的连接查找**。Net/3 用哈希/链表组织 `inpcb`，命中后 `inp->inp_ppcb` 指向 `tcpcb`（`tp`）。PCB 查找失败且不是 RST 段时，Net/3 用 `tcp_respond` 构造 RST 回应；Linux 后来把这一步优化为按流哈希 + 连接级缓存（`tcp_v4_rcv` → `__inet_lookup_skb`），思想一致：**让查找命中在快路径上**。

---

<a id="ch28-options"></a>

## 3. tcp_dooptions（28.3）：选项解析的边界

`tcp_dooptions(tp, optp, optlen, ti, &ts_present, &ts_val, &ts_ecr)` 遍历选项字节，把结果写进 `tcpcb` 或输出参数。

| 选项 | 处理 | 对热路径的意义 |
|------|------|----------------|
| `TCPOPT_EOL` / `TCPOPT_NOP` | 结束 / 单字节填充 | 对齐用，几乎无成本 |
| `TCPOPT_MSS` | 记录对端 MSS，钳制 `t_maxseg` | 影响 `tcp_output` 分段数 |
| `TCPOPT_WINDOW` | 计算窗口扩大因子 `snd_scale`/`rcv_scale` | 长胖管道（LFN）下决定窗口解释 |
| `TCPOPT_TIMESTAMP` | 提取 `ts_val`/`ts_ecr`，供 RTT 与 PAWS 使用 | **每次 ACK 都要读**，故预处理有"仅时间戳"快处理 |
| 未知选项 | 跳过 | 向前兼容 |

**HFT 关联**：选项越长，`tcp_dooptions` 的循环越多，且首部可能不再落在单 mbuf 内 → 触发额外处理。交易所行情链路通常禁用或少用选项，就是为了让 `tcp_input` 留在可预测路径上。

---

<a id="ch28-predict"></a>

## 4. 首部预测（28.4）：全章最快的分支

首部预测基于一个经验假设：**正常情况下既不丢包也不乱序**。于是 TCP 可以直接"猜"下一个进来的报文段只有两种形态。

| 预测方向 | 期望的报文段 | 命中后做的事 |
|----------|--------------|--------------|
| 本端在发送（sender side） | 纯 ACK（`tlen == 0`，确认号前进、窗口不变） | 释放被确认的发送缓冲数据、唤醒写阻塞进程，立刻返回 |
| 本端在接收（receiver side） | 按序到达的数据段（`seq == rcv_nxt`、确认号未动） | 挂数据到插口接收缓冲、置 `TF_DELACK`（延迟 ACK），立刻返回 |

### 命中条件（概念化，不逐行复刻源码）

| 类别 | 典型条件 |
|------|----------|
| 状态 | `t_state == TCPS_ESTABLISHED` |
| 标志 | 有 `TH_ACK`，且无 `TH_SYN`/`TH_FIN`/`TH_RST`/`TH_URG` |
| 序号 | `ti_seq == tp->rcv_nxt` |
| 确认 | `ti_ack == tp->snd_una`（数据方向）或确认号前进（ACK 方向） |
| 重传 | 无重传计时器在跑、`t_dupacks == 0` |
| 窗口 | 通告窗口未变化 |
| 重组 | 重组队列为空（否则说明之前乱序，不能预测） |

任一条件不满足 → 落入 28.5 慢路径。

### 命中率为什么等于延迟

`tcpstat.tcps_predack` / `tcps_preddat` 这类统计项可用来观测预测命中情况。命中时绕开的是**整个状态机**（窗口检查、RST/FIN/SYN 分支、重组、PAWS、慢启动/拥塞控制判定）。HFT 订单链路的报文段绝大多数是"请求的小数据 + 纯 ACK"，正是预测的两种理想形态——命中率越高，单包 CPU 周期越稳定，尾延迟越好。

---

<a id="ch28-slow"></a>

## 5. 慢路径（28.5）与首部连续性

预测失败后，`tcp_input` 丢弃先前拼好的 IP/TCP 首部视图，进入完整解析：

| 阶段 | 动作 | 与快路径的差别 |
|------|------|----------------|
| 重算接收窗口 | 依据 `rcv_wnd`、`so_rcv` 空闲空间调整 | 多一次计算 |
| 处理 RST/SYN/FIN/URG | 按状态机逐分支处理 | 快路径直接排除这些标志 |
| 重组 | 乱序段入 `t_segq`（`tcp_reass`） | 可能涉及 `m_pullup` 式拷贝 |
| PAWS/时间戳 | 校验序号回绕保护 | 快路径假设无回绕 |
| 调用 `tcp_output` | `needoutput` 时发送 ACK/窗口更新 | 多一次输出路径 |

**首部连续性**：预处理把首部放进第一个 mbuf，正是为了慢路径里反复 `mtod(m, struct tcpiphdr *)` 强转不出错。这与 [ch02 m_pullup](../chapter02-mbuf/2.4~2.6-mbuf结构-简单mbuf宏与函数-m_devget与m_pullup.md#26-m_devget-与-m_pullup) 是同一个主题在 TCP 层的延续。

---

<a id="ch28-late"></a>

## 6. PAWS、窗口裁剪、时间戳与 RST（28.7–28.11）

| 小节 | 机制 | 作用 |
|------|------|------|
| 28.7 PAWS | 用时间戳的 `ts_val` 与 `tp->ts_recent` 比较 | 高速链路序号回绕时避免旧报文被当作新报文 |
| 28.8 裁剪 | 把段数据裁进接收窗口 | 丢弃窗口外数据，避免 `so_rcv` 被无意义数据填满 |
| 28.9 自连接/同时打开 | 本地端口与远端相同的特殊路径 | 正常 HFT 链路不会出现，但状态机要完整 |
| 28.10 记录时间戳 | 更新 `ts_recent` 与 `ts_recent_age` | 供后续 PAWS 与 RTT 使用 |
| 28.11 RST | 校验序号合法性后重置连接 | 非法 RST 必须丢弃，否则可被伪造打断连接 |

**HFT 关联**：PAWS 与时间戳是"高速网络的必要税"。10G/100G 链路上窗口大、序号回绕快，缺了 PAWS 会串包；但每次都要读时间戳又让首部解析多一步。这是"正确性 vs 每包成本"的经典取舍。

---

<a id="ch28-hft"></a>

## HFT 关联：预测命中率就是延迟

| 观测点 | 现象 | 优化方向 |
|--------|------|----------|
| `tcps_predack` / `tcps_preddat` | 命中数低 → 慢路径占比高 → CPU 与抖动同时上升 | 让流量形态贴合预测（按序、无选项、无重传） |
| 乱序/丢包 | 重组队列非空 → 预测永久失效直到队列清空 | 减少链路丢包；网卡/RSS 保证同流同核 |
| PCB 查找 | 每包一次四元组查找 | 连接级缓存、RSS 按流分流，避免跨核查表 |
| 时间戳选项 | 首部变长、解析变慢 | 权衡：需要 PAWS 时保留，低带宽内网可评估关闭 |
| 多核 | 同一连接被不同核处理 → 预测状态与缓存全失效 | 流亲和（flow affinity），别让一个连接乱跳 CPU |

**结论**：Net/3 的首部预测是"用假设换速度"的早期典范。HFT 要做的是**让假设成真**——控制网络使按序、无重传成为常态，并让同一条流固定落在一个核上。

---

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| 入口 | `tcp_input(m, iphlen)`，`ipintr` 经 `pr_input` 调用，运行在 `splnet` |
| 预处理 | 校验和 → 偏移 → 选项 → 字节序 → `in_pcblookup` 找连接 |
| 找不到 PCB | 用 `tcp_respond` 回 RST；CLOSED 态丢弃且不回 |
| 选项解析 | `tcp_dooptions` 处理 MSS / 窗口扩大 / 时间戳等 |
| 首部预测 | ESTABLISHED + ACK + 无控制标志 + 序号/确认/窗口符合预期 → 快路径 |
| 快路径两种形态 | 纯 ACK（释放发送缓冲）/ 按序数据（挂接收缓冲 + `TF_DELACK`） |
| 慢路径 | RST/FIN/SYN/重组/PAWS/窗口更新，28.5 起 |
| HFT 指标 | 预测命中率、乱序率、PCB 查找成本、时间戳开销 |

### 易混淆陷阱

1. **首部预测不是"猜序号"**：它验证当前段是否符合"无异常"的严格条件，命中才走快路径；条件里包含无重传、无乱序、窗口未变。
2. **"纯 ACK"分支走的是发送方视角**：`tlen == 0` 且确认号前进时释放的是**发送缓冲**；数据分支挂的是**接收缓冲**。方向别弄反。
3. **`TF_DELACK` 不等于不发 ACK**：它表示延迟确认，稍后由 `tcp_fasttimo` 或输出路径发出。
4. **时间戳的"快处理"只在选项恰好只有时间戳时适用**；mixed options 仍走 `tcp_dooptions` 全解析。
5. **RST 也要校验序号**：不是任何 RST 都能终止连接，否则伪造 RST 太容易。

---

## 延伸阅读

- 节级：[28.2 预处理](28.1~28.3-引言-预处理-tcp_dooptions.md#282-预处理preliminary-processing) · [28.4 首部预测](28.4~28.6-首部预测-慢路径-完成被动主动打开.md#284-首部预测header-prediction)
- 上一章：[ch27 TCP 函数](../chapter27-tcp-functions/study.md) · 下一章：[ch29 TCP 输入（续）](../chapter29-tcp-input-cont/study.md)
- 相关：[ch02 m_pullup 与首部连续](../chapter02-mbuf/2.4~2.6-mbuf结构-简单mbuf宏与函数-m_devget与m_pullup.md#26-m_devget-与-m_pullup) · [ch22 协议控制块](../chapter22-protocol-control-block/study.md)
- Linux 对照：`tcp_v4_rcv` / `__inet_lookup_skb` / 头预测在 Linux 中已经弱化
- 一页速览：[QUICKREF 第 28 章](../QUICKREF.md)
