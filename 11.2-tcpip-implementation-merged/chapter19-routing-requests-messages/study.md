# 第 19 章：选路请求和选路消息（Routing Requests and Routing Messages）

> 按书节速记：[19.1 引言](19.1~19.3-引言-rtalloc与rtalloc1-RTFREE宏与rtfree.md#191-引言) · [19.2 rtalloc/rtalloc1](19.1~19.3-引言-rtalloc与rtalloc1-RTFREE宏与rtfree.md#192-rtalloc-与-rtalloc1) · [19.3 RTFREE/rtfree](19.1~19.3-引言-rtalloc与rtalloc1-RTFREE宏与rtfree.md#193-rtfree-宏与-rtfree) · [19.4 rtrequest](19.4~19.6-rtrequest-rt_setgate-rtinit.md#194-rtrequest路由表的统一增删改入口) · [19.5 rt_setgate](19.4~19.6-rtrequest-rt_setgate-rtinit.md#195-rt_setgate) · [19.6 rtinit](19.4~19.6-rtrequest-rt_setgate-rtinit.md#196-rtinit) · [19.7 rtredirect](19.7~19.9-rtredirect-选路消息结构-rt_missmsg.md#197-rtredirect) · [19.8 消息结构](19.7~19.9-rtredirect-选路消息结构-rt_missmsg.md#198-选路消息结构routing-message-structures) · [19.9 rt_missmsg](19.7~19.9-rtredirect-选路消息结构-rt_missmsg.md#199-rt_missmsg) · [19.10 rt_ifmsg](19.10~19.12-rt_ifmsg-rt_newaddrmsg-rt_msg1.md#1910-rt_ifmsg) · [19.11 rt_newaddrmsg](19.10~19.12-rt_ifmsg-rt_newaddrmsg-rt_msg1.md#1911-rt_newaddrmsg) · [19.12 rt_msg1](19.10~19.12-rt_ifmsg-rt_newaddrmsg-rt_msg1.md#1912-rt_msg1) · [19.13 rt_msg2](19.13~19.17-rt_msg2-sysctl_rtable-sysctl_dumpentry-sysctl_iflist-小结.md#1913-rt_msg2) · [19.14 sysctl_rtable](19.13~19.17-rt_msg2-sysctl_rtable-sysctl_dumpentry-sysctl_iflist-小结.md#1914-sysctl_rtable) · [19.15 sysctl_dumpentry](19.13~19.17-rt_msg2-sysctl_rtable-sysctl_dumpentry-sysctl_iflist-小结.md#1915-sysctl_dumpentry) · [19.16 sysctl_iflist](19.13~19.17-rt_msg2-sysctl_rtable-sysctl_dumpentry-sysctl_iflist-小结.md#1916-sysctl_iflist) · [19.17 小结](19.13~19.17-rt_msg2-sysctl_rtable-sysctl_dumpentry-sysctl_iflist-小结.md#1917-小结) · [QUICKREF §19](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`net/route.h`、`net/route.c`

## 本节核心目标

搞清"谁在改路由表、怎么改、改完怎么告诉别人"三条线：`rtrequest` 是内核内部统一的增删改入口，`rtalloc` 是转发路径上的查表与缓存入口，`rt_msghdr` + `RTM_xxx` 是内核与用户态之间的选路消息格式。HFT 关心：路由变更如何瞬间改变热路径出口，以及为什么路由抖动会造成延迟尖峰。

---

<a id="ch19-why"></a>

## 1. 机制与策略的分工

| 角色 | 职责 | 实现位置 |
|------|------|----------|
| 内核（机制） | 维护 radix 树、提供查表/增删改、把结果通知出去 | `rtrequest`、`rtalloc`、`rt_msg*` |
| 守护进程（策略） | 运行 RIP/OSPF 等协议，决定该有哪些路由 | `routed`、`gated` 等用户进程 |

内核**不运行选路协议**。用户需求通过 `PF_ROUTE` 插口送进内核（[ch20](../chapter20-routing-socket/study.md)），内核用 `rtrequest` 落盘，再用选路消息把变化广播给所有监听者。

### 新手易懂版

内核像**交通局**，只管维护地图和回答"怎么走"；`routed` 像**路况记者**，去外面收集信息后写一张条子（`RTM_ADD/DELETE`）递给交通局。交通局改完地图，还会群发一份"地图更新通知"给所有订阅者。

---

<a id="ch19-rtalloc"></a>

## 2. rtalloc / rtalloc1：查表且缓存

`rtalloc(ro)` 是对 `rn_match` 的包装，供输出路径调用：

| 步骤 | 动作 |
|------|------|
| ① | 从 `struct route`（`ro`）取出缓存的 `rtentry`；若有效直接复用 |
| ② | 未命中 → 用目的 `sockaddr` 调 `rn_match` 查 radix 树 |
| ③ | 命中后增加 `rt_refcnt`，结果写回 `ro`，后续包跳过查树 |
| ④ | 若路由带 `RTF_CLONING`，`rtalloc1` 克隆出一条精确主机路由（如 ARP 场景） |

### RTFREE 与 rtfree

| 操作 | 语义 |
|------|------|
| `RTFREE(rt)` | 宏：引用计数减一，归零才真正释放 |
| `rtfree(rt)` | 实际释放函数，清理 `rt_llinfo`、掩码等附属资源 |

**HFT 关联**：`rt_refcnt` 让热路径"查一次、用很多次"。但缓存的路由被外部 `RTM_DELETE`/`RTM_CHANGE` 改动后可能变陈旧，必须在开盘前核对 `ro->ro_rt->rt_gateway` 是否仍指向预期出口。

---

<a id="ch19-rtrequest"></a>

## 3. rtrequest：统一的路由增删改入口

函数签名（Net/3）：

```c
int rtrequest(int req, struct sockaddr *dst, struct sockaddr *gateway,
              struct sockaddr *netmask, int flags, struct rtentry **ret_nrt);
```

| `req` | 动作 |
|-------|------|
| `RTM_ADD` | 新建路由项，填 `rt_key`/`rt_mask`/`rt_gateway`/`rt_flags`，插入 radix 树 |
| `RTM_DELETE` | 从树中摘除指定键+掩码的路由，释放资源 |
| `RTM_CHANGE` | 修改已有路由的网关或标志（先查再改，必要时重建） |
| `RTM_GET` | 只查询不修改，可返回找到的 `rtentry` |

**关键辅助**：

| 函数 | 作用 |
|------|------|
| `rt_setgate` | 设置/更换 `rt_gateway`，处理网关 sockaddr 的存储与对齐 |
| `rtinit` | 接口地址变更时由 `in_ifinit` 调用，批量增删直连/广播路由 |
| `rtredirect` | 处理 ICMP 重定向：改网关并发送 `RTM_REDIRECT` 消息 |

**HFT 关联**：`RTM_ADD`/`RTM_CHANGE` 是控制面操作（进程上下文），但**下一次发包就会用到新出口**。交易网段的"路由漂移"往往就是某条 `RTM_CHANGE` 把网关换到了备链路——延迟瞬间变化，需要告警。

---

<a id="ch19-rtentry"></a>

## 4. struct rtentry 速查

| 字段 | 含义 |
|------|------|
| `rt_nodes[2]` | 内嵌的两个 radix 节点（叶子与内部节点预分配） |
| `rt_key(rt)` / `rt_mask(rt)` | 宏，取目的键 / 掩码 |
| `rt_gateway` | 下一跳 sockaddr（直连时是目的地址本身） |
| `rt_flags` | `RTF_UP` / `RTF_GATEWAY` / `RTF_HOST` / `RTF_CLONING` / `RTF_LLINFO` 等 |
| `rt_refcnt` | 引用计数，决定何时可释放 |
| `rt_ifp` / `rt_ifa` | 出接口 / 接口地址对象 |
| `rt_rmx` | 度量值（MTU、跳数、权重等） |

**连接点**：`rt_nodes[2]` 正是 [ch18](../chapter18-radix-tree-routing/study.md) 的 `radix_node`——路由项本身就是树节点，没有额外的"索引对象"。

---

<a id="ch19-msgs"></a>

## 5. 选路消息的结构（RTM_xxx）

`struct rt_msghdr` 是消息头，后面紧跟一串 `sockaddr`：

| 字段 | 作用 |
|------|------|
| `rtm_msglen` | 整条消息长度 |
| `rtm_version` | 版本号（`RTM_VERSION`） |
| `rtm_type` | 消息类型：`RTM_ADD` / `RTM_DELETE` / `RTM_CHANGE` / `RTM_GET` / `RTM_MISS` / `RTM_REDIRECT` / `RTM_IFINFO` / `RTM_NEWADDR` / `RTM_DELADDR` 等 |
| `rtm_flags` / `rtm_index` | 路由标志 / 接口索引 |
| `rtm_addrs` | 位图，标明后面跟了哪些 sockaddr |
| `rtm_pid` / `rtm_seq` | 发送进程 PID / 序号（用于匹配请求-应答） |
| `rtm_errno` / `rtm_use` / `rtm_inits` / `rtm_rmx` | 错误码 / 使用计数 / 初始化的度量位图 / 度量值 |

### sockaddr 位图（RTA_xxx）

| 位 | 含义 |
|----|------|
| `RTA_DST` | 目的地址 |
| `RTA_GATEWAY` | 网关 |
| `RTA_NETMASK` | 网络掩码 |
| `RTA_GENMASK` | 克隆掩码 |
| `RTA_IFP` / `RTA_IFA` | 接口名 / 接口地址 |
| `RTA_AUTHOR` / `RTA_BRD` | 授权者 / 广播地址 |

### 构造：rt_msg1 / rt_msg2

| 函数 | 作用 |
|------|------|
| `rt_msg1` | 按参数构造单条选路消息（含 sockaddr 变长部分） |
| `rt_msg2` | 更通用的构造，支持从现有路由项拼装 |

**sysctl 出口**：`sysctl_rtable` 配合 `sysctl_dumpentry`、`sysctl_iflist` 提供"`net.route.rtable`"等的 dump 能力——这是 `netstat -r` 的数据来源。

---

<a id="ch19-notify"></a>

## 6. 通知机制

| 函数 | 触发场景 | 发出消息 |
|------|----------|----------|
| `rt_missmsg` | 查路由失败 | `RTM_MISS` |
| `rt_ifmsg` | 接口 up/down、MTU 变化 | `RTM_IFINFO` |
| `rt_newaddrmsg` | 接口地址增删 | `RTM_NEWADDR` / `RTM_DELADDR` |

这些消息最终经 `raw_input` 投递给所有 `PF_ROUTE` 插口（[ch20 的 20.8](../chapter20-routing-socket/20.7~20.9-rt_setmetrics-raw_input-route_usrreq.md#208-raw_input内核事件广播给用户态)）。因此 `routed` 能"被动感知"接口变化，无需轮询。

### HFT 关联

- **控制面隔离**：`RTM_IFINFO`/`RTM_NEWADDR` 风暴（如频繁 up/down）会让守护进程反复重算路由，间接影响热路径出口；交易网用独立管理网卡承载这些事件。
- **可观测性**：监听 `RTM_CHANGE`/`RTM_DELETE` 可以记录每次出口切换的时间点，与成交延迟尖峰做关联分析。
- **别在热路径发消息**：`rt_msg1`/`rt_msg2` 会分配 mbuf，属于控制面开销；转发路径只做 `rtalloc` 缓存命中。

---

<a id="ch19-exam"></a>

## 7. 本章考点汇总

| 考点 | 内容 |
|------|------|
| 机制 vs 策略 | 内核管机制（`rtrequest`），`routed` 管策略 |
| 查表入口 | `rtalloc`/`rtalloc1` 包装 `rn_match`，命中后 `rt_refcnt++` 缓存 |
| 释放 | `RTFREE` 宏 + `rtfree`，引用计数归零才释放 |
| 增删改 | `rtrequest(RTM_ADD/DELETE/CHANGE/GET)`；辅助 `rt_setgate`/`rtinit`/`rtredirect` |
| 路由项 | `struct rtentry`：`rt_nodes[2]`、`rt_gateway`、`rt_flags`、`rt_ifp` |
| 消息头 | `struct rt_msghdr`：`rtm_type`/`rtm_addrs`/`rtm_seq`/`rtm_rmx` |
| 消息类型 | `RTM_ADD`/`DELETE`/`CHANGE`/`GET`/`MISS`/`REDIRECT`/`IFINFO`/`NEWADDR` |
| 通知函数 | `rt_missmsg` / `rt_ifmsg` / `rt_newaddrmsg` |
| dump | `sysctl_rtable` / `sysctl_dumpentry` / `sysctl_iflist` |

### 易混淆陷阱

1. **`rtrequest` vs `rtalloc`**：前者改表（控制面），后者查表+缓存（数据面）。
2. **`RTM_GET` 不修改表**：它只查询并可能返回 `rtentry`，别当成"取路由并删除"。
3. **`rtm_seq` 的作用**：请求与应答靠 PID+seq 配对，不是靠消息到达顺序。
4. **`rt_refcnt` 归零才释放**：直接 `rtfree` 会释放仍被缓存引用的路由，导致悬空指针。
5. **`RTA_NETMASK` vs `RTA_GENMASK`**：前者是路由掩码，后者是克隆路由的生成掩码。

---

## 延伸阅读

- 节级：[19.4 rtrequest](19.4~19.6-rtrequest-rt_setgate-rtinit.md#194-rtrequest路由表的统一增删改入口) · [19.8 选路消息结构](19.7~19.9-rtredirect-选路消息结构-rt_missmsg.md#198-选路消息结构routing-message-structures)
- 上一章：[ch18 Radix 树路由表](../chapter18-radix-tree-routing/study.md) —— `rt_nodes[2]` 就挂在那棵树上
- 前置：[ch06 IP 编址](../chapter06-ip-addressing/study.md) —— `in_ifinit` 调 `rtinit` 加直连路由
- 下一章：[ch20 选路插口](../chapter20-routing-socket/study.md) —— 消息如何进/出内核
- 后续：[ch21 ARP](../chapter21-arp/study.md) —— `RTF_CLONING` 克隆出的主机路由携带链路层信息
- Linux 对照：[12-kernel-networking](../../12-kernel-networking/) —— `rtnetlink` / `fib_nl_newroute`
- 一页速览：[QUICKREF 第 19 章](../QUICKREF.md)
