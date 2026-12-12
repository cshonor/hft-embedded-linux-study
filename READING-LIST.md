# HFT 必读书目与章节精读清单

本清单锁定 **9 本**英文原版（含 CSAPP、TLPI，已剔除 *Programming Rust*），以及 **外部仓库书目**（PNP、UNP、TCP/IP），按 HFT 低延迟学习先后排序。

**总阅读顺序** → [HFT-READING-ROADMAP.md](./HFT-READING-ROADMAP.md) · **文件夹顺序** → [README.md](./README.md)

**按文件夹读：** `00`–`19` 技术模块 · **编号=读序** · 嵌入式 `07`–`10`（[§嵌入式](./READING-LIST.md#补充嵌入式-linux-支线07–11-文件夹)）

| 标签 | 含义 |
|------|------|
| **精读** | 与延迟、抖动、内存、网络、撮合直接相关 |
| **选读** | 有上下文价值，时间紧可后补 |
| **跳过** | 与 HFT 热路径无关 |

---

## 0. Learning eBPF — Liz Rice

> 笔记目录：[06.6-ebpf-foundation/](./06.6-ebpf-foundation/)

> eBPF 原理入门：map、验证器、程序/附加类型、libbpf + CO-RE 现代开发栈。
> **先于下面 ## 1 阅读**（技术前置：会写探针，再学观测什么）——也可以与 ## 1 平行，
> 但 ## 8（BPT）必须排在这两本之后（它是前两者的交汇应用）。

---

## 1. Systems Performance: Enterprise and the Cloud 2nd — Brendan Gregg

> 笔记目录：[06.6.5-systems-performance/](./06.6.5-systems-performance/)

> **建议前置：** [02-computer-systems](./02-computer-systems/) 地基篇（Ch4–6/8–9/12）+ [19-Hennessy](./15-computer-architecture/) Ch2。  
> 性能调优总纲：perf、NUMA、软中断、网卡调优 — **在懂 cache/进程/锁之后再读，事半功倍**。

| 章节 | 标签 | HFT 关联 |
|------|------|----------|
| Ch 1 简介 / Ch 2 方法论 | **精读** | USE/RED、延迟分解、perf 思维框架 |
| Ch 4 观测工具 | **精读** | 工具选型、采样 vs 跟踪 |
| Ch 6 CPU | **精读** | 调度、run queue、绑核、NUMA、context switch |
| Ch 7 Memory | **精读** | TLB、page fault、NUMA 本地性、THP |
| Ch 10 Network | **精读** | 软中断、NAPI、RSS、队列、网卡调优、TCP/UDP 栈 |
| Ch 13 perf / Ch 15 BPF | **精读** | 生产级 profiling 与 eBPF 观测 |
| Ch 3 OS / Ch 5 Applications | **选读** | 内核与用户态背景 |
| Ch 12 Benchmarking / Ch 14 Ftrace / Ch 16 Case Study | **选读** | 压测方法论、跟踪、案例 |
| Ch 8 File Systems / Ch 9 Disks / Ch 11 Cloud | **跳过** | 除非持久化日志/审计；云章节跳过 |
| 附录 A USE (Linux) / 附录 C bpftrace | **精读** | 速查清单与单行观测 |

**HFT 产出：** 建立「延迟从哪来 → 怎么量 → 怎么调」的总框架。

---

## 2. Linux Kernel Development 3rd — Robert Love

> 笔记目录：[05-linux-kernel/](./05-linux-kernel/) · 书本 [00_Book_3rd_Notes](./05-linux-kernel/)

> **推荐顺序：** [P3.5 BusyBox 极简 Linux](./projects/P3.5-busybox-minimal-linux/)（内核编译+rootfs 实操） → **书本通读** [00_Book_3rd_Notes](./05-linux-kernel/)。

> 内核调度、中断、CFS、CPU 隔离、绑核底层原理。

| 章节 | 标签 | HFT 关联 |
|------|------|----------|
| Ch 4 Process Scheduling | **精读** | CFS、RT 调度、`SCHED_FIFO`、CPU affinity |
| Ch 7 Interrupts and Bottom Halves | **精读** | 硬中断、软中断、延迟来源 |
| Ch 8 Deferred Work | **精读** | softirq、tasklet、workqueue 对抖动的影响 |
| Ch 9–10 Kernel Synchronization | **精读** | spinlock、preempt、RCU 基础 |
| Ch 10 Timers and Time Management | **精读** | hrtimer、时钟源、`CLOCK_MONOTONIC` |
| Ch 3 Process Management | **选读** | fork/线程模型背景 |
| Ch 11 Memory Management（概述） | **选读** | 为 Gorman 书铺垫，不深读 |
| Ch 12–18 VFS / Block / Page Cache | **跳过** | 交易热路径不走磁盘 |
| Ch 2 Getting Started / Ch 20 Patch | **跳过** | |

**HFT 产出：** 理解「绑核、隔离、中断」在内核里怎么实现。

---

## 2b. Understanding the Linux Kernel 3rd — Bovet & Cesati

> 笔记目录：[16-linux-kernel-deep/](./16-linux-kernel-deep/)

> **定位：** LKD **功能** ↔ 源码 **实现** 的桥梁（Linux 2.6 基线；概念对照 modern 5.x/6.x）。  
> **顺序：** `05` LKD 后 **选章精读**；VM 深潜仍交给 `06` Gorman。

| 章节 | 标签 | HFT 关联 |
|------|------|----------|
| Ch 2 内存寻址 / Ch 8–9 MM 与地址空间 | **精读** | 分页、页表 — 接 Gorman / CSAPP |
| Ch 4 中断 / Ch 5 同步 / Ch 7 调度 | **精读** | 延迟、绑核、runqueue 数据结构 |
| Ch 10 系统调用 | **精读** | 接 TLPI · P9 MikanOS Ch 20 |
| Ch 19 IPC / Ch 20 程序执行 | **选读** | 远期 IPC 模块铺垫 |
| Ch 12–18 VFS/块/Ext2 | **跳过** | 非热路径 |

**HFT 产出：** 读 `perf`/BPF 栈时能对应到内核真实数据结构与路径。

---

## 3. Understanding the Linux Virtual Memory Manager — Mel Gorman

> 笔记目录：[06-linux-mm/](./06-linux-mm/)

> Linux 虚拟内存、slab、THP、NUMA 内存、伪共享，内存池/订单簿优化。

| 章节 | 标签 | HFT 关联 |
|------|------|----------|
| Ch 2 描述物理内存 / Zones / NUMA | **精读** | 本地内存分配、跨 NUMA 代价 |
| Ch 3 页表管理 / TLB / 大页 | **精读** | TLB miss 对热路径影响；见 note-透明大页THP |
| Ch 8 Slab / Slub 分配器 | **精读** | 内核/用户态内存池设计参照 |
| Ch 4 进程地址空间 | **选读** | mmap、缺页 fault |
| Ch 6 物理页分配 / Ch 10 页框回收 | **选读** | 预分配策略；避免运行时回收抖动 |
| Ch 12 共享内存 | **选读** | 跨进程共享订单簿场景 |
| Ch 1 简介 | **选读** | VM 子系统总览 |
| Ch 5/7/9/11/13/14 | **跳过** | 启动分配器、vmalloc、高端内存、Swap、OOM |
| 附录 B/C/D/H | **选读** | 对应章节的内核代码走读 |

**HFT 产出：** 订单簿/内存池布局、NUMA 绑内存、伪共享（配合 Hennessy Ch2）的理论依据。

---

## 7. The Linux Programming Interface — Michael Kerrisk

> 笔记目录：[03-linux-userspace-api/](./03-linux-userspace-api/) · 章节裁剪 → [OUTLINE.md](./03-linux-userspace-api/OUTLINE.md)

> **定位：** Linux **用户态** syscall 全书 — 衔接 `05` LKD（内核里怎么实现）与 [04/M4](./04-cpp/M4-cpp-network-programming/) PNP / `03.5` UNP（网络实战）。  
> **推荐顺序：** `06` Gorman 之后 → **TLPI** → P9 自制系统 → 网络段。

| 章节 | 标签 | HFT 关联 |
|------|------|----------|
| Ch 2 系统调用 API | **精读** | errno、用户/内核边界 |
| Ch 6 进程 | **精读** | `fork`、进程模型 |
| Ch 20–21 信号 | **精读** | `sigaction`、热路径屏蔽 |
| Ch 34–37 优先级 / 调度 | **精读** | `SCHED_FIFO`、nice |
| Ch 49 内存映射 | **精读** | `mmap`、共享内存、大页 |
| Ch 29–30 线程 | **精读** | pthread、同步 baseline |
| Ch 58–61 Socket | **精读** | 非阻塞、socket 选项 |
| **Ch 63 备选 I/O** | **精读** | **epoll** — 多路行情 |
| Ch 64 高级 I/O | **选读** | `eventfd`、`timerfd` |
| Ch 50 虚拟内存操作 | **选读** | `mlock` 防 swap |
| Ch 44–48 / 51–55 IPC | **选读** | 管道、POSIX shm |
| 文件属性、凭证、大部分 IPC 细节 | **跳过** | 非热路径 |

**HFT 产出：** 读懂 `epoll_wait`、`mmap`、`mlock`、RT 调度 — PNP/UNP 实验的 Linux 底座。

---

## 4. Linux Kernel Networking — Rami Rosen

> 笔记目录：[12-kernel-networking/](./12-kernel-networking/)

> 内核 TCP/UDP/IGMP/NAPI/RSS，交易所 UDP 组播内核实现，对接 UNP。

| 章节 | 标签 | HFT 关联 |
|------|------|----------|
| Ch 11 第 4 层协议（TCP/UDP/Socket/sk_buff） | **精读** | 对照 UNP 之下发生了什么 |
| Ch 14 高级主题（NAPI/softirq/RSS/RPS/XPS） | **精读** | 收包延迟、多队列绑核 |
| 组播 / IGMP | **精读** | 见 [note-组播IGMP.md](./12-kernel-networking/note-组播IGMP.md) |
| Ch 4–5 IPv4 / 路由 | **选读** | 托管/共置网络 |
| Ch 3 ICMP / Ch 7 邻居子系统 | **选读** | 排查网络 |
| Ch 13 InfiniBand | **选读** | RDMA/共置低延迟 |
| Ch 1 简介 / 附录 A–B | **选读** | 背景与 API 速查 |
| Ch 2 Netlink / Ch 8 IPv6 / Ch 9 Netfilter / Ch 10 IPsec / Ch 12 无线 | **跳过** | HFT 通常旁路或不用 |

**HFT 产出：** 从网卡 DMA → NAPI → 用户态 socket 的完整内核路径；与 UNP、DPDK 对照。

---

## 12. DPDK — 用户态旁路网络（官方文档 + 本仓库笔记）

> 笔记目录：[13-dpdk/](./13-dpdk/)

> **网络栈闭环最后一环：** 内核协议原理（04）→ Socket API（05）→ 内核实现（06）→ **用户态旁路（12）**。与 UNP/TCP/IP **并行互补**，不是重复。

| 主题 | 标签 | HFT 关联 |
|------|------|----------|
| EAL、大页、NUMA、lcore 绑定 | **精读** | DPDK 环境基础 |
| mbuf、mempool、ring | **精读** | 预分配、零 malloc 热路径 |
| PMD、poll mode、rx/tx burst | **精读** | 轮询收包 vs NAPI |
| 零拷贝、UIO/VFIO | **精读** | 旁路内核栈原理 |
| UDP 组播行情接入 | **精读** | 交易所行情主路径 |
| OpenOnload / RDMA 对比 | **选读** | 方案选型（见 [15-Advanced/note-openonload-rdma对比](./13-dpdk/02-Advanced-Book/notes/note-openonload-rdma对比.md)） |
| Crypto / Eventdev 等 | **跳过** | 非行情热路径 |

**HFT 产出：** 理解内核栈 vs DPDK 旁路取舍；组播行情最小工程见 `01-Intro-Book/code/mcast-minimal/`。

**交叉阅读：** [README.md](./README.md) · 对照 [12-UNP](./03.5-unix-network-api/) · [02-CSAPP Ch6/Ch11](./02-computer-systems/)

---

## 5. Computer Architecture: A Quantitative Approach 6th — Hennessy & Patterson

> 笔记目录：[15-computer-architecture/](./15-computer-architecture/)

> CPU 缓存、MESI、NUMA 访存、流水线，无锁代码硬件优化依据。

| 章节 | 标签 | HFT 关联 |
|------|------|----------|
| Ch 2 存储器层次结构设计 | **精读** | Cache line、MESI、false sharing、NUMA |
| Ch 5 线程级并行 / 内存一致性 | **精读** | 无锁、memory order、store buffer |
| Ch 1 量化设计与分析基础 / Roofline | **选读** | 性能上限直觉 |
| Ch 3 指令级并行（分支预测等） | **选读** | 热循环微优化 |
| 附录 B/C、在线附录 L | **选读** | 存储层次/流水线/地址转换复习 |
| Ch 4 SIMD/GPU / Ch 6–7 仓储·领域架构 | **跳过** | 除非 SIMD 行情解析 |
| 在线附录 D/E/G–K/M | **跳过** | 非 HFT 热路径 |

**HFT 产出：** 无锁队列、订单簿数组布局、cache-line padding 的硬件依据。

---

## 6. Computer Systems: A Programmer's Perspective 3rd — Bryant & O'Neill

> 笔记目录：[02-computer-systems/](./02-computer-systems/)

> **HFT 分两遍读：** **① 地基篇（SysPerf 之前）** — 程序如何在硬件上跑；**② 网络篇（阶段 5）** — Ch10–11 衔接 UNP。Hennessy 理论 → CSAPP 程序员落地。

| 章节 | 标签 | HFT 关联 |
|------|------|----------|
| Ch 1 A Tour of Computer Systems | **选读** | 程序生命周期、Amdahl 定律 |
| Ch 3 Machine-Level Programs | **选读** | 热路径反汇编、栈帧 |
| Ch 4 Processor Architecture | **精读** | 流水线、冒险、分支预测 |
| Ch 5 Optimizing Program Performance | **精读** | 编译优化、循环、消除内存引用 |
| **Ch 6 The Memory Hierarchy** | **精读** | 局部性、Cache 行、伪共享 |
| **Ch 9 Virtual Memory** | **精读** | 页表、TLB、mmap、大页 |
| Ch 10 System-Level I/O | **选读** | epoll、非阻塞 I/O |
| **Ch 11 Network Programming** | **精读** | Socket、TCP/UDP、并发服务器 |
| **Ch 12 Concurrent Programming** | **精读** | 线程、互斥、无锁铺垫 |
| Ch 2 Information Representation | **跳过** | 除非做二进制协议解析 |
| Ch 7 Linking / Ch 8 ECF | **选读→地基** | Ch8 进程/syscall/信号 — **SysPerf 之前建议读**；Ch7 链接非热路径 |

**HFT 产出：** 从程序员角度落地 Hennessy 的缓存/一致性理论；并发与网络编程直接对接引擎开发。

---

## 7. Trading and Exchanges — Larry Harris

> 笔记目录：[19-markets-microstructure/](./19-markets-microstructure/)  
> **配套练手：** [22-practice-go-dex/](./19-markets-microstructure/00-practice-go-dex/)（Go LOB/DEX · 理论 `chapter-*.md` + 实践 `notes/`/`code/` 分离）

> 市场微观、LOB、交易所撮合、机房托管，HFT 业务基石。

| 章节 | 标签 | HFT 关联 |
|------|------|----------|
| 市场结构 / 交易功能 / 参与者 | **精读** | HFT 在生态中的位置 |
| **订单 / 订单类型 / LOB** | **精读** | 订单簿、撮合逻辑业务基础 |
| 交易规则 / 透明度 / 监管（概述） | **选读** | 合规边界 |
| 经纪 / 清算 / 结算 | **选读** | 实盘对接需要时再读 |
| 估值 / 组合管理 | **跳过** | 偏 buy-side PM，非 HFT 核心 |

**HFT 产出：** 读 LOB 代码、设计撮合/做市策略时的业务语言。

---

## 8. BPF Performance Tools — Brendan Gregg

> 笔记目录：[06.7-bpf-observability/](./06.7-bpf-observability/)

> eBPF、XDP 小包过滤、内核观测。**紧接 [## 0 Learning eBPF](./06.6-ebpf-foundation/) 与 [## 1 Systems Performance](./06.6.5-systems-performance/) 阅读**（Gregg 性能双书第二本；前两者的交汇应用，不必等内核/网络全书）。

| 章节 | 标签 | HFT 关联 |
|------|------|----------|
| Part I Ch 1–2 简介 / 技术背景 | **精读** | BPF/eBPF、kprobes/uprobes/火焰图 |
| Part I Ch 4–5 BCC / bpftrace | **精读** | 工具链快速上手 |
| Part II Ch 6 CPU | **精读** | off-CPU、run queue、抖动定位 |
| Part II Ch 10 网络 | **精读** | 套接字延迟、TCP/UDP 重传丢包 |
| XDP / tc-BPF | **精读** | 见 [note-XDP与tc-BPF.md](./06.7-bpf-observability/note-XDP与tc-BPF.md)；vs DPDK |
| Part II Ch 7 内存 / Ch 13–14 应用·内核 | **选读** | alloc、fault、调度唤醒 |
| Part I Ch 3 / Part III Ch 17–18 | **选读** | 方法论、排障技巧 |
| 附录 A/B bpftrace 单行/备忘单 | **精读** | 现场速查 |
| Part II Ch 8–9 文件系统/磁盘 / Ch 11–12 安全/语言 / Ch 15–16 容器/虚拟化 | **跳过** | HFT 热路径无关 |

**HFT 产出：** 生产环境 eBPF 观测；与 DPDK 文档配合做「内核栈 vs 用户态旁路」对比。

---

## 9. HFT 原版专题书目（7 本）

> **本节已迁至 [`14-hft-engineering/README.md`](./14-hft-engineering/README.md#hft-原版专题书目7-本)**
> —— 含 Donadio（**= 该模块原书**）、Ghosh、Williams、Aldridge、Cartea、Lewis 的章节级裁剪，
> 以及**笔记 chN ↔ 原书 ChM 对照表**。集中在 `14` 模块维护，此处只留索引，避免两处重复。


## 外部书目（笔记在另一仓库 · 本仓库仅索引）

| 外 | 书目 | 索引 | 插入顺序 |
|----|------|------|----------|
| 外C | C++ 学习链（01–10，笔记已入本仓） | [04-cpp/](./04-cpp/)（源自 [cpp-learning-notes](https://github.com/cshonor/cpp-learning-notes)） | **`03` 之后、`04` C++ 之前**（Modern C++）；**`14` HFT 前**（并发 + 对象模型） |
| 外P | 陈硕 PNP / muduo 实战 | [04-cpp/M4-cpp-network-programming/](./04-cpp/M4-cpp-network-programming/) · [PNP 笔记](https://github.com/cshonor/Computer-Networking/tree/main/PNP) | **`04` C++ M1 之后** |
| 外B | UNIX Network Programming Vol.1 — Stevens | [03.5-unix-network-api/](./03.5-unix-network-api/) · [笔记](https://github.com/cshonor/Computer-Networking/tree/main/UNP_Vol1) | PNP **之后** |
| 外A | TCP/IP Illustrated Vol.1 — Stevens | [11-tcpip-protocols/](./11-tcpip-protocols/) · [笔记](https://github.com/cshonor/Computer-Networking/tree/main/TCP-IP-Volume1-Protocols) | UNP **之后**，Rosen **之前** |
| 外A2 | TCP/IP Illustrated Vol.2 — Wright & Stevens（实现，4.4BSD/Net/3） | [11.2-tcpip-implementation/](./11.2-tcpip-implementation/)（31 章笔记已入本仓） | 卷一 **之后**，Rosen **之前**（先懂协议、再看 BSD 代码、再看 Linux） |

> **不要整本迁入本仓库**（卷二例外：31 章实现笔记已在本仓 `11.2/`，为卷一协议笔记的配套）。分工：**PNP** = 动手实验；**UNP** = API；**TCP/IP 卷一** = 协议；**TCP/IP 卷二** = BSD 实现；**Rosen** = Linux 内核实现。详见 [HFT-READING-ROADMAP.md](./HFT-READING-ROADMAP.md)。

---

## 补充：编译器 / LLVM / 虚拟机（已拆出为独立仓库）

> 2026-12-12，原 `20-compilers-llvm` 模块已**整体拆出**为与 hft 平级的独立仓库
> **[`20-compilers-llvm`](../20-compilers-llvm/README.md)**（529 文件 / 418 md / 104 html，含 10 个提交的独立历史）。
> 主体 [`06_Compilers-and-LLVM-Learning/`](../20-compilers-llvm/06_Compilers-and-LLVM-Learning/README.md)
> 是 5 本子书 / 412 篇逐节笔记，`01`–`03` 是 C++ 侧 LLVM 工程任务节点。
> 本仓不再收录该主题；做虚拟机（`c-vm-lab`）需要编译前端与 IR 知识时到该仓库取用。
> 两侧用跨仓相对链接互链（两仓平级），本仓书单 / 站点已下架对应条目。

---

## 补充：用户态调试（`03.6` 文件夹）

> 笔记目录：[03.6-userspace-debugging/](./03.6-userspace-debugging/) · 模块定位与参考书目：[模块 README](./03.6-userspace-debugging/README.md) · **两层导航 ＋ 18 章 ↔ 7 章双向映射 → [BOOK-MAP.md](./03.6-userspace-debugging/BOOK-MAP.md)**

> **主书：《高效 C/C++ 调试》**（严琦、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717）。中文原创、现代，覆盖 ASan / rr / eBPF / perf / strace / Core Analyzer / GDB Python 扩展；命令权威由 GDB、LLVM Sanitizer、valgrind、strace、perf、rr 官方手册补。
> **两层结构（物理拆分，两根轴都真写笔记）**：[`book/`](./03.6-userspace-debugging/book/) 按主书官方目录 **1–18 章**写 18 章 / 84 篇逐小节笔记，是**新手系统主线**（逐章索引与两遍法见 [book/README.md](./03.6-userspace-debugging/book/README.md)）；[`symptom/`](./03.6-userspace-debugging/symptom/) 是原来按「症状」组织的 7 章（37 篇深度笔记 + 7 套 `code/` 实验，崩溃 / 内存 / 并发 / 行为 / 性能 / 实战），**程序出问题时反查工具**。原来 7 章用 `git mv` 整体搬入子目录、实验逻辑零改动；11 个实战故事归位与「书里没有、模块补了什么」集中在 `BOOK-MAP.md`，此处不重复，避免两处维护。
> **裁剪摘要：** 🔴 精读 10 章（`1/3/5/6/7/8/10/12/14/18`）· 🟡 选读 4 章（`2/9/11/16`）· ⚪ 跳读 4 章（`4/13/15/17` —— C++ 对象布局 / 崩溃上报 / 协程 / 容器，对纯 C 嵌入式与 HFT 主线冗余）· 附录 A/B/C 全跳。

**HFT 产出：** 崩溃（core + gdb）、内存（ASan / valgrind）、并发（TSan / rr）、行为（strace）、性能（perf）五类症状的分诊与工具选型 —— 直接支撑[能力阶梯 L0–L5 的「调试技术」列](./README.md)，这也是「正确性 → 性能 → 持续观测」三层顺序的第一层。

---

## 补充：C++ 学习链（`04` 文件夹）

> 笔记正文：[04-cpp/](./04-cpp/)（自 [cpp-learning-notes](https://github.com/cshonor/cpp-learning-notes) 复制）· 里程碑：[OUTLINE.md](./04-cpp/OUTLINE.md)

> **插入位置：** **`03` TLPI / P9 自制 OS 之后** → **`04` C++** → **04/M4 PNP** → … → **`14` HFT**

| 里程碑 | 本目录 | 标签 | 何时读 |
|--------|--------|------|--------|
| M0 语法扫盲 | [04-C++Primer](./04-cpp/M0-entry-syntax/01-C++Primer/) | 🟡 选读 | 与 **01 CSAPP** Ch3–5 并行 |
| M1 Modern C++ | [04-Effective-Modern-C++](04-cpp/M1-modern-cpp/01-Effective-Modern-C++) | 🔴 必读 | **12 PNP 之前** |
| M2 对象模型 + M3 并发 | [04-Cpp-Object-Model](04-cpp/M2-object-model/01-Cpp-Object-Model) · [04-Cpp-Concurrency](04-cpp/M3-concurrency/01-Cpp-Concurrency) | 🔴 必读 | **14 HFT 之前** |
| M5/M6 STL / Effective | [02–06](./04-cpp/M5-STL/) · [老 Effective](./04-cpp/M6-Classic-Effective/) | 🟡 选读 | PNP / HFT 期间穿插 |
| M7 C++17/20 | [04-C++17](04-cpp/M7-advanced-standards/01-C++17-The-Complete-Guide) · [04-C++20](04-cpp/M7-advanced-standards/02-C++20-The-Complete-Guide) | 🟡 选读 | **18 之后** |

**HFT 产出：** 能读 muduo / HFT 引擎源码；RAII、移动语义、线程同步不再卡脖子。

---

## 补充：陈硕 PNP / muduo 实战（04/M4 模块）

> 笔记目录：[04-cpp/M4-cpp-network-programming/](./04-cpp/M4-cpp-network-programming/) · 外部 [PNP/](https://github.com/cshonor/Computer-Networking/tree/main/PNP)

> **插入位置：** **`04` C++（至少 M1）之后**、`03.5` UNP 之前

| 主题 | 标签 | HFT 关联 |
|------|------|----------|
| epoll / 多路复用实验 | **精读** | 多路行情接入骨架 |
| 粘包 / 缓冲区 | **精读** | 二进制协议解析 |
| muduo Reactor | **选读** | 线程 + event loop |
| TTCP / Netcat | **选读** | RTT 粗测、排查工具 |

---

## 补充：DPDK 官方文档 + 实体书（`13` 文件夹）

| 资料 | 本仓库入口 | 用途 |
|------|-----------|------|
| **DPDK Programmer's Guide** | [13-dpdk/](./13-dpdk/) | 用户态轮询、PMD、mbuf、零拷贝旁路 |
| **① 《深入浅出 DPDK》** | [15-Intro-Book/notes/](./13-dpdk/01-Intro-Book/notes/) · [note-DPDK实体书递进](./13-dpdk/01-Intro-Book/notes/note-DPDK实体书递进.md) | **先读** — 建立旁路认知（配 chapter-01–04） |
| **② 《Linux 高性能网络详解》** | [15-Advanced-Book/notes/](./13-dpdk/02-Advanced-Book/notes/) | **后读** — DPDK/RDMA/XDP 深度与选型 |
| **DPDK Sample Applications** | [15-Intro/code/mcast-minimal/](./13-dpdk/01-Intro-Book/code/mcast-minimal/) | 组播最小工程参考 |
| **OpenOnload / RDMA** | [15-Advanced/note-openonload-rdma对比](./13-dpdk/02-Advanced-Book/notes/note-openonload-rdma对比.md) | 方案对比 |
| **RDMA 规范** | https://www.infinibandta.org/ | RoCE 部署背景 |
| **Linux RDMA 文档** | https://www.kernel.org/doc/html/latest/infiniband/ | ibverbs、rdma_cm |

**建议顺序：** `12` Rosen → **① 深入浅出 DPDK** ∥ 官方 doc → **② Linux 高性能网络详解** ∥ RDMA/XDP 笔记。
**触发条件：** `01`/`02` 打底 + perf 确认网络是瓶颈后再开实体书（见 note）。

---

## 补充：自制系统动手（P9 项目）

> 笔记目录：[projects/P9-os-from-scratch/](./projects/P9-os-from-scratch/)

> **插入位置：** `03` TLPI 之后、04/M4 PNP 之前。

| 子模块 | 参考 | 标签 | HFT 关联 |
|--------|------|------|----------|
| [thirty-days-os](projects/P9-os-from-scratch/thirty-days-os-essentials) | 《30 天自制操作系统》 | 🟡 选读 | BIOS/实模式启蒙 — 对照 LKD |
| [mikanos](./projects/P9-os-from-scratch/mikanos/) | 《ゼロからの OS 自作入門》MikanOS | 🟡 选读 | UEFI/64位/分页/syscall — 现代 OS 互补 |

**HFT 产出：** 把「绑核、syscall、cache 类比」从读者变成作者；时间紧可后补，与 `05`/`06` 概念课并行。

---

## 与 `14-hft-engineering` 章节映射

| 仓库章节 | 主要参考书 | 补充资料 |
|----------|------------|----------|
| ch01 高频交易基础与生态 | Harris | — |
| ch02 交易所架构与撮合原理 | Harris | Rosen（组播行情） |
| ch03 订单簿深度与行情解析 | Harris | Gorman、CSAPP Ch6 |
| ch04 硬件选型与服务器配置 | Hennessy Ch2/Ch5 | Gregg SysPerf Ch6、CSAPP Ch4/Ch6 |
| ch05 操作系统内核极致调优 | Love Ch4/7–10 | Gregg SysPerf Ch6–7 |
| ch06 低延迟网络与协议优化 | Rosen + **13 DPDK** | [12 PNP](./04-cpp/M4-cpp-network-programming/)、CSAPP Ch11、**06.7 BPF Ch10** |
| ch07 无锁数据结构与内存布局 | Hennessy Ch2/Ch5 | Gorman、CSAPP Ch6/Ch12、CSAPP Ch4 |
| ch08 超低延迟核心引擎开发 | Love + Gorman + Hennessy | CSAPP Ch5/Ch12、**13 DPDK** |
| ch09 延迟测量与基准压测 | Gregg SysPerf + **06.7 BPF** | **13 DPDK** testpmd |
| ch10 风控合规与滑点控制 | Harris（监管/规则） | — |
| ch11 实盘上线与运维进阶 | Gregg BPF | **13 DPDK** / OpenOnload / RDMA 对比笔记 |
| ch12 高频做市与套利策略 | Harris | — |

---

## 阅读节奏总览

> 与 [README.md](./README.md) 对齐。

```
L0  00 数字逻辑/CPU
    ↓
L1  01 C → 02 计算机系统
    ↓
L2  03 用户态 → P9 自制 OS / 04 C++
    ↓
L3  05 内核 + 06 MM
    ↓
L4a 07–09 嵌入式（可选） ‖ L4b 11–14 网络 → 14–15 性能 → 14 HFT
    ↓
L5  拓展 19 · 20 · 21 · 22 ·（兴趣）11
```

→ 嵌入式支线详情：[HFT-READING-ROADMAP §六](./HFT-READING-ROADMAP.md#六嵌入式-linux-支线07–10)

---

## 补充：嵌入式 Linux 支线（`07`–`10` 文件夹）

> **定位：** **第二职业退路**（飞行器 / 网关 / 车载）；**主线仍是 HFT**。  
> **范围：** 仅 **ARM-A + 嵌入式 Linux** — **排除** STM32 / MCU 裸机 / FreeRTOS 飞控 / PCB。  
> **顺序：** `07 → 08 → 09`（`10` 业余；原实战已并入 [P5](./projects/P5-raspberry-pi-embedded/)）· 建议 Phase4 后再开。

| 文件夹 | 定位 | 索引 |
|--------|------|------|
| **00** 数字逻辑/CPU | 硬件地基（Phase1） | [00-digital-logic-cpu/](./00-digital-logic-cpu/) |
| **07** ARM | Smith · 《ARM64体系结构编程与实践》 | [07-arm-architecture/](./07-arm-architecture/) |
| **08** 构建 | Primer → MELP | [08-embedded-boot-build/](./08-embedded-boot-build/) |
| **09** 驱动+DT | Madieu → LDD3（按需） | [09-device-drivers-dt/](./09-device-drivers-dt/) |
| **10** 运动控制 | PID / Kalman | [10-motion-control/](./10-motion-control/) |

**可复用 HFT 链：** C · 用户态/内核 · 06.6–06.7 性能/BPF · 13 DPDK · 14 HFT 与 **PREEMPT_RT / 绑核**。


---

## 附录：按主题查，该翻经典模块还是 `.5` 补丁层

> 30 个高频主题全量扫描后的结论：**绝大多数主题主场清晰**，少数几处已用双向链接打通。
> 查东西按这张表走，不用两层都翻。

| 主题 | 主场（查这里） | 另一侧的情况 |
|------|--------------|------------|
| qspinlock | **05.5** 专题 | `05` Ch10.2 有 55 处（自旋锁章节必然要讲）— **双向已通** |
| maple tree / XArray | **06.5** 专题 | `05` Ch6.6 只讲**选型维度**（46 / 33 处）— **双向已通** |
| per-VMA lock | **06.5** 专题 | `05` Ch9.6 只讲**争用测量** — **双向已通** |
| memblock | **06.5** | ⚠️ 见下方警示 — **双向已通** |
| SLUB | **06.5** | `05` Ch12.7 讲原理与接口（47 处），`06` 也有 93 处 — **双向已通** |
| folio | **06.5**（4 个专题） | `06` 有 147 处但**全分散顺带提及**（无单篇 ≥20）→ 健康分工 |
| THP | **`06` Ch3 专题** | 06.5 无专题（仅 4 处提及），原书也未专章 |
| MGLRU / DAMON / zswap / PSI | **06.5**（专题） | `06` 仅顺带提及 |
| EEVDF 调度 | **05.5**（82 处） | `05` 10 处 |
| XDP / AF_XDP / page_pool | **12.5**（1734 / 240 / 231） | `12` 仅个位数（原书基于 3.x，早于 XDP） |
| NAPI | **12.5**（02 / 03 专题） | `12` 有 36 处 |
| nftables / tc-BPF | **12.5**（85 / 82） | `12` 有 8 / 0 |
| io_uring | **12.5**（121） | `05` 有 84 处（作为 syscall 演进提及） |

> ⚠️ **最容易踩的一个**：`06` Ch5「启动内存分配器」原书讲的是 **bootmem**，而 bootmem 在 **v4.x 后已彻底移除**。
> 想查取代它的 `memblock` 要去 **06.5**；`06` 那章里的 156 处 memblock 属于「旧书章节的现代补充」，不是主场。
>
> 🔑 **判定「撞车」的方法**：看**有没有专题文件**，不是看关键词总命中次数。
> 例如 folio 在 `06`（147）与 `06.5`（179）总数接近，看似最大重叠，
> 实际 `06.5` 有 4 个专题而 `06` 里**没有任何单篇 ≥20 次** —— 这是健康分工，不是重复。
