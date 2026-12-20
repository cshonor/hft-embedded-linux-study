# 第 22 章：协议控制块 —— 连接查找的核心数据结构

> 按书节速记：[22.1 引言](22.1~22.3-引言-代码介绍-inpcb结构.md#221-引言) · [22.2 代码介绍](22.1~22.3-引言-代码介绍-inpcb结构.md#222-代码介绍) · [22.3 inpcb 结构](22.1~22.3-引言-代码介绍-inpcb结构.md#223-inpcb-结构) · [22.4 alloc/detach](22.4~22.6-in_pcballoc-绑定连接与分用-in_pcblookup函数.md#224-in_pcballoc-与-in_pcbdetach) · [22.5 绑定/连接/分用](22.4~22.6-in_pcballoc-绑定连接与分用-in_pcblookup函数.md#225-绑定连接与分用) · [22.6 in_pcblookup](22.4~22.6-in_pcballoc-绑定连接与分用-in_pcblookup函数.md#226-in_pcblookup-函数) · [22.7 in_pcbbind](22.7~22.9-in_pcbbind-in_pcbconnect-in_pcbdisconnect.md#227-in_pcbbind) · [22.8 in_pcbconnect](22.7~22.9-in_pcbbind-in_pcbconnect-in_pcbdisconnect.md#228-in_pcbconnect) · [22.9 in_pcbdisconnect](22.7~22.9-in_pcbbind-in_pcbconnect-in_pcbdisconnect.md#229-in_pcbdisconnect) · [22.10 setsockaddr/peeraddr](22.10~22.13-in_setsockaddr-in_pcbnotifyin_rtchange-实现改进-小结.md#2210-in_setsockaddr-与-in_setpeeraddr) · [22.11 pcbnotify/rtchange/losing](22.10~22.13-in_setsockaddr-in_pcbnotifyin_rtchange-实现改进-小结.md#2211-in_pcbnotifyin_rtchange-与-in_losing) · [22.12 实现改进](22.10~22.13-in_setsockaddr-in_pcbnotifyin_rtchange-实现改进-小结.md#2212-实现改进) · [22.13 小结](22.10~22.13-in_setsockaddr-in_pcbnotifyin_rtchange-实现改进-小结.md#2213-小结) · [QUICKREF §22](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/in_pcb.h`、`netinet/in_pcb.c`、`netinet/tcp_var.h`

## 本节核心目标

搞懂一件事：**内核凭什么知道一个进来的报文属于哪条连接**。答案是 Internet 协议控制块 `struct inpcb`——它把插口的"四元组"（本地/远端 IP 与端口）和 tcpcb 绑在一起。每个 TCP/UDP 报文进入协议层都要靠 `in_pcblookup` 找到自己的 PCB，这是全书最典型的**连接查找热路径**。理解它的组织方式，才能理解 HFT 为什么要关心连接数、RSS 和散列表冲突。

---

<a id="ch22-why"></a>

## 1. 为什么需要 PCB：两套状态的归属

| 结构 | 属于哪一层 | 存什么 | 谁拥有谁 |
|------|-----------|--------|----------|
| `struct file` | 文件层 | fd、`f_type`、`f_data` | → `socket` |
| `struct socket` | 插口层 | `so_state`、`so_snd`、`so_rcv`、`so_pcb` | → `inpcb` |
| `struct inpcb` | Internet 协议层（TCP/UDP/raw IP 共用） | 四元组、IP 首部原型、路由缓存、`inp_ppcb` | → `tcpcb`（TCP） |
| `struct tcpcb` | TCP 层 | 序号、窗口、重传、状态机、`t_inpcb` 回指 | ↔ `inpcb` |

**关键分层**：
- UDP **没有**自己的控制块——它需要的全部信息都在 `inpcb` 里，所以 UDP 的 `inp_ppcb == NULL`。
- TCP 的 `inpcb` 只是"共用部分"，专有状态放在 `tcpcb`，用 `inp_ppcb` 挂上，`t_inpcb` 回指。
- IP、ICMP、IGMP **不用** inpcb——它们是网络层，没有"插口对"概念。

### 新手易懂版

**生活类比**：`inpcb` 是**快递单据的通用栏位**，"收发地址+电话（四元组）"谁都填；TCP 额外挂一本**带序号和回执的小本子（tcpcb）**，UDP 不需要小本子——发完就算。单据（socket）上写了单据号（`so_pcb`）指向这张通用表，通用表上也写回单据号（`inp_socket`），双向可查。

---

<a id="ch22-inpcb"></a>

## 2. inpcb 结构与 PCB 表（书 §22.2/§22.3）

### 关键字段

| 字段 | 作用 |
|------|------|
| `inp_next` / `inp_prev` | 把同协议的 PCB 串成**双向链表** |
| `inp_head` | 指向该协议链表的**哨兵表头**（UDP 是 `udb`，TCP 是 `tcb`） |
| `inp_faddr` / `inp_fport` | 远端 IP 地址 / 端口（网络字节序） |
| `inp_laddr` / `inp_lport` | 本地 IP 地址 / 端口（网络字节序） |
| `inp_socket` | 回指 `struct socket` |
| `inp_ppcb` | 指向协议专用控制块；TCP 指向 `tcpcb`，UDP 为 NULL |
| `inp_route` | 到对端的路由缓存（`struct route`），重定向时置无效 |
| `inp_flags`、`inp_ip` | 标志位、IP 首部原型（只用 TOS/TTL） |
| `inp_options` | `IP_OPTIONS` 选项的 mbuf 副本 |
| `inp_moptions` | 多播选项副本（`ip_moptions`） |

结构约 **84 字节**，内核用 `MALLOC(..., M_PCB, ...)` 分配（`vmstat -m` 能看到 `M_PCB` 计数）。

### "PCB 表"在 Net/3 里是什么

**重要事实**：Net/3 **没有** `inpcbtable` 这个结构，也**没有散列表**。所谓"PCB 表"就是一条以全局 `udb` / `tcb` 为**哨兵头**的双向循环链表，每个 PCB 通过 `inp_next`/`inp_prev` 串联。表头的 `inp_lport` 字段被借用为"下一个临时端口号"计数器。

```text
tcb（哨兵，非真实连接）
  ⇄ inpcb A ⇄ inpcb B ⇄ inpcb C ⇄ … （双向循环链表）
```

这个事实很重要：书 §22.12 "实现求精" 和后来的 FreeBSD `inpcbinfo` 散列表、Linux `ehash`，都是对"线性链表太慢"的改进。**不要把现代散列表语义套到 Net/3 源码上。**

---

<a id="ch22-lifecycle"></a>

## 3. PCB 的分配、绑定、连接与释放（书 §22.4/§22.7/§22.8）

| 函数 | 何时调用 | 做什么 |
|------|----------|--------|
| `in_pcballoc(so, head)` | `socket()` → `PRU_ATTACH` | `MALLOC` 一个 inpcb，置 `inp_socket`/`inp_head`，`insque` 挂进链表，回填 `so_pcb` |
| `in_pcbbind(inp, nam, p)` | `bind()` 或隐式绑定 | 分配本地地址/端口，查重，处理 `SO_REUSEADDR`/`SO_REUSEPORT` |
| `in_pcbconnect(inp, nam)` | `connect()` 或收到 SYN | 填远端地址/端口，必要时隐式绑定，路由查找 |
| `in_pcbdisconnect(inp)` | UDP 断连 / 改对端 | 远端地址清 0、端口清 0，保留本地绑定 |
| `in_pcbdetach(inp)` | `close()` → `PRU_DETACH` | `so_pcb=0`，释放 options/route/moptions，`remque`，`FREE` |

**生命周期铁律**：`in_pcballoc` 与 `in_pcbdetach` 必须成对；少一次 detach，`M_PCB` 内存泄漏，且链表里留下僵尸节点让每次查找都多扫一遍。

### inpcb 与 tcpcb 的归属关系

```text
tcp_attach(so)
  → in_pcballoc(so, &tcb)       建立 inpcb
  → tcp_newtcpcb(inp)           建立 tcpcb
  → inp->inp_ppcb = (caddr_t)tp
  → tp->t_inpcb = inp
关闭时：tcp_close → in_pcbdetach（连带释放 tcpcb）
```

UDP 路径只有 `in_pcballoc(so, &udb)`，`inp_ppcb` 保持 NULL。

---

<a id="ch22-bind"></a>

## 4. 绑定：端口冲突怎么判（书 §22.5/§22.7）

`in_pcbbind` 把本地地址/端口写进 inpcb。用户可指定的六种组合（地址通配/具体 × 端口 0/非零）决定了后续分用优先级。

| 场景 | 默认行为 |
|------|----------|
| 端口已被占用 | 返回 `EADDRINUSE` |
| `SO_REUSEADDR` | 允许重启监听服务器时复用仍被 TIME_WAIT 占用的端口；允许不同本地 IP 绑同一端口（UDP 多播场景更宽松） |
| `SO_REUSEPORT` | 多个插口都设了该选项才允许完全重复绑定 |
| 端口写 0 | 内核从表头计数器挑临时端口，每挑一个都调 `in_pcblookup` 查重 |

**注意**：TCP 端口与 UDP 端口**互不冲突**——查重只在各自协议的链表里做。

---

<a id="ch22-lookup"></a>

## 5. in_pcblookup：连接查找热路径（书 §22.6）

`in_pcblookup(head, faddr, fport, laddr, lport, flags)` 扫描协议的 PCB 链表，找**最匹配**的那个。

### 通配匹配数（wildcard match count）

| 匹配情况 | 通配数 | 优先级 |
|----------|-------|--------|
| 本地地址、远端地址都具体且相等 | 0 | 最高 |
| 只有一边通配 | 1 | 中 |
| 两边都通配（监听插口） | 2 | 最低 |
| 本地端口不匹配 | 直接排除 | — |

**算法本质**：线性遍历整条链表，记录"通配数最小的那个"作为最佳匹配；远端端口只有在 PCB 的远端地址非通配时才比较。UDP 交给数据报规则：广播/多播 → 交付给**所有**匹配插口；单播 → 只给最佳匹配（书 §22.5）。

### 何时被调用

| 调用者 | 目的 |
|--------|------|
| `tcp_input` / `udp_input` | 每个收到的报文都要查一次——**热路径** |
| `in_pcbbind` | 查端口是否已被占用 |
| `in_pcbconnect` | 验证插口对唯一 |
| ICMP 差错处理 | `in_pcbnotify` 扫描 PCB 找对应连接 |

### HFT 事实校正：Net/3 是链表，不是散列表

用户常把"连接查找"和"散列表冲突"直接挂钩，但要注意版本差异：

| 实现 | 查找结构 | 单次查找 | 冲突/开销来源 |
|------|----------|----------|--------------|
| **Net/3（本书）** | 双向链表 `inp_next/inp_prev` | **O(N)**，N = 该协议 PCB 数 | N 大时线性扫描变慢；无"哈希冲突"概念 |
| 现代 FreeBSD | `inpcbinfo` + 哈希表 + PCBGROUP | 近似 O(1) | 哈希冲突、锁竞争、RSS 分组 |
| Linux | `ehash`（TCP/UDP 连接哈希表） | 近似 O(1) | 桶冲突、NULLS 遍历 |

**HFT 结论**：在 Net/3 模型下，**每条连接都会拖慢所有连接的收包查找**。连接数翻倍，平均查找开销翻倍。现代系统用哈希 + RSS 把"按连接数线性增长"变成"按桶深度增长"，并把查找分散到多核——这是同一问题的工程演进，不是 Net/3 里已有的机制。

---

<a id="ch22-hft"></a>

## 6. HFT 关联：查找开销的量化直觉

| 场景 | Net/3 下的成本 | 影响 |
|------|---------------|------|
| 10 条连接，每包查 10 个 PCB | 极短，几乎免费 | 早期 BSD 没问题 |
| 10,000 条连接 | 平均 5,000 次指针追踪/包 | 缓存未命中累积，延迟显著抬升 |
| 广播/多播 UDP | 遍历全部匹配 PCB 并逐个交付 | 组播行情连接多时放大开销 |
| 临时端口分配 | 每个候选端口都查一次链表 | 大量短连接时建连变慢 |

**配套优化**（书 §22.12 及后续章节）：
- UDP 侧有"PCB 高速缓存"（书 §23.12.1）——最近用过的 PCB 直接复用，跳过全表扫描；这是最朴素的"查找缓存"思想。
- 现代做法：RSS 把同一连接的包固定到同一 RX 队列 + 每队列独立哈希表，避免跨核锁竞争和缓存行迁移。
- 连接粒度的热路径还包括 `inp_route` 路由缓存：命中就跳过选路，重定向时 `in_rtchange` 置无效（§22.11）。

**一句话**：`in_pcblookup` 是"每个包都要付一次的连接税"；Net/3 用链表收税，连接越多越贵。HFT 通过控制连接数量、哈希分片和缓存命中来把这笔税压平。

---

<a id="ch22-exam"></a>

## 7. 本章考点汇总

| 考点 | 内容 |
|------|------|
| 核心结构 | `struct inpcb`，约 84 字节，`M_PCB` 分配，四元组 + `inp_ppcb` |
| PCB 表 | `udb`/`tcb` 哨兵头 + `inp_next`/`inp_prev` **双向链表**（Net/3 无散列表） |
| 归属 | `so_pcb` ↔ `inp_socket`；`inp_ppcb` ↔ `t_inpcb`（仅 TCP） |
| 生命周期 | `in_pcballoc` ↔ `in_pcbdetach`；`in_pcbbind`/`in_pcbconnect`/`in_pcbdisconnect` |
| 查找 | `in_pcblookup(head, faddr, fport, laddr, lport, flags)`，通配数 0/1/2 最小者优先 |
| 端口冲突 | `EADDRINUSE`；`SO_REUSEADDR`/`SO_REUSEPORT` 改变判定；TCP/UDP 端口空间独立 |
| 热路径 | 每个收包都查一次；链表 O(N)，现代演进为哈希表 + RSS |

### 易混淆陷阱

1. **Net/3 没有 `inpcbtable` 结构、没有哈希桶**：`inpcbtable`/`inpcbinfo` 是现代 FreeBSD 的名字；本书里是 `udb`/`tcb` 哨兵 + 双向链表。
2. **`inp_ppcb` 不是总指向 tcpcb**：UDP 为 NULL；TCP 才有 `tcpcb`，且 `t_inpcb` 回指。
3. **四元组是网络字节序**：`inp_faddr`/`inp_lport` 等直接比较时别忘 `htons`/`ntohs`。
4. **通配数只比较 IP 地址，本地端口必须先匹配**：远端端口只在 PCB 远端地址非通配时才比较。
5. **"正在使用"是协议相对的**：TCP 5000 端口被占不影响 UDP 用 5000。

---

## 延伸阅读

- 节级：[22.3 inpcb 结构](22.1~22.3-引言-代码介绍-inpcb结构.md#223-inpcb-结构) · [22.6 in_pcblookup](22.4~22.6-in_pcballoc-绑定连接与分用-in_pcblookup函数.md#226-in_pcblookup-函数)
- 上一章：[ch21 ARP](../chapter21-arp/study.md) · 下一章：[ch23 UDP](../chapter23-udp/study.md)（§23.12.1 UDP PCB 高速缓存）
- 插口层来源：[ch15 socket 系统调用](../chapter15-socket-layer/15.4~15.6-系统调用-进程描述符与插口-socket系统调用.md#156-socket-系统调用)
- TCP 控制块：[ch24 TCP](../chapter24-tcp/study.md)
- 一页速览：[QUICKREF 第 22 章](../QUICKREF.md)
