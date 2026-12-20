# 第 23 章：UDP —— 用户数据报协议

> 按书节速记：[23.1 引言](23.1~23.3-引言-代码介绍-UDP的protosw.md#231-引言) · [23.2 代码介绍](23.1~23.3-引言-代码介绍-UDP的protosw.md#232-代码介绍) · [23.3 UDP protosw](23.1~23.3-引言-代码介绍-UDP的protosw.md#233-udp-的-protosw) · [23.4 UDP 首部](23.4~23.6-UDP首部-udp_init-udp_output函数.md#234-udp-首部) · [23.5 udp_init](23.4~23.6-UDP首部-udp_init-udp_output函数.md#235-udp_init) · [23.6 udp_output](23.4~23.6-UDP首部-udp_init-udp_output函数.md#236-udp_output-函数) · [23.7 udp_input](23.7~23.9-udp_input函数-udp_saveopt-udp_ctlinput.md#237-udp_input-函数) · [23.8 udp_saveopt](23.7~23.9-udp_input函数-udp_saveopt-udp_ctlinput.md#238-udp_saveopt) · [23.9 udp_ctlinput](23.7~23.9-udp_input函数-udp_saveopt-udp_ctlinput.md#239-udp_ctlinput) · [23.10 udp_usrreq](23.10~23.13-udp_usrreq-udp_sysctl-实现改进-小结.md#2310-udp_usrreq) · [23.11 udp_sysctl](23.10~23.13-udp_usrreq-udp_sysctl-实现改进-小结.md#2311-udp_sysctl) · [23.12 实现改进](23.10~23.13-udp_usrreq-udp_sysctl-实现改进-小结.md#2312-实现改进) · [23.13 小结](23.10~23.13-udp_usrreq-udp_sysctl-实现改进-小结.md#2313-小结) · [QUICKREF §23](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/udp_var.h`、`netinet/udp_usrreq.c`、`netinet/in_pcb.c`

## 本节核心目标

搞懂一件事：**UDP 在内核里为什么这么"薄"**。它不建连接、不编号、不确认、不重传，只做"封装 + 校验和 + 分用 + 交付"。理解 `udp_output` / `udp_input` 两条最短路径和 UDP 校验和的伪首部算法，才能解释行情组播为什么几乎都走 UDP，以及为什么"UDP 低延迟"的代价是丢包不可恢复、校验和还在吃 CPU。

---

<a id="ch23-why"></a>

## 1. 为什么 UDP 是最薄传输层

| 能力 | UDP | TCP（对照 ch24） | 对 HFT 的含义 |
|------|-----|------------------|--------------|
| 连接状态 | 无，只有 `inpcb` 的四元组 | `inpcb` + `tcpcb`（序号/窗口/定时器） | 每播一条行情不付建连/维护成本 |
| 首部开销 | **8 字节** | 20 字节起（含选项更长） | 小行情包开销占比低 |
| 可靠性 | 校验和错就丢，**不重传** | ACK + 重传 + 排序 | 丢一 tick 行情就永久缺，靠上层冗余/重放补 |
| 顺序保证 | 无 | 严格按序 | 组播行情常靠序列号在应用层排序 |
| 拥塞控制 | 无 | 慢启动/拥塞避免 | 恒定速率发，不因丢包自动降速 |
| 传输形态 | 一对一、一对多（广播/组播） | 严格一对一 | **交易所行情 = 一对多组播**，TCP 天然不适合 |

**关键**：UDP 没有自己的控制块——它需要的全部信息都在 `inpcb` 里（`inp_ppcb == NULL`）。所谓"UDP 连接"只是"一个绑定了本地/远端地址端口的 inpcb"（见 ch22）。

### 新手易懂版

**生活类比**：TCP 像**挂号信**——编号、签收、丢件补寄，规矩多；UDP 像**广播喇叭**——喊完就完，谁听到算谁，喊错了也不补。行情播报就是喇叭：几千个终端同时听，不可能给每人打一通挂号信电话。

---

<a id="ch23-header"></a>

## 2. UDP 首部与"伪首部"

### 8 字节真首部（`struct udphdr`）

| 字段 | 长度 | 作用 |
|------|------|------|
| `uh_sport` | 2B | 源端口 |
| `uh_dport` | 2B | 目的端口（分用键） |
| `uh_ulen` | 2B | **UDP 首部 + 数据**总长（不是 IP 总长） |
| `uh_sum` | 2B | 校验和；IPv4 中 **0 表示未计算校验和** |

### 校验和用的伪首部（不在线路上出现）

| 字段 | 长度 | 来源 |
|------|------|------|
| 源 IP 地址 | 4B | IP 首部 |
| 目的 IP 地址 | 4B | IP 首部 |
| 零 + 协议号 | 2B | 协议号 = 17 (UDP) |
| UDP 长度 | 2B | 同 `uh_ulen` |

**为什么要伪首部**：让校验和覆盖"发错地址/错协议"这类错误，而不只是 UDP 自己那段字节。收发两端各自从 IP 首部重建同一伪首部，不额外传 12 字节。

<details>
<summary>为什么"校验和算出来是 0 要写成 0xFFFF"</summary>

IPv4 UDP 规定 `uh_sum == 0` 表示发送端**没有**计算校验和。若算出来恰好是 0，必须写成全 1（0xFFFF），否则接收端会当成"未校验"而跳过检查。这是 `udp_output` 里一个小而关键的分支。
</details>

---

<a id="ch23-output"></a>

## 3. udp_output：发送路径（书 §23.6）

| 步骤 | 动作 | HFT 关注点 |
|------|------|-----------|
| 1 | 由 `udp_usrreq` 的 `PRU_SEND` 进入，拿到用户 mbuf 链 | 数据在 mbuf 里，见 ch2 |
| 2 | 挂 UDP 首部，填 `uh_sport`/`uh_dport`/`uh_ulen` | 端口来自 `inpcb`，不做建连 |
| 3 | 若需要，从 `inpcb` 取出 IP 首部模板（TOS/TTL） | `inp_options` 携带 IP 选项 |
| 4 | 构造伪首部 + UDP 首部 + 数据，调 `in_cksum` | **逐字节过一遍 payload = CPU 成本** |
| 5 | 校验和结果为 0 时改写成 0xFFFF（IPv4 规则） | 见上一节折叠说明 |
| 6 | 调 `ip_output` 交给 IP 层 | 之后走选路/ARP，见 ch8/ch21 |

**注意**：Net/3 没有校验和卸载（checksum offload）这套机制——`in_cksum` 是软件逐字累加。现代网卡的 UDP/TCP checksum offload 是后来的事。

---

<a id="ch23-input"></a>

## 4. udp_input：接收路径（书 §23.7）

| 步骤 | 动作 | 失败后果 |
|------|------|----------|
| 1 | 校验长度：`uh_ulen` 不得大于 IP 载荷长度 | 直接丢 |
| 2 | 校验和：非零则连伪首部一起验算 | 不匹配 → **静默丢包**，无 ICMP |
| 3 | 用 `in_pcblookup` 按目的端口/地址找 `inpcb` | 找不到 → 回 ICMP 端口不可达（某些情形） |
| 4 | 广播/多播 → 交给**所有**匹配的 PCB；单播 → 最佳匹配一个 | 见 ch22 的通配匹配数 |
| 5 | 剥掉 UDP 首部，把数据 mbuf 挂到 `so_rcv` | 插口缓冲满 → 丢包（无背压） |
| 6 | 唤醒等待进程（`sowakeup`） | 用户态读延迟从这里开始 |

**关键事实**：`udp_input` 是"每包查一次 PCB + 一次校验和 + 一次队列挂载"。没有序号、没有确认、没有重组队列——所以路径极短，但也意味着**内核不做任何丢包补救**。

### UDP PCB 高速缓存（书 §23.12.1）

Net/3 的 PCB 是线性链表（ch22），包多时每包扫全表很贵。`udp_input` 用"最近用过的 PCB 缓存"命中即跳过遍历——这是最朴素的查找缓存思想，也是 ch22 精读里提到的优化。现代演进为 RSS + 每队列哈希表。

---

<a id="ch23-hft"></a>

## 5. HFT 关联：行情主流封装的账本

| 现象 | 机制 | 交易系统里的后果 |
|------|------|------------------|
| 行情用组播 UDP | 一对多、无连接、8B 首部 | 一份数据 N 个终端收，带宽/服务器成本最优 |
| 丢包不可恢复 | UDP 无 ACK/重传 | 必须用**组播重放服务**或双路 A/B 流互补，不能指望内核补 |
| 乱序 | 无排序 | 应用层靠行情序列号排序、检测 gap |
| 校验和吃 CPU | `in_cksum` 软件逐字节 | 大 payload 行情每包都要过一遍；高吞吐时是真实开销 → 网卡 offload / DPDK 绕过 |
| 快路径短 | 无 tcpcb/定时器/拥塞窗口 | 收包到插口的延迟比 TCP 更可预测，抖动来源少 |
| 首包延迟 | 仍受 ARP（ch21）影响 | 组播目的通常不需 ARP；单播首包仍要解析 |
| 插口缓冲溢出 | 无背压、无重传 | 突发行情直接丢，要调大 `SO_RCVBUF` 并用粘包/批量读 |

**一句话**：UDP 把"可靠性"成本从内核搬到了应用层——HFT 愿意付这个应用成本，换取可预测的短路径和一对多分发。

---

<a id="ch23-exam"></a>

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| 控制块 | UDP **无独立控制块**，只用 `inpcb`，`inp_ppcb == NULL`，链表头 `udb` |
| UDP 首部 | 8 字节：sport/dport/ulen/sum；`ulen` 是 UDP 自身长度 |
| 伪首部 | 源/目的 IP + 零/协议(17) + UDP 长度，仅用于算校验和，不上线路 |
| 校验和规则 | IPv4 中 0 = 未校验；算出 0 必须写 0xFFFF |
| 发送 | `udp_usrreq(PRU_SEND)` → `udp_output` → `in_cksum` → `ip_output` |
| 接收 | `udp_input`：长度/校验和 → `in_pcblookup` → 广播组播交付所有匹配 PCB |
| 实现求精 | §23.12.1 的 UDP PCB 高速缓存，跳过线性链表全表扫描 |
| HFT | 最薄传输层、行情组播主流封装、校验和逐字节开销、丢包不可恢复 |

### 易混淆陷阱

1. **`uh_ulen` 不是 IP 总长**：它只算 UDP 首部 + 数据；校验和伪首部里的长度也是这个值。
2. **`uh_sum == 0` 有两种含义**：发送端"未计算"，或计算结果被改写成 0xFFFF 之前的中间值——接收端只按"0 = 不校验"处理。
3. **"UDP 连接"只是习惯说法**：内核里没有 UDP 状态机，`connect()` 只是给 inpcb 填上远端四元组，方便过滤和 `send`。
4. **广播/多播不是"选最佳一个 PCB"**：和单播不同，它交付给所有匹配的插口（ch22 的查找规则）。
5. **别把 checksum offload 套到 Net/3**：本书代码是软件 `in_cksum`；硬件卸载是后来的演进。

---

## 延伸阅读

- 节级：[23.6 udp_output](23.4~23.6-UDP首部-udp_init-udp_output函数.md#236-udp_output-函数) · [23.7 udp_input](23.7~23.9-udp_input函数-udp_saveopt-udp_ctlinput.md#237-udp_input-函数)
- 上一章：[ch22 协议控制块](../chapter22-protocol-control-block/study.md)（`in_pcblookup` / `inp_ppcb`）
- 下一章：[ch24 TCP](../chapter24-tcp/study.md)（对照"厚"传输层）
- 校验和通用实现：[ch8 IP 的 in_cksum](../chapter08-ip-protocol/8.7~8.10-Internet检验和-setsockopt-ip_sysctl-小结.md#87-internet-检验和in_cksum-函数)
- 组播交付路径：[ch12 IP 多播](../chapter12-ip-multicast/study.md)
- 一页速览：[QUICKREF 第 23 章](../QUICKREF.md)
