# 第 30 章：TCP 的用户需求（TCP User Requests）

> 按书节速记：[30.1 引言](30.1~30.3-引言-tcp_usrreq函数-tcp_attach.md#301-引言) · [30.2 tcp_usrreq](30.1~30.3-引言-tcp_usrreq函数-tcp_attach.md#302-tcp_usrreq-函数tcp_usrreq-function) · [30.3 tcp_attach](30.1~30.3-引言-tcp_usrreq函数-tcp_attach.md#303-tcp_attach) · [30.4 tcp_disconnect](30.4~30.7-tcp_disconnect-tcp_usrclosed-tcp_ctloutput函数-小结.md#304-tcp_disconnect) · [30.5 tcp_usrclosed](30.4~30.7-tcp_disconnect-tcp_usrclosed-tcp_ctloutput函数-小结.md#305-tcp_usrclosed) · [30.6 tcp_ctloutput](30.4~30.7-tcp_disconnect-tcp_usrclosed-tcp_ctloutput函数-小结.md#306-tcp_ctloutput-函数tcp_ctloutput-function) · [30.7 小结](30.4~30.7-tcp_disconnect-tcp_usrclosed-tcp_ctloutput函数-小结.md#307-小结) · [QUICKREF §30](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/tcp_usrreq.c`、`netinet/tcp_subr.c`、`sys/socketvar.h`、`kern/uipc_socket.c`

## 本节核心目标

搞懂**系统调用怎样变成 TCP 状态变化**：插口层的 `pr_usrreq` 函数指针落到 TCP 的 `tcp_usrreq`，用一个 `req` 参数分派 `PRU_xxx` 请求；`setsockopt` 则走 `tcp_ctloutput`。这是 TCP 的**控制面**——不在每包热路径上，但它设置的 `TCP_NODELAY`、发送缓冲大小等会逐包影响延迟。

---

<a id="ch30-boundary"></a>

## 1. 插口层与 TCP 的边界

| 层 | 角色 | 关键入口 |
|----|------|----------|
| 系统调用 | `socket`/`bind`/`listen`/`connect`/`send`/`recv`/`close` | `socreate`、`sosend`、`soreceive`、`soclose` |
| 插口层 | 通用 socket 语义，构造请求 | `so->so_proto->pr_usrreq(so, req, ...)` |
| TCP 层 | 把请求翻译成 PCB/tcpcb 操作 | `tcp_usrreq`、`tcp_ctloutput` |
| 定时器 | 超时事件也伪装成请求进来 | `PRU_SLOWTIMO` / `PRU_FASTTIMO` |

**关键设计**：Net/3 用同一个 `pr_usrreq` 入口承载所有用户请求和定时器事件，参数（几个 mbuf）的**含义随 `req` 变化**（书中图 15.17 列出对应关系）。读代码时先认 `req`，再看参数。

---

<a id="ch30-usrreq"></a>

## 2. tcp_usrreq：PRU_xxx 请求分派（30.2）

### 连接生命周期类

| 请求 | 触发源 | TCP 动作 |
|------|--------|----------|
| `PRU_ATTACH` | `socket()` / `sonewconn()` | 调 `tcp_attach`：分配 PCB、`tcpcb`，预留收发缓冲 |
| `PRU_BIND` | `bind()` | `in_pcbbind` 绑定本地地址/端口 |
| `PRU_LISTEN` | `listen()` | 未绑定则自动绑定端口；`t_state = TCPS_LISTEN` |
| `PRU_CONNECT` | `connect()` | 选临时端口、`in_pcbconnect`、初始化首部模板/序号/窗口缩放、`TCPS_SYN_SENT`、发 SYN |
| `PRU_CONNECT2` | `socketpair()` | TCP 不支持，返回错误 |
| `PRU_ACCEPT` | `accept()` | `in_setpeeraddr` 从 PCB 取对端地址 |
| `PRU_DISCONNECT` | `close()` | `tcp_disconnect` 启动正常关闭（发完缓存数据再发 FIN） |
| `PRU_ABORT` | 异常关闭 | `tcp_drop` 立即中止，丢弃数据 |
| `PRU_SHUTDOWN` | `shutdown()` | `tcp_usrclosed` 处理半关闭 |

### 数据传输与状态类

| 请求 | 触发源 | TCP 动作 |
|------|--------|----------|
| `PRU_SEND` | `send`/`write` | 把数据追加到 `so_snd`，调 `tcp_output` 尝试发出 |
| `PRU_RCVD` | `recv`/`read` 后 | 应用取走数据 → 接收窗口变化 → 触发 `tcp_output` 发窗口更新 |
| `PRU_SOCKADDR` | `getsockname()` | `in_setsockaddr` |
| `PRU_PEERADDR` | `getpeername()` | `in_setpeeraddr` |
| `PRU_SLOWTIMO` | `tcp_slowtimo` | 通过 `tcp_timers` 处理慢定时器；用 `nam` 参数携带定时器索引（左移 8 位）供 `tcp_trace` 记录 |
| `PRU_FASTTIMO` | `tcp_fasttimo` | 处理快定时器（延迟 ACK 等） |
| `PRU_CONTROL` | 插口 ioctl 路径 | TCP 没有专门分支时由通用路径处理/返回不支持 |

**HFT 关联**：`PRU_SEND` / `PRU_RCVD` 是唯一进入每包路径的两个：应用每次写/读都可能触发 `tcp_output`。`TCP_NODELAY` 关闭 Nagle 后，`PRU_SEND` 触发的输出更频繁——这是低延迟订单链路的常见配置。

---

<a id="ch30-attach"></a>

## 3. tcp_attach（30.3）与资源准备

`PRU_ATTACH` 走到 `tcp_attach`，做三件事：

| 步骤 | 动作 | 默认值/意义 |
|------|------|-------------|
| 预留缓冲 | `sbreserve` 设置 `so_snd`/`so_rcv` | `tcp_sendspace` / `tcp_recvspace` 默认 8192 字节 |
| 分配 PCB | `in_pcballoc` | 挂进全局 `tcbtable` |
| 分配控制块 | `tcp_newtcpcb` | 初始化状态、序号、定时器字段，连到 `inp->inp_ppcb` |

**HFT 关联**：默认 8192 字节对小 MSS 链路够用，但高带宽/大 MTU 场景容易成为瓶颈——缓冲太小会让发送方频繁停等。交易所网关通常会调大 SO_SNDBUF/SO_RCVBUF，本质就是改这里预留的空间。

---

<a id="ch30-close"></a>

## 4. 关闭路径：tcp_disconnect 与 tcp_usrclosed（30.4–30.5）

| 函数/请求 | 语义 |
|-----------|------|
| `tcp_disconnect` | 正常关闭：把发送缓冲残留数据发完，再发 FIN |
| `tcp_usrclosed` | 应用 `shutdown`/`close` 后的状态迁移，决定何时发 FIN |
| `tcp_drop` | 异常中止（ABORT），直接发 RST，丢弃未发数据 |

**区别**：`PRU_DISCONNECT` 追求"数据不丢"，`PRU_ABORT` 追求"立刻断开"。HFT 里如果关闭时还有未读数据，某些实现会发 RST 而不是 FIN 来让对方明确感知异常——这正是"连接 reset by peer"的常见来源之一。

---

<a id="ch30-ctl"></a>

## 5. tcp_ctloutput（30.6）：setsockopt/getsockopt 下沉

插口层 `sosetopt`/`sogetopt` → `pr_ctloutput` → `tcp_ctloutput(so, sopt)`，按 `sopt->sopt_name` 分派 `PRCO_SETOPT` / `PRCO_GETOPT`。

| 选项 | 落点 | 逐包影响 |
|------|------|----------|
| `TCP_NODELAY` | `tp->t_flags` 的 `TF_NODELAY` | 关闭 Nagle → 小包立即发，降低延迟但增加包数 |
| `TCP_MAXSEG` | `tp->t_maxseg` | 限制每段最大数据量，影响分段数 |
| 其他 TCP 选项 | 以 Net/3 `tcp.h` 定义为准 | 多为连接级参数，不在每包路径 |

**HFT 关联**：控制面调用本身是一次系统调用，不逐包发生；但它修改的标志会**逐包**参与 `tcp_output` 的决策。`TCP_NODELAY` 是低延迟系统的标准配置，代价是更多小包——需要配合网卡/队列能力评估。

---

<a id="ch30-hft"></a>

## HFT 关联：控制面决定热路径行为

| 控制面动作 | 热路径后果 |
|------------|------------|
| `TCP_NODELAY` 开 | 小包不等 ACK 立即发 → 下单延迟下降，包数上升 |
| 调大发送/接收缓冲 | 减少应用与内核之间的等待，吸收行情突发 |
| `PRU_SEND` 频繁调用 | 每次写都可能进 `tcp_output` → 批量写优于多次小写 |
| `PRU_RCVD` 后窗口更新 | 读得太慢会让窗口缩小 → 对方发送停顿 |
| 连接建立/关闭频率 | 影响 PCB 分配和 `TIME_WAIT` 累积 |
| `PRU_SLOWTIMO` | 定时器事件也走控制面入口；定时器精度影响 RTO/保活 |

**结论**：本章本身不是"每包代码"，但 HFT 调优的旋钮几乎都从这里拧动：缓冲大小、`TCP_NODELAY`、`TCP_MAXSEG`、连接复用策略。

---

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| 统一入口 | `pr_usrreq` → `tcp_usrreq(so, req, ...)`，参数含义随 `req` 变化 |
| 建连 | `PRU_ATTACH` → `tcp_attach`；`PRU_CONNECT` → 发 SYN |
| 监听 | `PRU_LISTEN` → 自动绑定 + `TCPS_LISTEN` |
| 发送 | `PRU_SEND` → 追加 `so_snd` + `tcp_output` |
| 接收 | `PRU_RCVD` → 窗口更新 + `tcp_output` |
| 关闭 | `PRU_DISCONNECT`/`tcp_disconnect` 正常；`PRU_ABORT`/`tcp_drop` 异常 |
| 定时器 | `PRU_SLOWTIMO` 经 `tcp_timers`，`nam` 携带定时器索引 |
| 选项 | `tcp_ctloutput` 处理 `PRCO_SETOPT`/`PRCO_GETOPT` |
| 默认缓冲 | `tcp_sendspace` / `tcp_recvspace` 默认 8192 字节 |

### 易混淆陷阱

1. `PRU_ATTACH` 由 `socket()` **和** `sonewconn()`（被动打开派生子插口）共同触发，不是只在应用调 `socket` 时发生。
2. `PRU_DISCONNECT` 与 `PRU_ABORT` 不同：前者发完数据再 FIN，后者直接丢弃并 RST。
3. `PRU_CONNECT2` 来自 `socketpair()`，对 TCP 无效。
4. `TCP_NODELAY` 关的是 Nagle，不是延迟 ACK；延迟 ACK 由 `TF_DELACK`/`tcp_fasttimo` 控制。
5. `PRU_SLOWTIMO` 的定时器索引用 `nam` 参数传递并左移 8 位，这是给 `tcp_trace` 看的编码，不是普通地址。

---

## 延伸阅读

- 节级：[30.2 tcp_usrreq](30.1~30.3-引言-tcp_usrreq函数-tcp_attach.md#302-tcp_usrreq-函数tcp_usrreq-function) · [30.6 tcp_ctloutput](30.4~30.7-tcp_disconnect-tcp_usrclosed-tcp_ctloutput函数-小结.md#306-tcp_ctloutput-函数tcp_ctloutput-function)
- 上一章：[ch29 TCP 输入（续）](../chapter29-tcp-input-cont/study.md) · 附录章：ch32 原始 IP（仓库未收录）
- 相关：[ch15 插口层](../chapter15-socket-layer/study.md) · [ch16 插口 I/O](../chapter16-socket-io/study.md) · [ch17 插口选项](../chapter17-socket-options/study.md)
- Linux 对照：`tcp_v4_connect` / `tcp_setsockopt` / `tcp_sendmsg`
- 一页速览：[QUICKREF 第 30 章](../QUICKREF.md)
