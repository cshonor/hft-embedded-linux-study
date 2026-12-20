# 第 7 章：域和协议

> 按书节速记：[7.1 引言](7.1~7.3-引言-domain与protosw结构-代码介绍.md#71-引言) · [7.2 domain/protosw](7.1~7.3-引言-domain与protosw结构-代码介绍.md#72-domain-与-protosw-结构) · [7.3 代码介绍](7.1~7.3-引言-domain与protosw结构-代码介绍.md#73-代码介绍) · [7.4 IP 域与 inetsw](7.4~7.6-IP域与protosw结构-pffindproto-pfctlinput.md#74-ip-域与-protosw-结构) · [7.5 pffindproto/pffindtype](7.4~7.6-IP域与protosw结构-pffindproto-pfctlinput.md#75-pffindproto-与-pffindtype-函数) · [7.6 pfctlinput](7.4~7.6-IP域与protosw结构-pffindproto-pfctlinput.md#76-pfctlinput) · [7.7 IP 初始化](7.7~7.9-IP初始化-sysctl系统调用-小结.md#77-ip-初始化) · [7.8 sysctl](7.7~7.9-IP初始化-sysctl系统调用-小结.md#78-sysctl-系统调用) · [7.9 小结](7.7~7.9-IP初始化-sysctl系统调用-小结.md#79-小结) · [QUICKREF §7](../QUICKREF.md)
> 编号说明：本仓 7.2=原书 7.3+7.4、7.3=原书 7.2、7.4=原书 7.5、7.5=原书 7.6、7.6=原书 7.7、7.7=原书 7.8、7.8=原书 7.9、7.9=原书 7.10。

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`sys/domain.h`、`sys/protosw.h`、`kern/uipc_domain.c`、`netinet/in_proto.c`

## 本节核心目标

搞懂内核怎么"注册和查找协议":`domain` 描述协议族（AF_INET），`protosw` 是族内每个协议的开关表（函数指针集合），`pffindproto`/`pffindtype` 负责查找，`ip_init` 建立协议号到处理函数的映射。这是插口层到具体协议的"总目录"，理解它才能明白 `socket(AF_INET, SOCK_DGRAM, 0)` 为什么选到 UDP。

---

<a id="ch07-why"></a>

## 1. 为什么需要域和协议开关表

### 战略意义

插口层是**协议无关**的：它不知道 TCP/UDP，只知道"用户要一个 SOCK_DGRAM"。怎么把"协议无关的插口请求"映射到"具体协议的函数"？靠两张表：

| 结构 | 角色 |
|------|------|
| `struct domain` | 一个协议族（如 AF_INET），持有该族的 `protosw` 数组 |
| `struct protosw` | 一个协议（如 UDP）的开关表：类型、协议号、一堆函数指针 |

```text
全局 domains 链表
   └─ inetdomain (AF_INET)
        └─ inetsw[] : [IP][ICMP][IGMP][UDP][TCP] ...  每项一个 protosw
```

### 新手易懂版

内核像一家**多语种服务大厅**：`domain` 是"语种窗口"（中文/英文/……，`AF_INET` 是中文窗口）；`protosw` 是窗口里每种业务的"办事指南"（UDP 怎么办、TCP 怎么办），上面写着"收件找谁（`pr_input`）、发货找谁（`pr_output`）、开户找谁（`pr_usrreq`）"。用户说"我要办 UDP 业务"，大厅先找到中文窗口，再查指南选到 UDP 那一页。

---

<a id="ch07-struct"></a>

## 2. domain 与 protosw 结构

### struct domain（协议族）

| 字段 | 作用 |
|------|------|
| `dom_family` | 地址族号（如 `AF_INET`） |
| `dom_name` | 名字（如 `"internet"`） |
| `dom_init` | 族的初始化函数 |
| `dom_protosw` / `dom_protoswNPROTOSW` | `protosw` 数组的首尾指针 |
| `dom_next` | 全局 `domains` 链表的下一个 |
| `dom_rtattach` 等 | 路由表相关操作 |

全局 `domains` 链表把所有族串起来。

### struct protosw（协议开关表）

| 字段组 | 代表字段 | 作用 |
|--------|----------|------|
| 标识 | `pr_type`、`pr_protocol`、`pr_domain`、`pr_flags` | 插口类型（`SOCK_DGRAM`/`SOCK_STREAM`）、协议号、所属族 |
| 输入 | `pr_input` | 收到包时调用的协议输入函数（如 `udp_input`） |
| 输出 | `pr_output` | 协议输出函数（如 `udp_output`） |
| 控制 | `pr_ctlinput`、`pr_ctloutput` | 底层控制事件 / 插口选项 |
| 用户请求 | `pr_usrreq` | 插口层下发的 `PRU_*` 请求（如 `udp_usrreq`） |
| 定时器 | `pr_fasttimo`、`pr_slowtimo` | 周期处理 |
| 初始化 | `pr_init` | 协议初始化 |

**关键**：`protosw` 用函数指针把"协议无关的插口层"和"协议相关的实现"解耦。新增协议 = 加一个 `protosw` 表项。

---

<a id="ch07-inet"></a>

## 3. IP 的 domain 与 protosw（7.4）

| 对象 | 定义位置 | 内容 |
|------|----------|------|
| `inetdomain` | `netinet/in_proto.c` | `dom_family = AF_INET`，`dom_name = "internet"` |
| `inetsw[]` | `netinet/in_proto.c` | IPv4 的 `protosw` 数组：IP、ICMP、IGMP、UDP、TCP 各一项 |

`inetsw[]` 中 UDP 一项大致填法：

| 字段 | 值 |
|------|----|
| `pr_type` | `SOCK_DGRAM` |
| `pr_protocol` | `IPPROTO_UDP` |
| `pr_input` | `udp_input` |
| `pr_output` | `udp_output` |
| `pr_usrreq` | `udp_usrreq` |

**查找链**：`socket(AF_INET, SOCK_DGRAM, 0)` → `pffindtype` → 在 `inetsw[]` 里找 `pr_type == SOCK_DGRAM` 的项 → 找到 UDP 的 `protosw` → 插口层之后都通过它的函数指针操作。

---

<a id="ch07-lookup"></a>

## 4. 查找函数：pffindproto / pffindtype

| 函数 | 查找依据 | 典型用途 |
|------|----------|----------|
| `pffindproto(family, protocol, type)` | 族 + 协议号（+ 类型） | 指定协议号时（如 `IPPROTO_UDP`） |
| `pffindtype(family, type)` | 族 + 插口类型 | 协议号为 0 时（`socket(AF_INET, SOCK_STREAM, 0)` → TCP） |

两者都在 `kern/uipc_domain.c`，遍历全局 `domains` 链表和族内 `protosw` 数组。它们是**控制面**操作（建 socket 时调用），不在收包热路径。

### HFT 关联

| 关注点 | 在这套机制里的位置 |
|--------|--------------------|
| 每包延迟 | 收包分用走 `ip_protox[]` O(1) 索引 + 一次 `pr_input` 间接调用，不是这里的链表遍历 |
| 建连延迟 | `pffindproto`/`pffindtype` 只在 `socket()` 时跑一次，连接建立后可忽略 |
| 缓存局部性 | `ip_protox[]` 是 256 项小数组，常驻 L1 cache，分用几乎无内存访问成本 |
| 首包延迟 | 协议未注册（`ip_protox[]` 映射为 0）的包直接丢；自定义协议须先注册 `protosw` |
| 抓包 | 分用前的 BPF tap 在第 4 章 `ether_input`，与 `protosw` 无关——抓包不受协议开关表影响 |
| 旁路 | DPDK/AF_XDP 完全绕开 `domain`/`protosw`，也就不吃这套分用开销 |

---

<a id="ch07-init"></a>

## 5. pfctlinput / ip_init / sysctl

### pfctlinput（7.6）

对**所有 domain 的所有协议**调用其 `pr_ctlinput`，用于广播"底层控制事件"（如路由/接口变化）。它是"一对多"的通知机制。

### ip_init（7.7）

`ip_init`（`netinet/ip_input.c`）做两件关键事：

| 动作 | 说明 |
|------|------|
| 初始化 IP 全局量 | `ip_id`（标识计数器）、TTL 等 |
| 建立 `ip_protox[]` 映射 | 把 IP 协议号（如 `IPPROTO_UDP`）映射到 `inetsw[]` 中对应 `protosw` 的索引 |

**热路径意义**：`ipintr` 收到包后，用 `ip_protox[ip->ip_p]` 直接索引到 `protosw`，再调 `pr_input`——**O(1) 数组查表**，是收包分用的快路径。协议没注册（映射为 0）的包会被丢弃。

### sysctl（7.8）

4.4BSD 引入 `sysctl` MIB，用名字（如 `net.inet.ip.forwarding`）读写内核参数。

| 用途 | HFT 相关 |
|------|----------|
| 运行时调参 | 改 socket 缓冲、IP 转发等，`ifconfig`/`sysctl` 命令的后端 |
| 无需重启 | 控制面动态调整，避免停机 |

---

<a id="ch07-exam"></a>

## 6. 本章考点汇总

| 考点 | 内容 |
|------|------|
| 两个结构 | `domain`（协议族）、`protosw`（协议开关表/函数指针集合） |
| Internet 实例 | `inetdomain` + `inetsw[]`（IP/ICMP/IGMP/UDP/TCP 各项） |
| 查找 | `pffindproto`（按协议号）、`pffindtype`（按插口类型），控制面 |
| 分发表 | `ip_protox[]` 由 `ip_init` 建立，`ipintr` 用它 O(1) 找 `pr_input` |
| 控制通知 | `pfctlinput` 广播 `pr_ctlinput` 给所有协议 |
| 调参 | `sysctl` MIB，运行时读写内核参数 |

### 易混淆陷阱

1. **`domain` vs `protosw`**：前者是"族"（AF_INET），后者是族内"一个协议的开关表"。一个 domain 有多个 protosw。
2. **`pffindproto` vs 热路径查表**：`pffindproto`/`pffindtype` 是建 socket 时的控制面查找；收包热路径用 `ip_protox[]` 数组索引，不是每次都遍历。
3. **`pr_input` vs `pr_usrreq`**：`pr_input` 是数据从网卡进来时调；`pr_usrreq` 是插口层（系统调用）下发时调。方向相反。
4. **`pfctlinput` vs `pr_ctlinput`**：前者是"广播给所有协议"的函数，后者是"单个协议的控制处理函数"。

---

## 延伸阅读

- 节级：[7.2 domain 与 protosw](7.1~7.3-引言-domain与protosw结构-代码介绍.md#72-domain-与-protosw-结构) · [7.5 pffindproto 与 pffindtype](7.4~7.6-IP域与protosw结构-pffindproto-pfctlinput.md#75-pffindproto-与-pffindtype-函数)
- 上一章：[ch06 IP 编址](../chapter06-ip-addressing/study.md) —— `in_control` 由 `protosw.pr_ctloutput`/`pr_usrreq` 路径找到
- 下一章：[ch08 IP](../chapter08-ip-protocol/study.md) —— `ipintr` 用 `ip_protox[]` 分用
- 前置：[ch01 API](../chapter01-overview/study.md#ch01-api) —— `socket` 系统调用
- 后续：[ch15 插口层](../chapter15-socket-layer/study.md) —— `pr_usrreq` 的 `PRU_*` 请求
- Linux 对照：[12-kernel-networking](../../12-kernel-networking/) —— `inet_protosw` / `net_proto_family`
- 一页速览：[QUICKREF 第 7 章](../QUICKREF.md)
