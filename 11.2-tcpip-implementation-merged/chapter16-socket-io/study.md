# 第 16 章：插口 I/O —— 用户缓冲区与 mbuf 之间的拷贝税

> 按书节速记：[16.1 引言](16.1~16.3-引言-代码介绍-sockbuf.md#161-引言) · [16.2 代码介绍](16.1~16.3-引言-代码介绍-sockbuf.md#162-代码介绍) · [16.3 sockbuf](16.1~16.3-引言-代码介绍-sockbuf.md#163-sockbuf) · [16.4 写家族](16.4~16.6-writewritevsendtos-sendmsg-sendit.md#164-writewritevsendtosendmsg) · [16.5 sendmsg](16.4~16.6-writewritevsendtos-sendmsg-sendit.md#165-sendmsg) · [16.6 sendit](16.4~16.6-writewritevsendtos-sendmsg-sendit.md#166-sendit) · [16.7 sosend](16.7~16.9-sosend函数-readreadvrecvfromr-recvmsg.md#167-sosend-函数) · [16.8 读家族](16.7~16.9-sosend函数-readreadvrecvfromr-recvmsg.md#168-readreadvrecvfromrecvmsg) · [16.9 recvmsg](16.7~16.9-sosend函数-readreadvrecvfromr-recvmsg.md#169-recvmsg) · [16.10 recvit](16.10~16.14-recvit-soreceive函数-soreceive代码-select-小结.md#1610-recvit) · [16.11 soreceive](16.10~16.14-recvit-soreceive函数-soreceive代码-select-小结.md#1611-soreceive-函数) · [16.12 soreceive边界](16.10~16.14-recvit-soreceive函数-soreceive代码-select-小结.md#1612-soreceive-代码) · [16.13 select](16.10~16.14-recvit-soreceive函数-soreceive代码-select-小结.md#1613-select) · [16.14 小结](16.10~16.14-recvit-soreceive函数-soreceive代码-select-小结.md#1614-小结) · [QUICKREF §16](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`sys/socketvar.h`、`kern/uipc_socket.c`、`kern/uipc_syscalls.c`、`kern/uipc_mbuf.c`

## 本节核心目标

搞懂一件事：**一次 `write()` 或 `read()`，用户缓冲区和内核 mbuf 之间到底拷了几次**。插口层的核心就两个函数——`sosend`（出站）和 `soreceive`（入站），它们负责所有插口层与协议层之间的 I/O。对 HFT 来说，这一章是全卷最"值钱"的一章：每一笔行情/订单都要付这笔拷贝税，而零拷贝技术的全部动机就是消灭它。

---

<a id="ch16-sockbuf"></a>

## 1. sockbuf：每个插口的两个缓冲区

`struct socket` 里有两个 `struct sockbuf`——`so_snd` 和 `so_rcv`。它们不是"字节数组"，而是**mbuf 链的容器 + 流控计数器**：

| 字段 | 含义 | 谁改它 |
|------|------|--------|
| `sb_mb` | 指向 mbuf 链头（数据本体） | `sbappend` / `sbdrop` |
| `sb_cc` | 链中当前有效字节数 | 追加/丢弃时同步加减 |
| `sb_hiwat` | 高水位：最多允许多少字节 | `sbreserve`（建连时、setsockopt `SO_SNDBUF`/`SO_RCVBUF`） |
| `sb_lowat` | 低水位：低于它就不唤醒接收者 | setsockopt `SO_RCVLOWAT` |
| `sb_mbcnt` | 已分配给该缓冲的 mbuf 字节总量 | 分配/释放 mbuf 时 |
| `sb_mbmax` | `sb_mbcnt` 的上限 | 协议初始化时定 |
| `sb_flags` | `SB_WAIT`/`SB_SEL`/`SB_FLUSH` 等 | 等待/选择/冲刷路径 |
| `sb_timeo` | 阻塞超时（时钟滴答，0=无限） | `SO_SNDTIMEO`/`SO_RCVTIMEO` |
| `sb_sel` | `select` 用的 `selinfo` | `selrecord`/`selwakeup` |

**关键洞察**：`sb_hiwat` 限的是**数据量**，不是 mbuf 个数；`sb_mbmax` 才是 mbuf 数量上限。一个带 2KB 簇的 mbuf，`sb_cc` 可能只算 100 字节数据，但 `sb_mbcnt` 算整块簇。

### 新手易懂版

**生活类比**：sockbuf 像一个**传送带旁的暂存区**。
- `sb_mb` 是传送带上串起来的箱子（mbuf 链）；
- `sb_cc` 是"箱子里现在有多少货"；
- `sb_hiwat` 是"暂存区最多堆多少货，超了上游就停产（阻塞发送方）"；
- `sb_lowat` 是"货少到这个线以下，下游就先别叫醒（不唤醒接收方）"；
- `sb_mbmax` 是"箱子总数限制"，防止一个连接霸占所有箱子。

---

<a id="ch16-sosend"></a>

## 2. sosend：出站路径与拷贝点

八个写系统调用（`write`/`writev`/`sendto`/`sendmsg` 等）最终都汇到 `sosend`：

```text
write / writev / sendto / sendmsg
        │
        └─ sendit(so, uio, ...)             ← 把 iovec 攒成 struct uio
                ├─ uiomove(...)             ★ 用户缓冲区 → 内核 mbuf（拷贝点）
                └─ sosend(so, addr, uio, top, ...)
                        ├─ 检查 so_state（SS_CANTSENDMORE? SS_NBIO?）
                        ├─ 流控：sb_cc + 待发长度 > sb_hiwat → sbwait/tsleep
                        ├─ 按协议类型分两种缓存策略
                        └─ (*pr->pr_usrreq)(so, PRU_SEND, m, addr, ...) → 协议层
```

**两种缓存策略**（书 §16.7.1/16.7.2）：
- **可靠协议（TCP）**：数据拷进 mbuf 后**留在 `so_snd` 里直到被确认**，所以发送缓冲会长期占用；`sosend` 可能把用户数据分成多段，每段一个 mbuf 链。
- **不可靠协议（UDP）**：`so_snd` 基本只作临时中转，`sosend` 直接把 mbuf 链交给 `udp_output`，发完即释放，没有重传留份。

**非阻塞行为**：`SS_NBIO` 置位时，缓冲区满不睡眠，立刻返回 `EWOULDBLOCK`；阻塞时调 `sbwait`（内部 `tsleep`）等 `sbdrop` 后 `wakeup`。

---

<a id="ch16-soreceive"></a>

## 3. soreceive：入站路径与拷贝点

八个读系统调用（`read`/`readv`/`recvfrom`/`recvmsg`）汇到 `soreceive`：

```text
协议层 input → sbappend(&so->so_rcv, m)   ← 数据入接收缓存（无用户拷贝）
                     │  wakeup
                     ▼
read / recvfrom / recvmsg
        └─ recvit → soreceive(so, &from, uio, flags)
                ├─ 等待：sb_cc < sb_lowat 且阻塞 → sbwait
                ├─ 从 sb_mb 头取 mbuf
                ├─ uiomove(...)             ★ 内核 mbuf → 用户缓冲区（拷贝点）
                └─ sbdrop(&so->so_rcv, n)   ← 从缓存头部丢弃已消费的字节
```

**报文边界**（书 §16.11.4/16.11.5）：
- **有记录边界（UDP）**：`sbappendrecord` 挂 `M_EOR` 标记，一次 `recvfrom` 只返回一个数据报，不会把两个包拼起来。
- **无记录边界（TCP）**：字节流，`soreceive` 想读多少读多少，`recv` 返回量由用户 buffer 和当前 `sb_cc` 的较小者决定。

**带外数据**用 `sbinsertoob` 单独插到链头，`MSG_OOB` 读取；控制信息（如源地址）由 `sbappendaddr` 随数据一起入链。

---

<a id="ch16-select"></a>

## 4. select：不拷贝，但会睡

`select` 走 `soo_select` → `selscan` → `selrecord`；协议层状态变化时 `selwakeup`。它不搬数据，只回答"能不能读/写"。多个进程同时 select 同一 fd 时，`selinfo` 只能记一个等待者，冲突时只能广播唤醒所有等待者（书 §16.13）——这是惊群的早期形态。

---

<a id="ch16-hft"></a>

## 5. HFT 关联：拷贝次数与延迟账本

### 一次收发的拷贝账

| 阶段 | 函数 | 拷贝 | 典型成本 |
|------|------|------|----------|
| 网卡 → 内核 | 驱动 / `m_devget` | DMA 或 1 次（ch2） | 取决于是否 DMA 进簇 |
| 内核 → 用户（收） | `soreceive` 的 `uiomove` | **1 次** | 每字节过一遍 CPU |
| 用户 → 内核（发） | `sosend` 的 `uiomove` | **1 次** | 每字节过一遍 CPU |
| 内核 → 网卡 | `ether_output` | DMA 映射 | 通常无 CPU 拷贝 |

**结论**：传统 BSD socket 路径上，**每个方向至少 1 次用户态↔内核拷贝**（`uiomove`）。一收一发就是 2 次。行情几十万条/秒时，这笔拷贝直接变成微秒级延迟和 CPU 占用。

### 水位如何变成延迟

| 水位 | 低/高设置的影响 |
|------|----------------|
| `sb_hiwat` 太小 | 稍 burst 就 `sbwait`，发送方被睡醒-调度，抖动（jitter）放大 |
| `sb_hiwat` 太大 | 缓冲堆积，数据"存着不处理"，尾部延迟（tail latency）变高 |
| `sb_lowat` 太高 | 少量数据到达不唤醒 `soreceive`，小包被憋住 → 行情延迟 |
| `sb_lowat` = 1 | 每包都唤醒，延迟低但系统调用/上下文切换风暴 |

HFT 常见做法：调大 `SO_RCVBUF`/`SO_SNDBUF` 吸收突发，同时把 `SO_RCVLOWAT` 设为 1 让小包立即可见；再配合 `BUSY_POLL` 一类机制减少睡眠切换。

### 零拷贝为什么要绕过插口层

`uiomove` 的拷贝**在插口层内部**，只要还走 `sosend`/`soreceive` 就躲不掉。想真正零拷贝必须：
1. 让网卡 DMA 的缓冲区**直接映射到用户态**（AF_XDP UMEM / DPDK hugepage）；
2. 用户态自己解析协议、自己维护连接状态——**等于把 ch15~ch30 整条内核链搬走**；
3. 内核侧的 `sendfile`/`splice` 只是"数据不回用户态"，内核内部拷贝仍在，不是完整零拷贝。

**一句话**：插口层提供了通用而安全的抽象，代价是每包一次的拷贝；HFT 用"绕过内核网络栈"换延迟，本质是用通用性换确定性。

---

<a id="ch16-exam"></a>

## 6. 本章考点汇总

| 考点 | 内容 |
|------|------|
| 两个核心函数 | `sosend`（所有写调用汇入）、`soreceive`（所有读调用汇入） |
| sockbuf | `sb_mb` 链 + `sb_cc` + `sb_hiwat`/`sb_lowat` + `sb_mbcnt`/`sb_mbmax` |
| 拷贝点 | `uiomove`：用户 → mbuf（发）、mbuf → 用户（收），**每方向 1 次** |
| 缓存操作 | `sbappend`/`sbappendaddr`/`sbappendrecord` 追加；`sbdrop`/`sbflush` 丢弃 |
| 阻塞 | 满/空时 `sbwait`（`tsleep`），`SS_NBIO` 时返回 `EWOULDBLOCK` |
| 报文边界 | UDP 有 `M_EOR` 记录边界；TCP 是字节流 |
| select | `soo_select`→`selrecord`/`selwakeup`，不搬数据 |

### 易混淆陷阱

1. **`sb_cc` ≠ `sb_mbcnt`**：前者是有效数据字节数，后者是 mbuf/簇占用的内存字节数，带簇时差别巨大。
2. **`sb_hiwat` ≠ `sb_lowat`**：前者管"发送方还能不能塞"，后者管"接收方要不要叫醒"。
3. **可靠/不可靠协议的缓存语义不同**：TCP 发完还留份在 `so_snd` 等确认，UDP 交出去就释放。
4. **`uiomove` 才是拷贝点，`sbappend` 只是链接**：后者把已有 mbuf 挂到链上，不复制数据字节。

---

## 延伸阅读

- 节级：[16.7 sosend](16.7~16.9-sosend函数-readreadvrecvfromr-recvmsg.md#167-sosend-函数) · [16.11 soreceive](16.10~16.14-recvit-soreceive函数-soreceive代码-select-小结.md#1611-soreceive-函数)
- 上一章：[ch15 插口层](../chapter15-socket-layer/study.md) —— 这里建的 socket，本章开始搬数据
- mbuf 基础：[ch2 mbuf](../chapter02-mbuf/study.md) —— `uiomove` 写进去的就是 mbuf
- 选项入口：[ch17 SO_SNDBUF/SO_RCVBUF](../chapter17-socket-options/study.md)
- 一页速览：[QUICKREF 第 16 章](../QUICKREF.md)
