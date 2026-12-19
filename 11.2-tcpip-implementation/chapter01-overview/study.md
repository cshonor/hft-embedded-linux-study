# 第 1 章：概述

> 按书节速记：[1.1](1.1-introduction.md) · [1.2](1.2-source-code-presentation.md) · [1.3](1.3-history.md) · [1.4](1.4-apis.md) · [1.5](1.5-example-program.md) · [1.6](1.6-syscalls-library.md) · [1.7](1.7-network-implementation-overview.md) · [1.8](1.8-descriptors.md) · [1.9](1.9-output-processing.md) · [1.10](1.10-input-processing.md) · [1.11](1.11-overview-revisited.md) · [1.12](1.12-interrupt-levels.md) · [1.13](1.13-source-code-organization.md) · [1.14](1.14-test-network.md) · [1.15](1.15-summary.md) · [QUICKREF §1](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`sys/socket.h`、`sys/protosw.h`、`kern/uipc_socket.c`、`net/if.c`、`netinet/ip_input.c`

## 本节核心目标

先把全书地图铺开：**一个包从应用到网卡、从网卡到应用，究竟走过哪些层、在哪被拷贝、在哪个中断上下文里被处理**。本章不深抠任何单个函数，而是建立"端到端收发全景 + 中断级别"这两根骨架。后面 30 章都挂在这两根骨架上。

---

<a id="ch01-intro"></a>

## 1. 引言与历史（1.1、1.3）

### 为什么从全景开始

卷二讲的是"协议在内核里**真正**怎么跑"，不是卷一那种"协议规定怎么交互"。所以第一件事是认清实现载体：

| 维度 | 内容 |
|------|------|
| 实现版本 | 4.4BSD-Lite（1994），网络子系统代号 **Net/3** |
| 语言 | C，无面向对象，靠**结构体 + 函数指针**模拟对象 |
| 进程上下文 | 应用调用在**进程上下文**；收包在**中断/软中断上下文** |
| 数据载体 | **mbuf**（第 2 章），全栈通用 |

### 历史脉络（速记）

| 节点 | 意义 |
|------|------|
| 4.2BSD（1983） | 首次大面积发布 Socket API + TCP/IP |
| 4.3BSD | 补齐路由、TCP 性能改进 |
| 4.4BSD / 4.4BSD-Lite（1994） | 去掉 AT&T 受限代码；**Net/3** 成为 FreeBSD/NetBSD/macOS Darwin 的鼻祖 |

**HFT 关联**：我们今天在 macOS 上调 `setsockopt`、看 `mbuf`，语义源头就在这里。理解历史不是为了怀旧，而是为了知道"哪些设计是协议必然、哪些是 1994 年的时代局限"——比如 `splnet` 中断级后来被 Linux softirq/NAPI 取代。

---

<a id="ch01-api"></a>

## 2. 应用编程接口（1.4）

### Socket API 的分层位置

Socket 是**协议无关**的门面，协议相关的事交给下层 `protosw`。

| 系统调用 | 走向内核的哪一层 | 备注 |
|----------|------------------|------|
| `socket` | socket 层 → `pffindproto`/`pffindtype` 找 `protosw` | 创建 `socket` + 协议控制块 |
| `bind` / `connect` | socket 层 → `pr_usrreq(PRU_BIND/PRU_CONNECT)` | 地址绑定 |
| `send` / `sendto` | `sosend` → `pr_usrreq(PRU_SEND)` | 用户数据拷入 mbuf 的起点 |
| `recv` / `recvfrom` | `soreceive` ← socket 接收缓冲 | mbuf 拷回用户 |
| `setsockopt` | `sosetopt` → `pr_ctloutput` | 如 `TCP_NODELAY` |
| `close` | `pr_usrreq(PRU_CLOSE/PRU_DETACH)` | 释放控制块 |

### 数据结构分层（自顶向下）

| 层 | 核心结构 | 一句话 |
|----|----------|--------|
| 插口层 | `struct socket` | 系统调用的落点，持有收发缓冲 |
| 协议层 | `struct protosw` / `struct domain` | 协议分发表 + 协议族 |
| Internet 控制块 | `struct inpcb` | 本地/对端地址端口 |
| 接口层 | `struct ifnet` / `struct ifaddr` | 网卡抽象 + 地址 |
| 数据 | `struct mbuf` | 贯穿全栈的通用货币 |

### 新手易懂版

Socket 像"快递柜台"：你只管把单子（系统调用）递给柜台，柜台不关心走空运还是陆运（TCP/UDP），它按地址（协议族）把包裹转给对应的运输部门（`protosw`）。包裹统一用一种箱子装（mbuf），所以各个部门不用重新打包。

---

<a id="ch01-arch"></a>

## 3. 网络实现概述（1.7）

### 全景：四大块 + 一条数据通道

```text
 应用进程
    │  send() / recv()（系统调用，进程上下文）
    ▼
┌─────────────────────────────────────────────┐
│ 插口层 (socket)        sosend / soreceive   │  ← 用户缓冲 ↔ mbuf 拷贝点
├─────────────────────────────────────────────┤
│ 协议层 (protosw)   udp_output / tcp_output   │  ← 加/剥传输层首部
│                   ipintr / udp_input         │
├─────────────────────────────────────────────┤
│ 接口层 (ifnet)     ether_output / ether_input│  ← 加/剥链路层首部
└─────────────────────────────────────────────┘
    │  网卡驱动 / DMA
    ▼
  网线
```

### 三条要害

| 要害 | 说明 |
|------|------|
| 数据在层间**不换格式** | 全栈都是 mbuf 链，加首部就是挪 `m_data` 指针（第 2 章） |
| 输入与输出**不对称** | 输出是"调用链"一路向下；输入是"中断 + 排队 + 软中断"异步向上 |
| 层间靠**函数指针**解耦 | `pr_usrreq`、`if_output` 等，协议/驱动可插拔 |

### HFT 关联

- **延迟来源定位**：全景图就是"延迟地图"——每一层都可能加拷贝、加锁、排队。HFT 调优的本质是缩短这条链。
- **抓包点**：BPF tap 挂在接口层（第 31 章），正好在 `ether_input`/`ether_output` 附近，所以在 tcpdump 看到的时间戳最接近线上真实时刻。
- **旁路（bypass）**：DPDK/AF_XDP 之所以快，是因为把上图中"插口层 + 协议层 + 接口层"整段砍掉，用户态直接读写网卡。

---

<a id="ch01-output"></a>

## 4. 输出处理：mbuf 与发送路径（1.9）

### 完整调用链（以 UDP 为例）

| 步 | 函数 | 动作 | mbuf 变化 |
|----|------|------|-----------|
| ① | `sosend` | 把用户数据拷进 mbuf | `m_get` 分配，用户缓冲 → mbuf |
| ② | `udp_output` | 加 UDP 首部 | `m_prepend` 前插首部 |
| ③ | `ip_output` | 选路、加 IP 首部、校验和 | 前插 IP 首部，填目的地址 |
| ④ | `ether_output` | 加以太网首部、ARP 解析 | 前插 14 字节以太网首部 |
| ⑤ | `lestart`（驱动） | 交给网卡 DMA 发送 | mbuf 链交给硬件 |

### 输出侧的拷贝账

| 拷贝 | 位置 | HFT 含义 |
|------|------|----------|
| 用户 → 内核 | `sosend` | 一次拷贝，零拷贝方案要消灭它 |
| 首部前插 | `m_prepend` / `m_get` | 若 mbuf 头部无空间，可能重新分配 → 抖动 |
| 大包挂簇 | `m_get` + 簇 | 避免整包连续内存分配 |

**要点**：输出路径是**同步调用链**，应用调用 `sendto` 后会一路执行到驱动 `lestart`。这条链上任何一次 `m_pullup`/`m_prepend` 失败或重分配，都会变成延迟抖动。

---

<a id="ch01-input"></a>

## 5. 输入处理（1.10）

### 完整调用链（以 UDP 为例）

| 步 | 函数 | 所在上下文 | 动作 |
|----|------|-----------|------|
| ① | 网卡硬中断 | `splimp` | 驱动收帧 |
| ② | `ether_input` | `splimp` | 按以太网类型分用，把 mbuf 挂到 `ipintrq` |
| ③ | `schednetisr(NETISR_IP)` | `splimp` | 标记有 IP 包待处理 |
| ④ | `ipintr` | `splnet`（软中断） | 从 `ipintrq` 取包，按协议分用 |
| ⑤ | `udp_input` | `splnet` | 查 `inpcb`，把数据放 socket 接收缓冲 |
| ⑥ | `soreceive` | 进程上下文 | 唤醒应用，mbuf → 用户缓冲 |

### 输入侧的要害

| 要害 | 说明 |
|------|------|
| 两段式 | 硬中断只做"收帧 + 入队"，真正解析在软中断 `ipintr` 里 |
| 排队点 | `ipintrq` 是输入侧第一个队列，拥塞从这里开始 |
| 分用点 | `ether_input` 按链路层类型、`ipintr` 按 IP 协议号、`udp_input` 按端口，三次分用 |

### HFT 关联

- **首包延迟**：ARP 未解析时，输出链在 `ether_output` 处停顿等解析，这是"首包慢、后续快"的根因之一（第 21 章）。
- **软中断延迟**：从硬中断入队到 `ipintr` 真正跑，中间有调度延迟；NAPI/softirq 时代仍在优化这个问题。
- **抓包**：`bpf_tap` 在 `ether_input` 早期调用，能看到未经过协议栈的原始帧。

---

<a id="ch01-spl"></a>

## 6. 中断级别与并发（1.12）

### spl 机制速记

BSD 用"提升处理器优先级"做同步：`splX()` 把 CPU 提到某级别，屏蔽同级及以下中断；`splx(s)` 恢复。

| 级别（低→高） | 用途 | 是谁的上下文 |
|---------------|------|--------------|
| `spl0` | 正常进程 | 用户态 |
| `splsoftclock` | 软件时钟 | 定时器软中断 |
| `splnet` | **网络协议** | `ipintr` 等协议输入 |
| `splbio` | 块设备 I/O | 磁盘中断 |
| `splimp` | **网络接口** | 网卡硬中断、驱动 |
| `splclock` | 硬件时钟 | 时钟中断 |
| `splhigh` | 全部屏蔽 | 临界区 |

**关键顺序**：`splnet` < `splimp`。所以网卡硬中断（`splimp`）可以抢占正在跑的协议处理（`splnet`）——驱动能把新包塞进 `ipintrq`，而协议代码靠 `splnet` 保护队列不被同时改写。

### 为什么需要它

| 共享资源 | 保护方式 | 后果 |
|----------|----------|------|
| `ipintrq` 输入队列 | 操作前 `splnet()`，完事 `splx()` | 不加锁，靠中断屏蔽串行化 |
| 驱动发送队列 `if_snd` | `splimp()` | 防止硬中断和输出同时改队列 |
| 路由表 / PCB 表 | `splnet()` | 查询期间不被协议输入打断 |

### HFT 关联

| 场景 | 影响 |
|------|------|
| 中断上下文不能睡眠 | `ipintr` 里不能分配内存等待、不能阻塞 → 丢包而非等待 |
| 抢占抖动 | 时钟中断（`splclock`）能打断 `splnet`，引入微秒级抖动 |
| 现代对应 | Linux 用 softirq + NAPI + 自旋锁；DPDK 用轮询彻底消灭中断 |

**结论**：`splnet`/`splimp` 是"包在哪个上下文被处理"的历史答案。HFT 关心的"抖动从哪来"，根子就在这套中断优先级里。

---

<a id="ch01-source"></a>

## 7. 源代码组织（1.13）

| 目录 | 内容 | 本系列相关章 |
|------|------|--------------|
| `sys/` | 公共头文件：`mbuf.h`、`socket.h`、`protosw.h`、`domain.h` | 全篇 |
| `kern/` | 插口层与 mbuf：`uipc_socket.c`、`uipc_mbuf.c`、`uipc_domain.c` | 2、7、15–17 |
| `net/` | 接口层与通用网络：`if.c`、`if_ethersubr.c`、`if_loop.c`、`if_sl.c`、`route.c`、`radix.c`、`bpf.c` | 3–5、18–21、31 |
| `netinet/` | Internet 协议：`ip_input.c`、`ip_output.c`、`in.c`、`in_proto.c`、`udp_usrreq.c`、`tcp_*.c` | 6、8–14、22–30 |

**读法**：先按 `OUTLINE.md` 找章，再按目录反查文件；不要顺着源码文件顺序读。

---

<a id="ch01-exam"></a>

## 8. 本章考点汇总

| 考点 | 内容 |
|------|------|
| 数据载体 | 全栈统一用 **mbuf**，层间不换格式 |
| 输出链 | `sosend → udp_output → ip_output → ether_output → lestart`（同步调用链） |
| 输入链 | 硬中断 → `ether_input` → `ipintrq` → `ipintr`（软中断）→ `udp_input` → `soreceive` |
| 分用层级 | 链路类型（`ether_input`）→ IP 协议号（`ipintr`）→ 端口（`udp_input`） |
| 中断级 | `splnet`（协议）< `splimp`（接口）；靠优先级屏蔽做同步 |
| 上下文 | 输入处理在**中断/软中断上下文**，不能睡眠 |
| 目录 | `sys/` 头文件、`kern/` 插口、`net/` 接口、`netinet/` Internet 协议 |

### 易混淆陷阱

1. **`splnet` 与 `splimp` 谁高**：`splimp` 更高（网卡硬中断能抢占协议软中断）。记成"硬中断 > 软中断"。
2. **输入是同步还是异步**：输出是同步调用链；输入是"硬中断入队 + 软中断处理"两段式，二者不对称。
3. **`ipintr` 的运行上下文**：它在 `splnet` 软中断级，不是网卡硬中断里——硬中断里只跑驱动和 `ether_input` 的入队部分。
4. **Socket 层是否懂协议**：不懂。它只调用 `protosw` 里的函数指针，协议无关。

---

## 延伸阅读

- 节级：[1.9 mbuf 与输出处理](1.9-output-processing.md) · [1.12 中断级别与并发](1.12-interrupt-levels.md)
- 下一章：[ch02 mbuf](../chapter02-mbuf/study.md) —— 本章提到的数据载体，下一章彻底拆开
- 后续热路径：[ch08 IP](../chapter08-ip-protocol/study.md) · [ch23 UDP](../chapter23-udp/study.md)
- Linux 对照：[12-kernel-networking](../../12-kernel-networking/) —— `net_device` / softirq / NAPI
- 一页速览：[QUICKREF 第 1 章](../QUICKREF.md)
