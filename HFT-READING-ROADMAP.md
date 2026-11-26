# HFT 系统开发 · 完整阅读路线图

> **执行顺序定稿：** [README.md](./README.md)（**编号 = 读序**）。  
> 本文保留分章精读细节；与锁定 Phase 冲突时 **以锁定文档为准**。摘要 → [README.md](./README.md)

> ⚠️ **2026-09-06 编号修订：** 本文原用一套早期编号（DPDK=`15`、SysPerf=`16`、BPF=`17`、HFT=`18`、市场=`22`），
> 与当前目录已全错位。下表已按**现行目录**重排。**文件夹编号 = 读序，以 [README.md](./README.md) 为准。**

### 核心段（文件夹编号 = 读序 · 现行目录）

| 文件夹 | 内容 | 阶段 |
|--------|------|------|
| **00** | digital-logic-cpu | 硬件底层 |
| **01** → **02**（**15** 可后） | C → computer-systems（→ architecture） | 语言 + 程序=机器 |
| **03** → **03.5** → **03.6** → **04** | userspace-api · UNP socket · 用户态调试 · cpp | 用户态 + C++ |
| **05** · **06**（**16** 可后） ·（+ **05.5** **05.6** **06.5** 现代补充） | linux-kernel · linux-mm（→ ULK 深度） | 内核共同基础 |
| **07**–**10** | ARM · 构建 · 驱动/DT · 飞控 | 嵌入式支线 |
| **11** · **11.5** · **12** · **12.5** · **13** | TCP/IP · 抓包 · 内核网络 · 现代网络 · DPDK | 网络纵深 |
| **06.6** · **06.6.5** · **06.7** | ebpf-foundation · systems-performance · bpf-observability | 性能观测 |
| **14** · **17** · **18** · **19** | hft-engineering · rust · rust-quant · markets | HFT 上层 |

> 📌 **`06.6` / `06.6.5` / `06.7` 编号虽是 `.6` 系，却排在 `13` DPDK 之后读**——性能方法论需要有真实系统可 profile 才有意义，
> 所以编号顺序 ≠ 阅读顺序，此处是唯一例外（详见下节）。

### 性能三书 · `06.6` → `06.6.5` → `06.7`（后置）

| 06.6 ebpf-foundation | 06.6.5 systems-performance | 06.7 bpf-observability |
|--------------------|---------------------------|------------------------|
| 会写探针：map/验证器/CO-RE | 观测什么：USE/RED、延迟分解、perf/Ftrace | 工具落地：bpftrace/BCC 生产谱系 |

> 顺序逻辑：**先会写（06.6）→ 再知道看什么（06.6.5）→ 最后工具百科（06.7）**。
> 06.6 与 06.6.5 也可平行互换（SysPerf 不依赖 BPF），但 06.7（BPT）必须压轴——它是前两者的交汇。

**执行顺序：** 先完成 **03–06** 与 **11**–**13** 网络/DPDK，再开 **`06.6` → `06.7`** — 有真实系统可 profile 后再读方法论。

### `06.6` / `06.7` 为何不在 `02` 之后立刻读

| 过早读 SysPerf/BPF | 更合适的时机 |
|--------------------|--------------|
| 还没有 Linux 进程/内核/网络概念 | **03 用户态 + P9 自制 OS** 之后 |
| 火焰图看不懂在烧什么 | **13 DPDK** 或 **14 HFT** 压测有靶子 |
| 与计算机系统理论堆叠 | **01 C + 02 systems 后进 03** 更顺 |

| 标签 | HFT 含义 | 你要怎么做 |
|------|----------|-----------|
| **🔴 必读** | 直接作用于热路径、延迟、抖动、LOB、发单 | 认真读 + 在本仓库写笔记 |
| **🟡 选读** | 有上下文价值；或特定场景才需要 | 时间紧可后补；场景触发时升为必读 |
| **⚪ 跳过** | 与当前 HFT 目标无关 | 默认不读；不要内疚 |

> **有笔记文件** = 本仓库建议你读并记录；**无笔记文件** = 默认跳过。  
> 清单是裁剪后的最短路径，不是「原书不重要」。

---

## 一、总阅读顺序（含外部仓库书目）

```
00  digital-logic-cpu（硬件底层）
01  c-language
02  computer-systems
03  linux-userspace-api
04  cpp

05  linux-kernel
06  linux-mm
（18  linux-kernel-deep 拓展）

── 嵌入式支线 ──
07–10  arm → boot-build → drivers-dt → motion（板级实战并入 projects/P5）

── HFT 网络 / 性能 / 业务 ──
11  tcpip-protocols
11.5  wireshark-packet-analysis
12  kernel-networking
12.5  modern-networking
13  dpdk
06.6  systems-performance
06.7  bpf-observability
14  hft-engineering
18  rust-quant（拓展）
19  markets-microstructure（业务）
```

**主线执行序号：** `00 → 01 → 02 → 03 → 04 → 05 → 06 →（A: 07–10 ‖ B: 11–14）→ 拓展 15/16/17/18/19/10`

**嵌入式支线：** `07 → 08 → 09`（`10` 业余；板级实战 = [P5](./projects/P5-raspberry-pi-embedded/)）· 建议 Phase4（`05`/`06`）后再开

> **C：** [01-c-language/](./01-c-language/) — Phase2 第一课。  
> **C++：** [04-cpp/](./04-cpp/) — Phase3 穿插；进 [04/M4](./04-cpp/M4-cpp-network-programming/) sockets 前至少 Modern C++。
> **板块：** `00`–`19` 技术模块；跨模块对照 → [README.md](./README.md)

---

## 二、外部仓库书目（UNP + TCP/IP 卷一/卷二）

### 要不要「搬」到本仓库？

**结论：卷一/UNP 不建议整本搬；卷二（实现）已按 31 章笔记入本仓。**

| 方案 | 说明 |
|------|------|
| ✅ **推荐** | 卷一/UNP 笔记留在 [Computer-Networking](https://github.com/cshonor/Computer-Networking)；本仓库 [`11-tcpip-protocols/`](./11-tcpip-protocols/)、[`03.5-unix-network-api/`](./03.5-unix-network-api/) 做**索引 + HFT 裁剪清单** |
| ✅ **卷二例外** | [`11.2-tcpip-implementation/`](./11.2-tcpip-implementation/) 已入本仓：4.4BSD-Lite 实现的 31 章笔记，是卷一协议笔记的配套（协议 ↔ 代码），不与 Rosen 的 Linux 实现重复 |
| ⚠️ 可选 | 只把「HFT 必读章节」的笔记摘要链过来，不要 duplicate 全书 |
| ❌ 不推荐 | 卷一整本迁移 — 与卷二/Rosen 重叠，且双倍维护 |

**为什么不漏：** Rosen 讲**Linux 内核怎么收发包**；UNP 讲**用户态怎么调 Socket**；TCP/IP 卷一讲**线上字节长什么样**；TCP/IP 卷二讲**BSD 内核里代码怎么写**。HFT 四条都要，但分属不同层，各读裁剪章节即可。

> 笔记仓库：[cshonor/Computer-Networking](https://github.com/cshonor/Computer-Networking) · TCP/IP → [`TCP-IP-Volume1-Protocols/`](https://github.com/cshonor/Computer-Networking/tree/main/TCP-IP-Volume1-Protocols) · UNP → [`UNP_Vol1/`](https://github.com/cshonor/Computer-Networking/tree/main/UNP_Vol1)

---

## 三、分书小节级指引

### ① Systems Performance 2nd

| 原书 | 小节/主题 | 标签 | HFT 为何读 |
|------|-----------|------|-----------|
| Ch 1–2 | USE 方法、延迟分解、perf 思维 | 🔴 | 所有调优的前置语言 |
| Ch 4 | 观测工具：采样、跟踪、计数器 | 🔴 | 选型与排障工具链 |
| Ch 6 | run queue、context switch、绑核、NUMA | 🔴 | 策略线程隔离 |
| Ch 7 | TLB、page fault、THP、NUMA 访存 | 🔴 | 订单簿内存布局 |
| Ch 10 | 软中断、NAPI、RSS、网卡队列、TCP/UDP | 🔴 | 行情 burst 排抖动；协议栈对照 UNP |
| Ch 13 | perf 采样与火焰图 | 🔴 | 生产 profiling |
| Ch 15 | BPF/eBPF 动态跟踪 | 🔴 | 低开销内核观测 |
| 附录 A/C | USE 清单、bpftrace 单行 | 🔴 | 现场速查 |
| Ch 3 / Ch 5 | 操作系统、应用程序 | 🟡 | 背景 |
| Ch 12 / Ch 14 / Ch 16 | 基准测试、Ftrace、案例 | 🟡 | 方法论与跟踪 |
| Ch 8–9 | 文件系统、磁盘 | ⚪ | 除非审计落盘 |
| Ch 11 | 云计算 | ⚪ | 托管用 bare metal |

### ② Linux Kernel Development

> 子目录与课书关系 → 05/LEARNING-PATH.md

| 原书 | 标签 | HFT 为何读 |
|------|------|-----------|
| Ch 4 调度：CFS、RT、`SCHED_FIFO`、affinity | 🔴 | 绑核、隔离策略核 |
| Ch 7 中断：硬中断、软中断 | 🔴 | 网卡 interrupt 延迟 |
| Ch 8 softirq、tasklet、workqueue | 🔴 | 收包路径抖动来源 |
| Ch 9 spinlock、RCU | 🔴 | 理解内核锁 vs 用户态无锁 |
| Ch 10 hrtimer、`CLOCK_MONOTONIC` | 🔴 | 延迟测量、定时发单 |
| Ch 3 进程/线程 | 🟡 | 背景 |
| Ch 11 内存概述 | 🟡 | 衔接 Gorman |
| Ch 12–18 VFS/Block | ⚪ | 热路径不经磁盘 |

### ③ Linux Virtual Memory Manager

| 原书 | 标签 | HFT 为何读 |
|------|------|-----------|
| Ch 2 Zones、NUMA、物理内存布局 | 🔴 | `numactl --membind` |
| Ch 3 页表、TLB、大页 | 🔴 | 减少 TLB miss；THP 见 note |
| Ch 8 Slab/Slub | 🔴 | 内存池设计参照 |
| Ch 4 进程地址空间、mmap、fault | 🟡 | 预分配订单簿 |
| Ch 6 物理页分配、Ch 10 页框回收 | 🟡 | 避免运行时 fault/回收 |
| Ch 12 共享内存 | 🟡 | 跨进程场景 |
| Ch 1 简介 | 🟡 | 背景 |
| 附录 B/C/H | 🟡 | 代码走读 |
| Ch 5/7/9/11/13 | ⚪ | Swap、高端内存、OOM — HFT 通常禁用 |

### 外A TCP/IP Illustrated Vol.1（外部仓库）

| 原书 | 标签 | HFT 为何读 |
|------|------|-----------|
| Ch 7 广播与 **多播**、IGMP | 🔴 | 交易所行情组播 |
| Ch 8 **UDP** 首部、校验、长度 | 🔴 | 主流行情封装 |
| Ch 3 IP：分片、DF、TTL | 🟡 | 避免 IP 分片增延迟 |
| Ch 9–11 **TCP**：握手、窗口、重传、拥塞 | 🟡 | **订单走 TCP 时升为 🔴** |
| Ch 6 ICMP | 🟡 | 排查网络 |
| Ch 17–18 路由表、选路 | 🟡 | 托管/共置网络 |
| Ch 2 链路层、ARP | ⚪ | 除非 raw socket / DPDK L2 |
| Ch 14 DNS、Ch 15–16 SNMP/HTTP | ⚪ | 非热路径 |

### 外B UNP Vol.1（外部仓库 · 伯克利网络编程）

| 原书 | 标签 | HFT 为何读 |
|------|------|-----------|
| Ch 3 Socket 简介、`sockaddr` | 🔴 | 一切网络代码起点 |
| Ch 6 **I/O 多路复用**：`select`/`poll`/`epoll` | 🔴 | 单线程收多路行情 |
| Ch 7 **Socket 选项**：`TCP_NODELAY`、buffer、reuseport | 🔴 | 低延迟发单必知 |
| Ch 8 **UDP** socket、`recvfrom` | 🔴 | 组播行情 |
| Ch 16 **非阻塞** I/O | 🔴 | busy-poll 前置 |
| Ch 4–5 TCP/UDP 入门 | 🟡 | 与 TCP/IP 卷一对照 |
| Ch 9–10 TCP 客户端/服务端 | 🟡 | 订单 TCP 时细读 |
| Ch 11 名字与时间 | 🟡 | `getaddrinfo` 等 |
| SCTP、RPC、复杂服务器模型 | ⚪ | HFT 不用 |

### ④ Linux Kernel Networking

| 原书 | 标签 | HFT 为何读 |
|------|------|-----------|
| Ch 11 传输层：Socket、sk_buff、TCP/UDP | 🔴 | 内核收发路径 |
| Ch 14 高级主题：NAPI、RSS/RPS/XPS | 🔴 | 收包延迟、绑核 |
| 组播/IGMP（note） | 🔴 | 行情内核路径 |
| Ch 4–5 IPv4、路由 | 🟡 | 托管网络 |
| Ch 3 ICMP、Ch 7 邻居 | 🟡 | 排查 |
| Ch 13 InfiniBand | 🟡 | RDMA 场景 |
| Ch 1、附录 A/B | 🟡 | 背景 |
| Ch 2/8/9/10/12 | ⚪ | Netlink、IPv6、Netfilter、无线 |

### ⑫ DPDK Low-Latency Network

| 主题 | 标签 | HFT 为何读 |
|------|------|-----------|
| EAL、大页、NUMA | 🔴 | DPDK 环境与绑核 |
| mbuf、mempool | 🔴 | 预分配热路径 |
| PMD、poll mode、burst | 🔴 | vs NAPI 收包模型 |
| 零拷贝、UIO/VFIO | 🔴 | 旁路内核栈 |
| UDP 组播行情 | 🔴 | 交易所行情主路径 |
| OpenOnload / RDMA 对比 | 🟡 | 方案选型 |

> 与 `05`/`14`/`06` **并行互补**；详见 [README.md](./README.md)

### ⑤ Computer Architecture 6th

> **阶段 1 先读 Ch2**（可与 CSAPP Ch6 交叉）；剩余章节阶段 6 补强或按需。

| 原书 | 标签 | HFT 为何读 |
|------|------|-----------|
| Ch 2 Cache line、MESI、false sharing | 🔴 | **SysPerf 之前** — 伪共享、订单簿布局硬件依据 |
| Ch 5 内存一致性、store buffer、memory order | 🔴 | 无锁队列；可与 CSAPP Ch12 交叉 |
| Ch 1 Roofline | 🟡 | 性能上限直觉 |
| Ch 3 ILP、分支预测 | 🟡 | 热循环微优化 |
| Ch 4 SIMD/GPU、Ch 6 仓储级、Ch 7 领域架构 | ⚪ | 除非 SIMD 解析行情 |
| 附录 B/C、在线 L | 🟡 | 与 Ch2/CSAPP 交叉 |

### ⑥ CSAPP 3rd

> **分两遍读：** **地基篇**（阶段 1，SysPerf 之前）与 **网络篇**（阶段 5，UNP 前后）。

| 原书 | 标签 | 何时读 | HFT 为何读 |
|------|------|--------|-----------|
| Ch 6 局部性、Cache、伪共享 | 🔴 | **阶段 1 地基** | 火焰图热点、订单簿布局 |
| Ch 9 虚拟内存、mmap、大页 | 🔴 | **阶段 1 地基** | 预分配；衔接 Gorman |
| Ch 12 线程、互斥、并发 | 🔴 | **阶段 1 地基** | 理解锁为何拖性能 |
| Ch 4–5 流水线、编译优化 | 🔴 | 阶段 1 或 6 | 热路径 `-O3` / PGO |
| Ch 8 异常控制流（进程/syscall） | 🟡→🔴 | **阶段 1 建议读** | 衔接 SysPerf off-CPU、上下文切换 |
| Ch 1 漫游 | 🟡 | 阶段 1 可选 | Amdahl、系统全景 |
| Ch 11 Socket 编程 | 🔴 | **阶段 5 网络** | 衔接 UNP |
| Ch 10 epoll、非阻塞 I/O | 🟡 | **阶段 5 网络** | 与 UNP Ch6/16 交叉 |
| Ch 3 汇编 | 🟡 | 需反汇编时 | 读 perf 火焰图汇编 |
| Ch 2 数据表示、Ch 7 链接 | ⚪ | 跳过 | 除非二进制协议 |

### ⑦ Trading and Exchanges

| 主题 | 标签 | HFT 为何读 |
|------|------|-----------|
| 市场结构、参与者、HFT 角色 | 🔴 | **建议阶段 0 先读** |
| 订单类型、**LOB**、撮合规则 | 🔴 | 写订单簿/策略的语言 |
| 监管、透明度 | 🟡 | 上实盘前 |
| 清算、结算 | 🟡 | 对接券商时 |
| 估值、组合管理 | ⚪ | buy-side，非 HFT 核心 |

### ⑧ BPF Performance Tools

| 原书 | 标签 | HFT 为何读 |
|------|------|-----------|
| Part I Ch 1–2 BPF/eBPF 技术背景 | 🔴 | 观测基础 |
| Part I Ch 4–5 BCC/bpftrace | 🔴 | 工具链上手 |
| Part II Ch 6 CPU、off-CPU | 🔴 | 查抖动 |
| Part II Ch 10 网络 | 🔴 | 行情/订单链路 |
| note XDP/tc-BPF | 🔴 | vs DPDK 决策 |
| 附录 A/B bpftrace 速查 | 🔴 | 现场单行命令 |
| Part II Ch 7 内存、Ch 13–14 | 🟡 | fault、内核子系统 |
| Part III Ch 17–18 | 🟡 | 面板集成、排障 |
| Part II Ch 8–9/11–12/15–16 | ⚪ | 磁盘、安全、容器 |

---

## 四、HFT 不漏项检查清单

读完以下各项，可认为**主线没有明显缺口**：

- [ ] 会用 perf/bcc 分解延迟，知道 CPU/内存/网络各贡献多少
- [ ] 能解释：绑核、`SCHED_FIFO`、isolcpus、中断亲和
- [ ] 能解释：NUMA、大页、THP、TLB miss、伪共享
- [ ] 能画：网卡 → NAPI → sk_buff → socket → 用户态 收包路径
- [ ] 读过 UDP/组播协议（TCP/IP 卷一）+ epoll/非阻塞（UNP）
- [ ] 理解 LOB、限价单/市价单、撮合与 queue priority
- [ ] 能读无锁结构并知道 memory order 硬件原因（Hennessy + CSAPP）
- [ ] 会用 eBPF 查生产抖动；知道 DPDK 旁路与内核栈取舍（⑫ + README 跨模块对照）

---

## 五、与本仓库其他目录的关系

| 目录 | 文件夹 |
|------|--------|
| [00 数字逻辑/CPU](./00-digital-logic-cpu/) | 00 |
| [01 C](./01-c-language/) · [02 计算机系统](./02-computer-systems/) | 01–02 |
| [03 用户态](./03-linux-userspace-api/) · [05 内核](./05-linux-kernel/) · [06 MM](./06-linux-mm/) | 03 · 05 · 06 |
| [07–10 嵌入式](./HFT-READING-ROADMAP.md#六嵌入式-linux-支线07–10) | 07–10 |
| [11–13 网络](./11-tcpip-protocols/) · [06.6–06.7 性能](./06.6.5-systems-performance/) · [14 HFT](./14-hft-engineering/) | 11–13 · 06.6/06.7 · 14 |

→ [README.md](./README.md) · [README.md](./README.md)

---

## 六、嵌入式 Linux 支线（`07`–`10`）

> **定位：** **第二职业退路** — 飞行器 / 网关 / 车载；**主线仍是 HFT**。  
> **范围：** 仅 **ARM-A + 嵌入式 Linux**；**不学** STM32 / MCU 裸机 / FreeRTOS 飞控 / PCB。  
> **C 基础：** [01 C](./01-c-language/) 是支线 **硬前置**；Phase2–4 过关后开 `07`。  
> **14 特别说明：** 只学 **PID / 姿态 / 电机算法 + Linux 对接**，硬件只做理论常识。

### 主次优先级（不可颠倒）

| 优先级 | 内容 | 时间 |
|--------|------|------|
| **P0 · 主线** | HFT — C++ / Rust / DPDK / `14` 引擎 | **全职学习** |
| **P1 · 支线** | 嵌入式 Linux `07`–`10` | 并行或 HFT 阶段完成后 |
| **P2 · 飞控算法** | `11` PID / IMU / 飞控环 | **仅业余时间** |
### 为何必须学 14（运动控制）

1. **无人机项目缺这一环就飞不起来** — WiFi/图传/视觉不能替代 PID + 姿态 + 电机。  
2. **岗位：** 驱动 + DT → 适配；**+ 自控** → 飞控 / 伺服整机。  
3. **HFT 互补：** 飞控严格周期 ↔ 绑核 / PREEMPT_RT / p99（19 · 20 · 21）。

### 学习边界

| ✅ 学 | ❌ 不学 |
|-------|--------|
| 位置式/增量式 PID · 离散闭环 · 抗饱和 | Cortex-M 裸机 · HAL 模板 |
| 三轴 · 矩阵 · Kalman · IMU 融合 | 纯 FreeRTOS 飞控栈 |
| Linux PWM / I2C 驱动 · 用户态飞控 | PCB / 硬件电路设计 |
| PWM · 无刷 · ESC 协议（理论） | STM32-F4/H7 整条路线 |

### 何时开这条线

| 条件 | 说明 |
|------|------|
| **建议前置** | [05 内核](./05-linux-kernel/) + [03 用户态](./03-linux-userspace-api/) |
| **14 前置** | 建议 **13 或至少 12（含 DT）** 后再开算法整合 |
| **C 语言** | [01 C](./01-c-language/) |

### 书的查阅顺序（⚠ 2026-09-11 修订：这是「卡住时先翻哪本」的顺序，不是学习主线）

> **08 / 09 已于 2026-09-10 去书本化**：目录是「要做出什么」，**不是「书的第几章」**。
> 下面这个顺序只在你要查书时才有意义——**主线是 [P5 动手清单](./projects/P5-raspberry-pi-embedded/)，
> 走一步、卡一步、查一步**。按书序从头通读是把主线让给书，正是当时重构要避免的事。

| 序 | 书目 | 内核基准 | 定位 | 怎么用 |
|----|------|----------|------|--------|
| **1a** | ***ARM Assembly Language*** — Smith | — | 汇编思维（可选） | [10/arm32-asm](./07-arm-architecture/arm32-asm/) |
| **1b** | **《ARM64体系结构编程与实践》** | — | AArch64 主书 | [10/aarch64-practice](./07-arm-architecture/aarch64-practice/) |
| **2** | ***Embedded Linux Primer*** — Hallinan | **2.6** | 概念模型："为什么" | 查 [08 · BOOK-MAP](./08-embedded-boot-build/_refs/BOOK-MAP.md) |
| **3** | ***Mastering Embedded Linux Programming*, 3rd** | 4.x/5.x | 全流程实操："怎么做" | 同上 |
| **4** | ***Linux Device Drivers Development*** — Madieu | 4.1–4.13 | **现代驱动主查** | 查 [09 · BOOK-MAP](./09-device-drivers-dt/_refs/BOOK-MAP.md) |
| **5** | ***Linux Device Drivers*, 3rd** — LDD3 | **2.6.10** | **只补原理，代码勿抄** | 同上 |

⚠️ **两条别踩：**

- **Primer（2.6）和 LDD3（2.6.10）都是 2005–2010 年代的内核**。取它们的**设计思想**，
  代码一律别抄——API 大面积变了。LDD3 的 18 章里真正值得回头精读的只有
  **Ch3 / 5 / 6 / 9 / 10 / 15**，Ch12(PCI) / 13(USB) / 16(块设备) / 17(网络) / 18(TTY) 对
  HFT + 嵌入式网关主线基本无用，硬啃是浪费时间。
- **构建主线是 Buildroot，不是 Yocto。** Yocto 是量产事实标准，但出第一个可启动镜像
  要数小时 + 几十 GB；Buildroot 几十分钟、概念栈与内核同构（Kconfig + make）。
  Yocto 等真要做量产镜像再说（MELP Ch6–8 留在 `_refs/`）。

**13–14 延续：** [P5 板级实战](./projects/P5-raspberry-pi-embedded/) · [11 飞控](./10-motion-control/)  
**设备树：** 并入 [09](./09-device-drivers-dt/)，不单开号。

### 严格顺序（文件夹级）

```
10  ARM / AArch64
 ↓
11  Primer（概念）→ MELP（实操）→ 构建工具链 / Buildroot
 ↓
12  驱动 + 设备树（Madieu 主查 · LDD3 补原理）
 ↓
13  无人机 / 网关项目实战
 ↓
14  PID · 电机 · 姿态 · 飞控调度
```

### 文件夹 ↔ 模块

| 文件夹 | 索引 |
|--------|------|
| **10** | [07-arm-architecture/](./07-arm-architecture/) |
| **11** | [08-embedded-boot-build/](./08-embedded-boot-build/) |
| **12** | [09-device-drivers-dt/](./09-device-drivers-dt/) |
| **13** | [10-motion-control/](./10-motion-control/) |

**13 子目录：** [Ch1 PID](./10-motion-control/chapter-01-pid-discrete-control/) · [Ch2 姿态/Kalman](./10-motion-control/chapter-02-attitude-kalman-imu/) · [Ch3 电机/ESC](./10-motion-control/chapter-03-motor-pwm-esc/) · [Ch4 Linux 对接](./10-motion-control/chapter-04-linux-drivers-integration/) · [Ch5 飞控调度](./10-motion-control/chapter-05-flight-control-scheduling/)

### 可直接复用（HFT 链 · 不用重学）

| 类别 | 来源模块 |
|------|----------|
| C / 指针 / 结构体 | [01](./01-c-language/) · [02](./02-computer-systems/) · [04](./03-linux-userspace-api/) |
| 进程 / VM / 中断 / 同步 | [07](./05-linux-kernel/) · [09](./06-linux-mm/) |
| 性能 / 绑核 / BPF | [06.6](./06.6.5-systems-performance/) · [06.7](./06.7-bpf-observability/) · [14](./14-hft-engineering/) |
| 网络 / 零拷贝思想 | [04/M4](./04-cpp/M4-cpp-network-programming/) · [12](./12-kernel-networking/) · [13](./13-dpdk/) |

### 岗位定位（支线完成后）

嵌入式 Linux · 车载 Linux · 工业网关 · **无人机飞控 / 运动控制**

### GitHub 简介表述

**English**

> My primary research interest lies in HFT quantitative-trading backend development. As a long-term secondary path, I also learn embedded Linux on the ARM-A platform. I implement self-coded PID control algorithms, motor-driver programming, IMU-sensor communication and flight-control scheduling logic, avoiding STM32-M4 bare-metal development, to build a self-developed drone project as an alternative-career track.

**中文**

> 核心主攻方向为高频量化（HFT）后端开发；同时拓展 ARM-A 平台下的嵌入式 Linux，自研实现 PID 控制算法、电机驱动、IMU 传感器通信与飞控调度逻辑，绕开 STM32-M4 单片机裸机开发，自研无人机项目，作为职业备选路线。
