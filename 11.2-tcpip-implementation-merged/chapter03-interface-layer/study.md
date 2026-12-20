# 第 3 章：接口层

> 按书节速记：[3.1 引言](3.1~3.3-引言-ifnetifaddrsockadd-sockaddr结构.md#31-引言) · [3.2 ifnet/ifaddr](3.1~3.3-引言-ifnetifaddrsockadd-sockaddr结构.md#32-ifnet--ifaddr--sockaddr-结构) · [3.3 sockaddr](3.1~3.3-引言-ifnetifaddrsockadd-sockaddr结构.md#33-sockaddr-结构) · [3.4 特化](3.4~3.6-ifnet与ifaddr特化-if_attach与ifinit-代码介绍.md#34-ifnet-与-ifaddr-特化) · [3.5 if_attach/ifinit](3.4~3.6-ifnet与ifaddr特化-if_attach与ifinit-代码介绍.md#35-if_attach-与-ifinit) · [3.6 代码介绍](3.4~3.6-ifnet与ifaddr特化-if_attach与ifinit-代码介绍.md#36-代码介绍) · [3.7 初始化概览](3.7~3.11-网络初始化概览-以太网初始化-SLIP初始化-环回初始化-小结.md#37-网络初始化概览) · [3.8 以太网初始化](3.7~3.11-网络初始化概览-以太网初始化-SLIP初始化-环回初始化-小结.md#38-以太网初始化) · [3.9 SLIP 初始化](3.7~3.11-网络初始化概览-以太网初始化-SLIP初始化-环回初始化-小结.md#39-slip-初始化) · [3.10 环回初始化](3.7~3.11-网络初始化概览-以太网初始化-SLIP初始化-环回初始化-小结.md#310-环回初始化) · [3.11 小结](3.7~3.11-网络初始化概览-以太网初始化-SLIP初始化-环回初始化-小结.md#311-小结) · [QUICKREF §3](../QUICKREF.md)
> 编号说明：本仓 3.2=原书 3.3+3.4、3.3=原书 3.5、3.4=原书 3.6、3.5=原书 3.11+3.12、3.6=原书 3.2、3.7~3.11=原书 3.7~3.10/3.13。

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`sys/if.h`、`net/if.c`、`net/if_ethersubr.c`、`net/if_sl.c`、`net/if_loop.c`

## 本节核心目标

搞懂内核怎么"抽象一块网卡"：三个结构（`ifnet` / `ifaddr` / `sockaddr`）分别管设备、管地址、管通用地址格式；两个函数（`if_attach` / `ifinit`）负责把网卡挂进内核并完成初始化。这一层是协议层与驱动之间的契约，HFT 关心的多队列、多 IP、接口标志都落在这里。

---

<a id="ch03-why"></a>

## 1. 为什么需要接口层

### 战略意义

协议层（`ip_output`）不应该知道网卡是以太网还是 SLIP。接口层提供一层**统一抽象**：协议层只调用 `ifnet` 里的函数指针，具体驱动负责实现。

| 目标 | 手段 |
|------|------|
| 协议与驱动解耦 | `struct ifnet` 里放函数指针（`if_output`、`if_start`、`if_ioctl`） |
| 一个网卡多个地址 | `ifnet` 挂一条 `ifaddr` 链表 |
| 各类地址统一表示 | `struct sockaddr` 通用头 + 协议专用后缀 |
| 统一管理所有网卡 | 全局 `ifnet` 链表，`if_attach` 挂入、`ifinit` 初始化 |

### 新手易懂版

内核把每块网卡看成一台"通用机器"：机器身上有一张**说明书**（`ifnet`），写明"怎么开机"（`if_init`）、"怎么发货"（`if_output`）、"怎么配置"（`if_ioctl`）。协议层只看说明书，不关心机器内部是电的还是光的。一台机器可以贴多个**地址标签**（`ifaddr`），标签格式统一（`sockaddr`）。

---

<a id="ch03-ifnet"></a>

## 2. ifnet：网卡的"说明书"

`struct ifnet` 是接口层的中心对象。关键字段：

| 字段组 | 代表字段 | 作用 |
|--------|----------|------|
| 链表 | `if_next` | 串起全局所有接口 |
| 地址 | `if_addrlist` | 挂在该接口上的 `ifaddr` 链表 |
| 标识 | `if_name`、`if_unit`、`if_index` | 名字（如 `le0`）、单元号、内核索引 |
| 状态 | `if_flags`、`if_timer` | 标志位（见下表）、超时计时 |
| 函数指针 | `if_init`、`if_output`、`if_start`、`if_ioctl`、`if_reset`、`if_watchdog` | 驱动实现的操作 |
| 输出队列 | `if_snd`（`struct ifqueue`） | 待发送的 mbuf 队列 |
| 统计 | `if_ipackets`、`if_opackets`、`if_ibytes`、`if_obytes`、`if_iqdrops`、`if_noproto` | 收发计数、丢包计数 |

### 常用 if_flags

| 标志 | 含义 |
|------|------|
| `IFF_UP` | 接口已启用（管理状态） |
| `IFF_RUNNING` | 资源已分配、可收发（运行状态） |
| `IFF_LOOPBACK` | 环回接口 |
| `IFF_POINTOPOINT` | 点对点链路（如 SLIP） |
| `IFF_BROADCAST` | 支持广播 |
| `IFF_MULTICAST` | 支持多播 |
| `IFF_PROMISC` | 混杂模式（抓包相关） |
| `IFF_NOARP` | 不做 ARP 解析（如环回） |

**HFT 要点**：`if_snd` 是输出侧的第一个排队点。队列深度配置（`ifqmaxlen`）直接影响突发流量下的丢包与延迟；多队列网卡在 BSD 时代还没有，现代 Linux 用多 `tx queue` + RSS 解决。

---

<a id="ch03-ifaddr"></a>

## 3. ifaddr 与 sockaddr：地址的表示

### struct ifaddr（接口地址对象）

| 字段 | 作用 |
|------|------|
| `ifa_next` | 同一接口上的下一个地址 |
| `ifa_ifp` | 反向指回所属 `ifnet` |
| `ifa_addr` | 地址本身（`struct sockaddr *`） |
| `ifa_netmask` / `ifa_dstaddr` / `ifa_broadaddr` | 掩码、点对点目的地址、广播地址（union） |
| `ifa_link` | radix 树节点，把地址挂进路由表 |
| `ifa_refcnt` | 引用计数 |

**关键点**：`ifaddr` 既是"接口的地址"，也是"路由表里的一个节点"——`ifa_link` 把它接入 radix 树（第 18 章）。地址配置和路由是一体的。

### struct sockaddr（通用地址格式）

| 字段 | 长度 | 作用 |
|------|------|------|
| `sa_len` | 1 字节 | 整个地址长度（变长） |
| `sa_family` | 1 字节 | 地址族（如 `AF_INET`） |
| `sa_data` | 14 字节 | 协议专用数据 |

`ifaddr` 只认 `sockaddr` 的通用头，具体解释由协议族完成（IPv4 解释成 `sockaddr_in`，见第 6 章）。

### HFT 关联

- **多 IP 绑定**：一块网卡可以有多个 `ifaddr`。交易所行情网卡常绑多个 IP（不同行情源），路由查找时要选对源地址——`ifaddr` 链表就是源头。
- **缓存局部性**：`ifaddr` 链表短（通常几个），查找开销可忽略；但每次 `ip_output` 都要从 `ifnet` 找到`ifaddr`，链路越短越好。

---

<a id="ch03-attach"></a>

## 4. if_attach 与 ifinit（3.5、3.6）

### if_attach：登记到内核

| 动作 | 说明 |
|------|------|
| 分配 `if_index` | 内核给接口一个唯一索引（从 1 开始） |
| 挂入全局链表 | 加入 `ifnet` 全局链表 |
| 初始化 `if_snd` | 设置输出队列最大长度（`ifqmaxlen`） |
| 准备 `if_addrlist` | 地址链表初始为空，后续由地址配置填充 |

驱动在初始化末尾调用 `if_attach`，接口才算"被内核看见"。

### ifinit：启动所有接口

系统引导时调用 `ifinit()`，遍历全局 `ifnet` 链表，对每个接口调用其 `if_init` 函数指针。它只负责"开机"，不配置 IP 地址——地址配置是第 6 章 `in_control` 的事。

### 三类接口的初始化

| 接口 | 初始化函数 | 特点 |
|------|-----------|------|
| 以太网 | 驱动自身（书中以 `leinit` 为例，Lance 卡） | 填 `if_output = ether_output`、`if_start = lestart`，`if_attach` |
| SLIP | `slinit` / `slopen` | 作为 tty 线路规程注册，打开 tty 时 `if_attach` |
| 环回 | `loopattach` | 创建全局 `loif`，置 `IFF_LOOPBACK|IFF_UP`，无真实硬件 |

### HFT 关联

- **环回基线**：`loif` 没有硬件中断、没有 DMA，是测量"纯协议栈开销"的最短路径。HFT 做基准时先在环回上量，再对比物理网卡，差值就是驱动/硬件成本。
- **接口索引**：`if_index` 在抓包（`pcap`）和路由消息里都会出现，换算接口时要用到。

---

<a id="ch03-exam"></a>

## 5. 本章考点汇总

| 考点 | 内容 |
|------|------|
| 三个结构 | `ifnet`（设备）、`ifaddr`（地址）、`sockaddr`（通用地址格式） |
| ifnet 核心 | 函数指针（`if_output`/`if_start`/`if_ioctl`）+ `if_snd` 输出队列 + `if_flags` |
| 地址挂接 | `ifnet.if_addrlist` → `ifaddr` 链表；`ifaddr` 同时是 radix 节点 |
| 注册 | `if_attach` 分配 `if_index` 并挂全局链表；`ifinit` 引导时逐个 `if_init` |
| 三类接口 | 以太网（`leinit`）、SLIP（`slinit`/`slopen`）、环回（`loopattach`/`loif`） |
| 标志 | `IFF_UP`（管理）≠ `IFF_RUNNING`（实际可用） |

### 易混淆陷阱

1. **`IFF_UP` vs `IFF_RUNNING`**：前者是"管理员启用了"，后者是"驱动真的准备好了"。`ifconfig up` 只置前者；驱动初始化完成才置后者。
2. **`ifaddr` vs `sockaddr`**：`ifaddr` 是"接口的一个地址对象"（含链表、反向指针、radix 节点）；`sockaddr` 只是"地址字节串的通用头部"。
3. **`if_attach` vs `ifinit`**：`if_attach` 由驱动调用做"登记"；`ifinit` 由内核引导调用做"启动"。
4. **`if_output` vs `if_start`**：`if_output` 是协议层下发的入口（加首部、排队）；`if_start` 是驱动真正把队列里的包send出去。

---

## 延伸阅读

- 节级：[3.2 ifnet / ifaddr / sockaddr](3.1~3.3-引言-ifnetifaddrsockadd-sockaddr结构.md#32-ifnet--ifaddr--sockaddr-结构) · [3.5 if_attach 与 ifinit](3.4~3.6-ifnet与ifaddr特化-if_attach与ifinit-代码介绍.md#35-if_attach-与-ifinit)
- 上一章：[ch01 概述](../chapter01-overview/study.md) · [ch02 mbuf](../chapter02-mbuf/study.md)
- 下一章：[ch04 以太网接口](../chapter04-ethernet-interface/study.md) —— 本章的 `if_output` 在以太网里就是 `ether_output`
- 后续：[ch06 IP 编址](../chapter06-ip-addressing/study.md) —— 地址怎么填进 `ifaddr`
- Linux 对照：[12-kernel-networking](../../12-kernel-networking/) —— `net_device`
- 一页速览：[QUICKREF 第 3 章](../QUICKREF.md)
