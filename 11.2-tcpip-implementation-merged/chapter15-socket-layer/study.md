# 第 15 章：插口层 —— 系统调用进入内核的第一站

> 按书节速记：[15.1 引言](15.1~15.3-引言-代码介绍-socket结构.md#151-引言) · [15.2 代码介绍](15.1~15.3-引言-代码介绍-socket结构.md#152-代码介绍) · [15.3 socket结构](15.1~15.3-引言-代码介绍-socket结构.md#153-socket-结构) · [15.4 系统调用](15.4~15.6-系统调用-进程描述符与插口-socket系统调用.md#154-系统调用) · [15.5 进程/描述符/插口](15.4~15.6-系统调用-进程描述符与插口-socket系统调用.md#155-进程描述符与插口) · [15.6 socket调用](15.4~15.6-系统调用-进程描述符与插口-socket系统调用.md#156-socket-系统调用) · [15.7 getsock/sockargs](15.7~15.9-getsock与sockargs-bind-listen.md#157-getsock-与-sockargs) · [15.8 bind](15.7~15.9-getsock与sockargs-bind-listen.md#158-bind) · [15.9 listen](15.7~15.9-getsock与sockargs-bind-listen.md#159-listen) · [15.10 tsleep/wakeup](15.10~15.12-tsleep与wakeup-accept-sonewconn.md#1510-tsleep-与-wakeup) · [15.11 accept](15.10~15.12-tsleep与wakeup-accept-sonewconn.md#1511-accept) · [15.12 sonewconn/soisconnected](15.10~15.12-tsleep与wakeup-accept-sonewconn.md#1512-sonewconn-与-soisconnected) · [15.13 connect](15.13~15.16-connect系统调用-shutdown-close-小结.md#1513-connect-系统调用) · [15.14 shutdown](15.13~15.16-connect系统调用-shutdown-close-小结.md#1514-shutdown) · [15.15 close](15.13~15.16-connect系统调用-shutdown-close-小结.md#1515-close) · [15.16 小结](15.13~15.16-connect系统调用-shutdown-close-小结.md#1516-小结) · [QUICKREF §15](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`sys/socketvar.h`、`kern/uipc_socket.c`、`kern/uipc_socket2.c`、`kern/uipc_syscalls.c`、`sys/protosw.h`

## 本节核心目标

搞懂一件事：**用户态的一个 `socket()` 调用，是怎么变成内核里一个 `struct socket`，再被翻译成协议层能懂的 `PRU_xxx` 请求的**。插口层是"通用 API"和"具体协议"之间的翻译层——它不关心 TCP 还是 UDP，只负责把系统调用拆成协议层认识的动作。理解这层边界，才能看懂 ch16 的 I/O、ch17 的选项、ch22 的 PCB 是从哪里被创建出来的。

---

<a id="ch15-boundary"></a>

## 1. 插口层在协议栈中的位置

### 分层职责

| 层 | 代表结构 | 说什么语言 | 不关心什么 |
|----|----------|-----------|-----------|
| 用户态 | fd（整数） | `socket/bind/connect/...` | 内核里是什么 |
| 插口层 | `struct socket`、`struct file` | `sobind/solisten/soconnect`、`PRU_xxx` | TCP 序列号、IP 地址格式 |
| 协议层 | `struct inpcb`、`struct tcpcb` | `tcp_usrreq`、`udp_usrreq` | fd、文件表 |
| 协议栈下层 | `ip_output`、`ether_output` | mbuf 链 | 有没有进程在等 |

**关键边界**：插口层和协议层之间只通过两个入口对话——
- `pr_usrreq`：控制面（建连、绑定、选项等），请求码是 `PRU_ATTACH`/`PRU_BIND`/`PRU_LISTEN`/`PRU_CONNECT`/`PRU_SEND`/`PRU_RCVD`/`PRU_DETACH`…
- `pr_ctloutput`：选项面（`PRCO_SETOPT`/`PRCO_GETOPT`），ch17 展开。

### 新手易懂版

**生活类比**：插口层像"前台接待"。
- 用户拿着号码牌（**fd**）来说"我要打电话"；
- 前台查号码牌对应哪张登记表（**file → socket**），填好通用信息；
- 前台不亲自拨号，只按一下写着 `PRU_CONNECT` 的按钮，把活转给**专线部门（协议层）**；
- 专线部门（TCP/UDP）才是真正去查地址簿（`inpcb`）、拨号的地方。

---

<a id="ch15-socket-struct"></a>

## 2. socket 结构与文件描述符的绑定关系

### 三个结构一条链

一次 `socket(AF_INET, SOCK_STREAM, 0)` 成功后，内核里形成如下归属：

```text
进程的 fd 表
    │  fd = 3
    ▼
struct file ──── f_type = DTYPE_SOCKET
    │  f_data
    ▼
struct socket ── so_type = SOCK_STREAM
    │  so_pcb
    ▼
struct inpcb ─── inp_ppcb ──► struct tcpcb   （TCP 才有）
```

| 结构 | 关键字段 | 作用 |
|------|----------|------|
| `struct file` | `f_type = DTYPE_SOCKET`、`f_data`、`f_ops` | 统一文件抽象，让 socket 能复用 read/write/close 入口 |
| `struct socket` | `so_type`、`so_proto`、`so_pcb`、`so_state`、`so_snd`、`so_rcv`、`so_options` | 插口层核心对象，连接的"通用状态容器" |
| `struct inpcb` | `inp_socket`、`inp_ppcb`、本地/远端地址端口 | 协议层对象（ch22） |
| `struct tcpcb` | `t_inpcb` 回指 | TCP 专有状态（ch24 起） |

**互指是双向的**：`so_pcb` 指向 PCB，`inp_socket` 指回 socket；`inp_ppcb` 指向 tcpcb，`t_inpcb` 指回 inpcb。少一个方向，断开连接时就找不到对象释放。

### getsock：fd → socket 的反查

`getsock` 做两跳：`fd` → `struct file *`（经进程文件表）→ `f_data` → `struct socket *`。`sockargs` 则把用户传入的地址结构（如 `sockaddr_in`）拷进内核 mbuf（`MT_SONAME`），这样协议层拿到的永远是内核地址，不会直接读写用户内存。

---

<a id="ch15-syscalls"></a>

## 3. 系统调用速记表

| 系统调用 | 插口层函数 | 发给协议层 | 关键副作用 |
|----------|-----------|-----------|-----------|
| `socket(2)` | `socreate` | `PRU_ATTACH` | 建 file + socket，分配 inpcb（ch22） |
| `bind(2)` | `sobind` | `PRU_BIND` | 调 `in_pcbbind`，占本地地址/端口 |
| `listen(2)` | `solisten` | `PRU_LISTEN` | TCP 进入 `TCPS_LISTEN`，建完成队列 |
| `accept(2)` | `sonewconn` / `soisconnected` | `PRU_ACCEPT` | 从完成队列摘连接，新建子 socket + fd |
| `connect(2)` | `soconnect` | `PRU_CONNECT` | 隐式绑定 + 发 SYN；可能 `tsleep` 等待 |
| `shutdown(2)` | `soshutdown` | `PRU_SHUTDOWN` | 置 `SS_CANTSENDMORE` / `SS_CANTRCVMORE` |
| `close(2)` | `soclose` | `PRU_DETACH` | 释放 PCB、tcpcb、fd |

**记忆法**：`bind/listen/connect/close` 都是"so + 动词"一层薄封装，真正干活的是 `PRU_xxx` 分支。

---

<a id="ch15-state"></a>

## 4. 插口状态（so_state）

`so_state` 是**位标志**，不是单一枚举——可以同时"已连接"且"非阻塞"：

| 标志 | 含义 | 谁会看它 |
|------|------|----------|
| `SS_ISCONNECTED` | 已连接 | `sosend`/`soreceive` 判断能否收发 |
| `SS_ISCONNECTING` | 正在连接 | `connect` 等待/重入检查 |
| `SS_ISDISCONNECTING` | 正在断开 | `close` 并发保护 |
| `SS_CANTSENDMORE` | 不能再发 | `shutdown(SHUT_WR)` 后置位 |
| `SS_CANTRCVMORE` | 不能再收 | `shutdown(SHUT_RD)` 后置位 |
| `SS_NBIO` | 非阻塞 I/O | `sosend`/`soreceive` 决定是否 `tsleep` |
| `SS_ASYNC` | 异步通知 | `SIGIO` 发给 `so_pgid` |
| `SS_PRIV` | 特权插口 | 原始插口需要 |

插口层自己的"状态"（未连接/连接中/已连接/断开中）就是从上面这些位的组合读出来的；**TCP 的状态机（`TCPS_SYN_SENT` 等）另存在 tcpcb 里**，两套状态不要混。

### 挂起与唤醒

`tsleep`/`wakeup` 是 Net/3 的通用等待原语。`connect` 发完 SYN 后 `tsleep` 在 socket 上，三次握手完成由协议层 `wakeup`；`accept` 没有连接时同样睡眠。这就是"阻塞系统调用"的内核实现——不是忙等，是让出 CPU。

---

<a id="ch15-hft"></a>

## 5. HFT 关联

| 关注点 | 插口层的角色 | HFT 结论 |
|--------|-------------|----------|
| 连接建立延迟 | `socket`→`PRU_ATTACH` 分配内核对象；`connect`→`tsleep` 等握手 | 冷路径，不在每包热路径上，但启动/重连会影响首包延迟 |
| 每次系统调用开销 | fd→file→socket 两跳查表 + `PRU_xxx` 函数指针间接调用 | 高频 `send/recv` 应批量（常量/向量 I/O），摊薄系统调用成本 |
| 选项下沉 | `tcp_nodelay` 走 `pr_ctloutput`，非 `pr_usrreq` | 见 ch17；`TCP_NODELAY` 必须走对入口才生效 |
| 与零拷贝的关系 | 插口层本身不拷贝数据，但**它下面的 sosend/soreceive 会拷**（ch16） | 用户态直接 DMA（DPDK/AF_XDP）本质是**绕过 file→socket→sockbuf 整条链** |

**一句话**：插口层是"控制面税"，不是"数据面税"；真正按包计费的拷贝发生在 ch16。HFT 优化先砍 ch16 的拷贝，再砍这里的系统调用次数。

---

<a id="ch15-exam"></a>

## 6. 本章考点汇总

| 考点 | 内容 |
|------|------|
| 三层对象 | `file`（fd）→ `socket`（通用状态）→ `inpcb`/`tcpcb`（协议状态） |
| 双向互指 | `so_pcb` ↔ `inp_socket`；`inp_ppcb` ↔ `t_inpcb` |
| 两条协议入口 | `pr_usrreq`（`PRU_xxx` 控制面）、`pr_ctloutput`（`PRCO_xxx` 选项面） |
| `getsock`/`sockargs` | fd 反查 socket；用户地址拷进 `MT_SONAME` mbuf |
| `so_state` | 位标志组合，`SS_NBIO`/`SS_ISCONNECTED` 等，不等同 TCP 状态机 |
| 阻塞原语 | `tsleep`/`wakeup`；`accept`/`connect` 都会睡 |

### 易混淆陷阱

1. **`so_state` ≠ `t_state`**：前者是插口通用位标志，后者是 TCP 状态机（`TCPS_*`），分别在 ch15 与 ch24。
2. **`so_pcb` 指向 `inpcb`，不是直接指向 `tcpcb`**：TCP 要再走 `inp_ppcb`；UDP 的 `inp_ppcb` 为 NULL。
3. **`shutdown` ≠ `close`**：前者只置 `SS_CANTSENDMORE`/`SS_CANTRCVMORE` 半关闭，后者才发 `PRU_DETACH` 释放对象。
4. **`getsockopt` 不在本章正文**：ch15 只讲 socket 生命周期，选项下沉统一放 ch17（但入口同在插口层）。

---

## 延伸阅读

- 节级：[15.6 socket 系统调用](15.4~15.6-系统调用-进程描述符与插口-socket系统调用.md#156-socket-系统调用) · [15.13 connect 系统调用](15.13~15.16-connect系统调用-shutdown-close-小结.md#1513-connect-系统调用)
- 下一章：[ch16 插口 I/O](../chapter16-socket-io/study.md) —— 本章建的 socket，下一章开始搬数据
- 选项下沉：[ch17 插口选项](../chapter17-socket-options/study.md)
- 协议层对象：[ch22 协议控制块](../chapter22-protocol-control-block/study.md)
- 一页速览：[QUICKREF 第 15 章](../QUICKREF.md)
