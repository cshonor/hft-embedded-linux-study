# 第 20 章：选路插口（Routing Sockets）

> 按书节速记：[20.1 引言](20.1~20.3-引言-选路域与protosw-选路控制块.md#201-引言) · [20.2 routedomain/protosw](20.1~20.3-引言-选路域与protosw-选路控制块.md#202-选路域与-protosw) · [20.3 rawcb](20.1~20.3-引言-选路域与protosw-选路控制块.md#203-选路控制块) · [20.4 raw_init](20.4~20.6-raw_init-route_output-rt_xaddrs.md#204-raw_init) · [20.5 route_output](20.4~20.6-raw_init-route_output-rt_xaddrs.md#205-route_output用户消息进入内核) · [20.6 rt_xaddrs](20.4~20.6-raw_init-route_output-rt_xaddrs.md#206-rt_xaddrs) · [20.7 rt_setmetrics](20.7~20.9-rt_setmetrics-raw_input-route_usrreq.md#207-rt_setmetrics) · [20.8 raw_input](20.7~20.9-rt_setmetrics-raw_input-route_usrreq.md#208-raw_input内核事件广播给用户态) · [20.9 route_usrreq](20.7~20.9-rt_setmetrics-raw_input-route_usrreq.md#209-route_usrreq) · [20.10 raw_usrreq](20.10~20.12-raw_usrreq-raw_attachraw_detach-小结.md#2010-raw_usrreq) · [20.11 raw_attach/detach/disconnect](20.10~20.12-raw_usrreq-raw_attachraw_detach-小结.md#2011-raw_attachraw_detach-与-raw_disconnect) · [20.12 小结](20.10~20.12-raw_usrreq-raw_attachraw_detach-小结.md#2012-小结) · [QUICKREF §20](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`net/route.c`、`net/raw_cb.c`、`net/raw_usrreq.c`、`netinet/in.c`

## 本节核心目标

搞懂用户态如何通过一个 `PF_ROUTE` 插口与内核路由表对话：进程发 `RTM_ADD/DELETE/CHANGE/GET` 消息改表（走 `route_output`），内核把接口/地址/路由变化主动 push 给所有监听插口（走 `raw_input`）。这是 `route` 命令和 `routed` 守护进程共用的通道，也是"内核管机制、守护进程管策略"这条分界线的具体落地。

---

<a id="ch20-why"></a>

## 1. 为什么需要专门的插口

| 需求 | 普通插口不够的原因 | PF_ROUTE 的解法 |
|------|--------------------|-----------------|
| 发送路由变更 | `ioctl` 接口不统一、无法携带多条 sockaddr | 用选路消息（[ch19 19.8](../chapter19-routing-requests-messages/19.7~19.9-rtredirect-选路消息结构-rt_missmsg.md#198-选路消息结构routing-message-structures)） |
| 接收内核事件 | 没有"订阅路由变化"的机制 | 所有 PF_ROUTE 插口都能收到广播 |
| 多守护进程共存 | 广播需要多接收者 | 控制块链表逐个投递 |

### 新手易懂版

内核在墙上挂了一块**公告板**（选路插口）。`route` 命令上去贴一张"新增路由"的条子，`routed` 守在公告板前，看到接口变化的新公告就重新算路线、再贴回新条子。任何想看路由变化的人都可以来这块板前排队订阅。

---

<a id="ch20-domain"></a>

## 2. routedomain 与 protosw

`PF_ROUTE` 域在协议域框架（[ch07](../chapter07-domains-protocols/study.md)）中注册：

| 结构 | 作用 |
|------|------|
| `routedomain` | `domain` 实例，`dom_family = PF_ROUTE`，提供 `dom_init` 等入口 |
| `protosw` | 该域下的协议交换：`pr_type = SOCK_RAW`、`pr_usrreq = route_usrreq`、`pr_output = route_output` 等 |

**关键**：选路域只有一种 `SOCK_RAW` 插口；`route_usrreq` 再按具体 `PRU_xxx` 分派，`PRU_SEND` 最终落到 `route_output`。

---

<a id="ch20-cb"></a>

## 3. 选路控制块（struct rawcb）

每个 PF_ROUTE 插口有一个 `struct rawcb`，链在全局双向链表里：

| 字段 | 作用 |
|------|------|
| `rcb_socket` | 指回插口 |
| `rcb_addr` / `rcb_faddr` | 本地/远端地址（选路域中基本不用） |
| `rcb_next` / `rcb_prev` | 控制块链表指针，`raw_input` 逐个遍历 |
| `rcb_soopt` | 插口选项（如过滤收到的消息类型） |

`raw_init` 在域初始化时建立链表头；`raw_attach`/`raw_detach` 在插口创建/关闭时挂入/摘除控制块。

---

<a id="ch20-output"></a>

## 4. route_output：用户 → 内核

进程 `sendmsg()` 一条选路消息后的内核路径：

```text
sendmsg → sosend → route_usrreq(PRU_SEND) → route_output
   → 解析 rtm_type 与 rtm_addrs
   → rt_xaddrs 拆解 sockaddr
   → 按类型调 rtrequest(RTM_ADD/DELETE/CHANGE/GET)
   → rt_setmetrics 应用度量
   → 构造应答，回送 rtm_errno / rtm_seq
```

| 函数 | 作用 |
|------|------|
| `route_output` | 解析消息、执行请求、回应答的核心函数 |
| `rt_xaddrs` | 按 `rtm_addrs` 位图把消息拆成 `dst`/`gateway`/`netmask` 等 sockaddr 指针 |
| `rt_setmetrics` | 把 `rtm_inits`/`rtm_rmx` 中的度量写入路由项 |

### HFT 关联

- `route add` 命令走的就是这条路：**控制面操作，不在收发热路径**；
- 大量 `RTM_ADD`（如守护进程批量下发）会分配 mbuf 并加锁，短时抢占 CPU；
- 热路径只做 `rtalloc` 缓存命中，绝不经过 `route_output`。

---

<a id="ch20-input"></a>

## 5. raw_input：内核 → 用户

内核有路由事件时（[ch19 19.9–19.11](../chapter19-routing-requests-messages/study.md#ch19-notify)），`rt_missmsg`/`rt_ifmsg`/`rt_newaddrmsg` 构造消息后调用 `raw_input`：

1. 遍历 `rawcb` 全局链表；
2. 对每个插口检查选项过滤（如只收特定 `rtm_type`）；
3. 把消息 `sbappend` 到插口接收缓冲；
4. 唤醒阻塞在 `recvfrom` 的进程。

### route 与 routed 的分工

| 工具 | 行为 |
|------|------|
| `route` | **一次性命令**：发 `RTM_ADD`/`RTM_DELETE`/`RTM_GET`，读应答后退出 |
| `routed` | **常驻守护进程**：监听 `RTM_IFINFO`/`RTM_NEWADDR`，运行选路协议，回写 `RTM_ADD`/`RTM_DELETE` |

**内核与用户态同步的本质**：内核只维护表，用户态决定表里该有什么；双向同步靠"消息进（`route_output`）+ 消息出（`raw_input`）"这一对通道完成。

### HFT 关联

| 场景 | 影响 |
|------|------|
| 监听 `PF_ROUTE` 做可观测性 | 记录每次出口切换与接口 flap，关联成交延迟 |
| 管理网卡隔离 | 把 `routed`/BGP 等控制面流量放到独立网卡，避免与行情/订单抢中断 |
| 路由收敛抖动 | 大量 `RTM_*` 消息 → 守护进程重算 → 热路径出口不稳定 |
| 接收缓冲溢出 | 事件风暴时插口接收缓冲满，消息被丢弃，监控出现盲区 |

---

<a id="ch20-usrreq"></a>

## 6. usrreq 与公共例程

| 函数 | 角色 |
|------|------|
| `route_usrreq` | 选路域的 `pr_usrreq`；把 `PRU_xxx` 转发给公共例程 |
| `raw_usrreq` | 公共子例程，处理 `PRU_ATTACH`/`DETACH`/`SEND`/`DISCONNECT` 等 |
| `raw_attach` / `raw_detach` | 控制块的挂入/摘除 |
| `raw_disconnect` | 断开连接（选路插口总是"已连接"） |

**细节**：`PRU_CONNECT2`（`socketpair`）不支持；`PRU_SOCKADDR`（`getsockname`）返回错误；`PRU_PEERADDR` 返回内核设置的 `route_src`。这些都是"选路插口不是普通网络连接"的体现。

---

<a id="ch20-exam"></a>

## 7. 本章考点汇总

| 考点 | 内容 |
|------|------|
| 域 | `PF_ROUTE` 域，`SOCK_RAW` 插口，`routedomain` + `protosw` |
| 控制块 | `struct rawcb`，全局双向链表，`raw_init` 初始化 |
| 发方向 | `route_output` → `rt_xaddrs` → `rtrequest` → `rt_setmetrics` |
| 收方向 | `raw_input` 遍历 `rawcb` 链表，按插口选项过滤后投递 |
| usrreq | `route_usrreq` 分派，`raw_usrreq` 公共处理 |
| 工具 | `route` 一次性命令；`routed` 常驻守护进程 |
| 同步机制 | 消息进 + 消息出，内核管机制、用户态管策略 |

### 易混淆陷阱

1. **`route_output` vs `raw_input`**：前者是用户→内核（写表），后者是内核→用户（广播事件）。
2. **`route_usrreq` vs `raw_usrreq`**：前者是选路域专用入口，后者是所有 raw 插口共用的子例程。
3. **`rt_xaddrs` 不是构造消息**：它是**解析**消息里的 sockaddr 位图；构造在 `rt_msg1`/`rt_msg2`。
4. **选路插口支持 `bind` 吗**：不支持；`PRU_SOCKADDR` 返回错误。
5. **`routed` 不是内核线程**：它是用户进程，靠 PF_ROUTE 消息与内核交互。

---

## 延伸阅读

- 节级：[20.5 route_output](20.4~20.6-raw_init-route_output-rt_xaddrs.md#205-route_output用户消息进入内核) · [20.8 raw_input](20.7~20.9-rt_setmetrics-raw_input-route_usrreq.md#208-raw_input内核事件广播给用户态)
- 上一章：[ch19 选路请求和选路消息](../chapter19-routing-requests-messages/study.md) —— 消息的构造方与语义
- 前置：[ch07 域和协议](../chapter07-domains-protocols/study.md) —— `domain`/`protosw` 框架
- 前置：[ch15 插口层](../chapter15-socket-layer/study.md) —— `PRU_xxx` 从哪来
- 后续：[ch21 ARP](../chapter21-arp/study.md) —— 路由命中后解析链路层地址
- Linux 对照：[12-kernel-networking](../../12-kernel-networking/) —— netlink `NETLINK_ROUTE`
- 一页速览：[QUICKREF 第 20 章](../QUICKREF.md)
