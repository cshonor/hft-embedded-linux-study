# 第 2 章：mbuf —— 存储器缓存（Memory Buffers）

> 按书节速记：[2.4 mbuf 结构](2.4~2.9-mbuf结构-m_devget与m_pullup-m_copy与簇引用计数.md#24-mbuf-结构) · [2.6 m_devget 与 m_pullup](2.4~2.9-mbuf结构-m_devget与m_pullup-m_copy与簇引用计数.md#26-m_devget-与-m_pullup) · [2.9 m_copy 与簇引用计数](2.4~2.9-mbuf结构-m_devget与m_pullup-m_copy与簇引用计数.md#29-m_copy-与簇引用计数) · [QUICKREF §2](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`sys/mbuf.h`、`kern/uipc_mbuf.c`

## 本节核心目标

搞懂一件事：**内核用什么数据结构装一个网络包**。mbuf 是 Net/3 整个协议栈的"通用货币"——从网卡 DMA 到插口缓冲，所有数据都以 mbuf 链形式流动。理解它，才能理解后面 `m_pullup` 为什么要拷贝、零拷贝为什么难。

---

<a id="ch02-why"></a>

## 1. 为什么不是一段连续内存

### 战略意义

网络包大小从几十字节（ACK）到 64KB（大块数据）不等，且协议栈要**逐层加/剥首部**。若每层都分配/拷贝一整块连续内存，代价不可接受。mbuf 的设计目标：

| 目标 | 手段 |
|------|------|
| 小包省内存 | **128 字节**固定大小 mbuf |
| 大包不浪费 | 挂接 **2KB 簇（cluster）**，用引用计数共享 |
| 首部易加/剥 | 数据指针 `m_data` 在 mbuf 内可前后移动 |
| 多层无需拷贝 | **mbuf 链**（`m_next` 横向 + `m_nextpkt` 纵向） |

### 新手易懂版

**生活类比**：把网络包想象成一段"乐高积木"。

- 小包 = 一颗 128 字节的小积木，直接装数据。
- 大包 = 小积木上绑一块 2KB 的大板子（簇），数据放板子上，积木只记"板子在哪"。
- 多个积木用卡扣（`m_next`）串成一串 = 一个完整包；多串再排成队（`m_nextpkt`）= 待处理包队列。
- 加首部 = 在某颗积木的数据区前面空出位置写字节，不用整包搬家。

---

<a id="ch02-structure"></a>

## 2. mbuf 结构（128 字节的来龙去脉）

### 结构拆解

一个 `struct mbuf` 恰好 **128 字节**（2 的幂，便于内存对齐与批量分配）：

| 区域 | 字段 | 作用 |
|------|------|------|
| 首部 `m_hdr` | `mh_next` | 指向链中**下一个** mbuf（同一包的分段） |
| | `mh_nextpkt` | 指向**下一个包**的第一个 mbuf（队列） |
| | `mh_data` | 数据区起始指针（可在 128B 内移动） |
| | `mh_len` | 本 mbuf 中**有效数据**字节数 |
| | `mh_type` | 数据类型（MT_DATA / MT_HEADER / MT_SOCKET 等） |
| | `mh_flags` | 标志（M_EXT / M_PKTHDR / M_EOR 等） |
| 联合 `m_dat` | 数据区 | 普通 mbuf 里直接放数据（约 100 字节可用） |
| 联合 `m_ext` | 外部簇描述 | M_EXT 时描述簇地址、长度、释放函数 |

**关键**：`m_hdr` 和数据区是 union 复用的不同视图——同一块 128 字节，要么是"头部 + 内嵌数据"，要么是"头部 + 外部簇描述"。

### 两种形态

```text
普通 mbuf（128B）：
┌────────┬─────────────────────────────┐
│ m_hdr  │  m_dat（约 100B 数据）       │
└────────┴─────────────────────────────┘

带簇 mbuf（M_EXT）：
┌────────┬─────────────────────────────┐
│ m_hdr  │  m_ext（指向 2KB 簇）───────┼──► ┌──────────────┐
└────────┴─────────────────────────────┘    │ 2048B cluster│
                                            └──────────────┘
```

### 易混

- **`m_next` vs `m_nextpkt`**：前者串"一个包的分片"，后者串"包队列"。记成"next 是横向，nextpkt 是纵向"。
- **M_PKTHDR**：只有链头 mbuf 置位，包级元数据（长度、接口、校验和状态）放在链头的 `m_pkthdr` 里。

---

<a id="ch02-mpullup"></a>

## 3. m_pullup 与首部连续性

### 为什么必须拉连续

协议代码常把首部**强转**为结构指针（`mtod(m, struct ip *)`）来读字段。这要求首部字节在**同一 mbuf 内连续**。若首部被拆在两个 mbuf 上（网卡分片、链断裂），就必须调用 `m_pullup(m, len)`：

1. 分配新 mbuf；
2. 从链头拷贝 `len` 字节过去（可能跨多个旧 mbuf）；
3. 返回新链头，首部已连续。

**代价**：一次拷贝 + 一次分配。这是"首部不在连续内存 → 延迟"的根因。

### HFT 关联

| 场景 | 影响 |
|------|------|
| 首包/小包通常首部连续 | `m_pullup` 很少触发，快路径 |
| 分片重组后首部可能断裂 | 触发 `m_pullup`，增加拷贝延迟 |
| 现代网卡把首部和数据 DMA 到不同区域 | 同样问题 → Linux 用 `skb_headroom` 预留、XDP 零拷贝绕过 |
| TCP 重组刻意避免 `m_pullup`（书 §2.6.5） | 减少拷贝，是"热路径避拷贝"的早期实践 |

**结论**：`m_pullup` 是"软件协议栈为了读首部不得不付的拷贝税"。HFT 用 DPDK/AF_XDP 把首部直接放连续 hugepage，本质就是消灭这笔税。

---

<a id="ch02-cluster"></a>

## 4. 簇与引用计数（零拷贝原型）

### m_copy 与 M_EXT

`m_copy(m, offset, len)` 生成数据的**副本链**，但对簇只是 `m_ext` 引用计数 +1（`M_EXT` + `refcnt`），**不复制簇内容**。多个 mbuf 链可共享同一 2KB 簇，只有最后一个释放时才真正回收。

| 操作 | 普通数据 | 簇数据 |
|------|----------|--------|
| `m_copy` | 实拷贝字节 | 引用计数 +1，共享簇 |
| `m_free` | 释放 mbuf | 引用计数 -1，归零才释放簇 |

### 为什么是零拷贝原型

- 协议栈分层常需要"同一份数据给多个消费者"（如 BPF tap + 正常协议处理）。
- BSD 用簇共享避免每次都拷贝整包。
- 现代演进：Linux `skb_shared_info` + page frag、DPDK `rte_mbuf` refcnt、AF_XDP UMEM——思想一脉相承。

---

<a id="ch02-exam"></a>

## 5. 本章考点汇总

| 考点 | 内容 |
|------|------|
| mbuf 大小 | **128 字节**，2 的幂；数据是 union 视图 |
| 两种链 | `m_next` = 包内分段；`m_nextpkt` = 包队列 |
| 大包 | 挂 **2KB 簇**，`M_EXT` 标志 + 引用计数 |
| `m_pullup` | 把首部拉到连续内存，**一次拷贝**，热路径要避 |
| 零拷贝 | `m_copy` 对簇只增引用计数；现代 DPDK/AF_XDP 同源 |

### 易混淆陷阱

1. `m_next`（横向分片） ≠ `m_nextpkt`（纵向包队列）。
2. `m_data` 是**指针**，可在 mbuf 内移动；`m_len` 才是有效数据长度。
3. `M_PKTHDR` 只在链头；包总长在 `m_pkthdr.len`，不在 `m_len`。

---

## 延伸阅读

- 节级：[2.4 mbuf 结构](2.4~2.9-mbuf结构-m_devget与m_pullup-m_copy与簇引用计数.md#24-mbuf-结构) · [2.6 m_devget/m_pullup](2.4~2.9-mbuf结构-m_devget与m_pullup-m_copy与簇引用计数.md#26-m_devget-与-m_pullup) · [2.9 m_copy/引用计数](2.4~2.9-mbuf结构-m_devget与m_pullup-m_copy与簇引用计数.md#29-m_copy-与簇引用计数)
- 下一章：[ch03 接口层](../chapter03-interface-layer/study.md)
- Linux 对照：`sk_buff` / `skb_shared_info`（[12-kernel-networking](../../12-kernel-networking/)）
- 一页速览：[QUICKREF 第 2 章](../QUICKREF.md)
