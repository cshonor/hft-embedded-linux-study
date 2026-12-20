# 第 8 章：IP —— 网际协议（Internet Protocol）

> 按书节速记：[8.1 引言](8.1~8.3-引言-代码介绍-IP分组.md#81-引言) · [8.2 代码介绍](8.1~8.3-引言-代码介绍-IP分组.md#82-代码介绍) · [8.3 IP分组](8.1~8.3-引言-代码介绍-IP分组.md#83-ip-分组) · [8.4 ipintr](8.4~8.6-输入处理-转发-输出处理.md#84-输入处理ipintr-函数) · [8.5 ip_forward](8.4~8.6-输入处理-转发-输出处理.md#85-转发ip_forward) · [8.6 ip_output](8.4~8.6-输入处理-转发-输出处理.md#86-输出处理ip_output-函数) · [8.7 in_cksum](8.7~8.10-Internet检验和-setsockopt-ip_sysctl-小结.md#87-internet-检验和in_cksum-函数) · [8.8 setsockopt/getsockopt](8.7~8.10-Internet检验和-setsockopt-ip_sysctl-小结.md#88-setsockopt-与-getsockopt) · [8.9 ip_sysctl](8.7~8.10-Internet检验和-setsockopt-ip_sysctl-小结.md#89-ip_sysctl) · [8.10 小结](8.7~8.10-Internet检验和-setsockopt-ip_sysctl-小结.md#810-小结) · [QUICKREF §8](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/ip.h`、`netinet/ip_input.c`、`netinet/ip_output.c`、`netinet/in_cksum.c`

## 本节核心目标

搞懂一件事：**一个 IP 分组在内核里从"进来到出去"到底走了哪些门**。本章是全书最核心章：`ipintr` 是输入总闸（决定丢弃/转发/上交），`ip_output` 是输出总闸（完成首部、选路、分片），`in_cksum` 是横跨两者的校验和税。理解它们，才能定位"包在哪个环节被拷贝、在哪个上下文被处理、延迟从哪里来"。

---

<a id="ch08-ip"></a>

## 1. IP 分组：术语链与 struct ip

### 战略意义

Net/3 对"不同层次的数据单位"有严格术语，读源码注释时会反复出现：

| 层次 | 术语 | 含义 |
|------|------|------|
| 传输层 → IP | **报文**（message） | 运输首部 + 应用数据 |
| IP 加上首部 | **数据报**（datagram） | 完整的一份 IP 数据 |
| 装不进一个网络帧 | **分片**（fragment） | 数据报被切成多片 |
| 在线上/接口层 | **分组**（packet）/ 帧 | 最终发送的单位 |

### struct ip 字段速查

| 字段 | 位宽 | 作用与实现要点 |
|------|------|----------------|
| `ip_hl` | 4 bit | 首部长度，单位 4 字节。最小 5（20B），最大 15（60B → 40B 选项） |
| `ip_v` | 4 bit | 版本，IPv4 必须为 4 |
| `ip_tos` | 8 bit | 服务类型，可由 `IP_TOS` 插口选项改写 |
| `ip_len` | 16 bit | 总长（首部 + 数据）。**Net/3 内核内部用主机字节序保存**，进出边界才 `htons`/`ntohs` |
| `ip_id` | 16 bit | 标识，`ip_output` 用全局递增 `ip_id` 赋值，分片/重装共用 |
| `ip_off` | 16 bit | 高 3 位标志（`IP_DF`、`IP_MF`）+ 低 13 位片偏移（8 字节为单位） |
| `ip_ttl` | 8 bit | 每跳减 1；归零丢弃并触发 ICMP 超时 |
| `ip_p` | 8 bit | 协议号，用 `ip_protox[]` 映射到 `inetsw[]` |
| `ip_sum` | 16 bit | **仅首部**校验和，用 `in_cksum` 计算 |
| `ip_src` / `ip_dst` | 32 bit × 2 | 源 / 目的地址，决定本地交付还是转发 |

### 新手易懂版

`struct ip` 就是快递单：**版本号**是单号格式，**总长**是包裹总重，**TTL** 是"最多转几手"，**协议号**是"里面装的是 UDP 还是 TCP"，**校验和**是快递单本身的防涂改码（不检查里面货物）。注意它只保护首部——货物损坏由上层负责。

---

<a id="ch08-ipintr"></a>

## 2. 输入总闸：ipintr 的四段流水线

接口层把分组挂到全局队列 `ipintrq`，调用 `schednetisr` 调度软件中断；软中断真正执行时 CPU 优先级被提升到 `splnet`，`ipintr` 不断从队列摘包直到空。

| 阶段 | 动作 | 失败/分支 |
|------|------|-----------|
| ① 验证 | 版本=4、`ip_hl≥5`、总长≥首部、`in_cksum` 首部校验和、目的地址合法性 | 坏包**静默丢弃**（无 ICMP） |
| ② 选项与转发 | 有选项调 `ip_dooptions`（ch9）；目的非本地时按 `ipforwarding` 决定转发 | 不该转发 → 丢弃 |
| ③ 重装 | `IP_MF` 或片偏移非零 → `ip_reass`（ch10） | 未收齐 → 挂入 `ipq` 链表等下一片 |
| ④ 分用 | 完整数据报按协议号上交：`(*inetsw[ip_protox[ip->ip_p]].pr_input)(m, hlen)` | 无协议 → ICMP 协议不可达 |

| 判定 | 去向 |
|------|------|
| 目的 = 本地地址 / 广播 / 多播 | 本步骤不转发，进入重装与分用 |
| 目的 ≠ 本地 且 `ipforwarding != 0` | 交 `ip_forward`（或源路由时 `ip_dooptions` 转交） |
| 目的 ≠ 本地 且不允许转发 | 丢弃（主机默认行为） |

**HFT 关联**：`ipintr` 跑在 `splnet` 软中断上下文，会屏蔽同级中断；队列 `ipintrq` 是**无差别 FIFO**，一个超长包或分片风暴能占住处理时间，让后面的行情包排队——这是"队头阻塞"在 BSD 协议栈里的原始形态。

---

<a id="ch08-forward"></a>

## 3. 转发：ip_forward

只有"目的非本地"且主机被配置为路由器（`ipforwarding` 非零）时才进入。核心是**用缓存路由做快路径**。

| 步骤 | 机制 | 关键点 |
|------|------|--------|
| TTL 检查 | `ip_ttl` 减 1；为 0 则丢弃 | 向源站发 ICMP 超时（time exceeded） |
| 特殊目的 | 广播/多播目的单独处理 | 不按普通单播转发 |
| 选路 | 查全局缓存 `ipforward_rt`（`struct route`） | 命中则跳过完整路由表查找 |
| 重定向 | 入接口 == 出接口且源在同一网络 | 发 ICMP 重定向（`PRC_REDIRECT_NET` / `PRC_REDIRECT_HOST`）给源站 |
| MTU/DF | 超过出接口 MTU 且 `IP_DF` 置位 | 发 ICMP 不可达（需分片）→ **PMTUD 的触发源** |
| 发送 | 交 `ip_output` | 校验和随 TTL 改变必须重算 |

**易混**：转发路径会改 TTL，所以**每跳都要重算首部校验和**；这不是"多余拷贝"，而是协议必然。

---

<a id="ch08-output"></a>

## 4. 输出：ip_output 的三步

`ip_output(m, opt, ro, flags, imo)` 是传输层与 `ip_forward` 共同的输出总闸。

| 阶段 | 动作 | HFT 关注点 |
|------|------|-----------|
| ① 首部初始化 | 填 `ip_v=4`、`ip_hl`、`ip_len`、`ip_id=++ip_id`、`ip_ttl=ip_defttl`、`ip_sum=0`；`IP_HDRINCL` 时信任用户首部 | 全局 `ip_id` 是共享计数器，多核下是争用点 |
| ② 路由选择 | `ro->ro_rt` 有效则直接用（快路径）；否则 `rtalloc` 查路由表并回填缓存 | **路由缓存命中率 = 每包是否多一次 LPM 查找** |
| ③ 源地址选择 + 分片 | 未指定源址则用外出接口的 `in_ifaddr`；超过 `if_mtu` 且未置 `IP_DF` 则分片（ch10） | 预留 16 字节 `max_linkhdr`，避免驱动再分配 mbuf |

**为什么预留 `max_linkhdr`**：在 `ip_output` 里提前把 `m_data` 往后挪 16 字节，给链路层首部留位。若不做，网卡驱动就得再分配一个 mbuf 或搬数据——两种都耗时。这是"热路径提前留余量"的经典例子。

---

<a id="ch08-cksum"></a>

## 5. 校验和：in_cksum

`in_cksum(addr, len)` 对 `len` 字节做 **16 位反码求和**：每 16 位字累加，进位回卷到低位，最后取反。

| 场景 | 做法 | 结果判定 |
|------|------|----------|
| 发送 | 先把 `ip_sum` 置 0，算完写回 | 接收方校验和为 0（取反后） |
| 接收 | 对整个首部调用 `in_cksum` | 结果为 0 表示首部完好 |
| 奇数长度 | 最后一字节补 0 凑成 16 位字 | 不越界读 |
| 增量更新 | 只改 TTL 时可只替换对应 16 位字再求和 | 避免整首部重算 |

**HFT 关联**：纯软件逐字循环，按字长吞吐；现代网卡提供 checksum offload，Net/3 时代只能靠 CPU。注意它**只校验首部**，所以选项/分片首部也要各自算一遍——分片越多，这笔税重复越多。

---

<a id="ch08-ctl"></a>

## 6. 控制面：setsockopt/getsockopt 与 ip_sysctl

插口层的 `sosetopt`/`sogetopt` 下沉到 IP 层，由 `ip_ctloutput` 分派 `PRCO_SETOPT` / `PRCO_GETOPT`。

| 插口选项 | 落到哪里 | 效果 |
|----------|----------|------|
| `IP_TOS` | `inpcb` 的 `ip_tos` 字段 | 改写每包 `ip_tos` |
| `IP_TTL` | `inpcb` 的 `ip_ttl` 字段 | 改写每包默认 TTL |
| `IP_HDRINCL` | `inpcb` 标志 | 用户自写 IP 首部，`ip_output` 不代填 |
| `IP_OPTIONS` | `ip_pcbopts` → `inp_options` | 运输层指定要插到外发数据报的选项（ch9） |

`ip_sysctl` 管理全局 MIB 变量：`ipforwarding`（是否转发）、`ipsendredirects`（是否发重定向）、`ip_defttl`（默认 TTL）等。

**HFT 关联**：这些都是**控制面**，不在每包热路径上；但它们设置的 TTL/TOS/选项会**逐包**影响 `ip_output` 的首部装配成本。

---

<a id="ch08-hft"></a>

## HFT 关联：收发热路径的"四笔税"

| 环节 | 税 | 缓解思路 |
|------|----|----------|
| 输入 | `ipintrq` 无优先级 FIFO，在 `splnet` 上下文排队 | 多队列 RSS + 按流分流，减少队头阻塞 |
| 校验 | `in_cksum` 软件逐字求和，TTL 改变要重算 | checksum offload；增量校验和 |
| 输出 | 路由缓存未命中 → `rtalloc` 完整查找 | 连接级路由缓存（PCB 缓存路由） |
| 分片 | 每片独立首部 + 独立校验和 + `m_copy` 拷贝 | PMTUD + MSS 钳制，避免分片（ch10） |

**结论**：IP 层本身不做"聪明"的调度，它只做验证、选路、拆装。低延迟的关键不在改 IP，而在**让包别走到慢路径**（不分片、不查表、不在软中断排队）。

---

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| 输入总闸 | `ipintr` 在 `splnet` 软中断运行，四段：验证 → 选项/转发 → 重装 → 分用 |
| 分用依据 | `ip_protox[ip->ip_p]` 索引 `inetsw[]` 调 `pr_input` |
| 转发 | `ipforwarding` + 缓存 `ipforward_rt`；TTL 归零发 ICMP 超时 |
| 输出三步 | 首部初始化 → 路由选择 → 源地址选择与分片 |
| 校验和 | `in_cksum` 16 位反码求和，**只保首部** |
| 控制面 | `ip_ctloutput` 处理 `PRCO_SETOPT`/`PRCO_GETOPT`；`ip_sysctl` 管全局 MIB |

### 易混淆陷阱

1. `ip_len`、`ip_off` 在 Net/3 **内核内部是主机字节序**，线上才是网络字节序；自己写解析代码别忘 `ntohs`。
2. `ip_sum` 只覆盖 IP 首部，**不含载荷**；载荷错误由 UDP/TCP 校验和发现。
3. `ipintr` 的"验证"失败是**静默丢弃**，不是每个坏包都回 ICMP——否则可被用来打 Ping Flood。
4. `IP_DF` 置位且超 MTU 时**不分片**，由 `ip_forward` 触发 ICMP 不可达（需分片），这正是 PMTUD 的工作方式。

---

## 延伸阅读

- 节级：[8.4 ipintr](8.4~8.6-输入处理-转发-输出处理.md#84-输入处理ipintr-函数) · [8.6 ip_output](8.4~8.6-输入处理-转发-输出处理.md#86-输出处理ip_output-函数) · [8.7 in_cksum](8.7~8.10-Internet检验和-setsockopt-ip_sysctl-小结.md#87-internet-检验和in_cksum-函数)
- 上一章：[ch07 域和协议](../chapter07-domains-protocols/)
- 下一章：[ch09 IP 选项](../chapter09-ip-options/study.md) · [ch10 分片重装](../chapter10-ip-fragment-reassembly/study.md)
- Linux 对照：`ip_rcv` / `ip_output`（[12-kernel-networking](../../12-kernel-networking/)）
- 一页速览：[QUICKREF 第 8 章](../QUICKREF.md)
