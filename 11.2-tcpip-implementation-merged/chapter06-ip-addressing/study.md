# 第 6 章：IP 编址

> 按书节速记：[6.1 引言](6.1~6.3-引言-sockaddr_in-地址指派.md#61-引言) · [6.2 sockaddr_in/in_ifaddr](6.1~6.3-引言-sockaddr_in-地址指派.md#62-sockaddr_in-与-in_ifaddr-结构) · [6.3 地址指派](6.1~6.3-引言-sockaddr_in-地址指派.md#63-地址指派) · [6.4 in_control](6.4~6.7-in_control函数-接口ioctl处理-Internet与ifnet工具函数-小结.md#64-in_control-函数与地址-ioctl) · [6.5 接口 ioctl](6.4~6.7-in_control函数-接口ioctl处理-Internet与ifnet工具函数-小结.md#65-接口-ioctl-处理) · [6.6 工具函数](6.4~6.7-in_control函数-接口ioctl处理-Internet与ifnet工具函数-小结.md#66-internet-与-ifnet-工具函数) · [6.7 小结](6.4~6.7-in_control函数-接口ioctl处理-Internet与ifnet工具函数-小结.md#67-小结) · [QUICKREF §6](../QUICKREF.md)
> 编号说明：本仓 6.2=原书 6.4+6.5、6.3=原书 6.6、6.4=原书 6.6.2、6.5=原书 6.7、6.6=原书 6.8+6.9、6.7=原书 6.10。

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/in.h`、`netinet/in_var.h`、`netinet/in.c`

## 本节核心目标

搞清 IP 地址在内核里"住在哪里、怎么被配置":`sockaddr_in` 是 IPv4 地址的通用信封，`in_ifaddr` 把"接口的一个 IPv4 地址"包成一个对象，`in_control` 处理 `SIOC*IFADDR` 系列 ioctl，`in_ifinit` 完成地址落盘与路由登记。HFT 关心的一块网卡多 IP、掩码决定直连路由，都在这章定型。

---

<a id="ch06-why"></a>

## 1. 本章在栈中的位置

### 战略意义

第 3 章的 `ifaddr`/`sockaddr` 是通用抽象，本章填进 IPv4 的血肉：

| 通用（ch3） | IPv4 专用（ch6） | 关系 |
|-------------|------------------|------|
| `struct sockaddr` | `struct sockaddr_in` | 前者是头，后者加 `sin_port`/`sin_addr` |
| `struct ifaddr` | `struct in_ifaddr` | 后者把前者放**最前面**，可安全强转 |
| `ifnet.if_addrlist` | `in_ifaddrhead` 全局链表 | 接口的 IPv4 地址串在这里 |
| `ifioctl` | `in_control` | 地址类 ioctl 转给协议处理 |

### 新手易懂版

第 3 章造了"通用地址信封"和"通用地址标签"，本章把它们印成"IPv4 专用版"：信封上写清端口号和 32 位 IP，标签上再记网络号、掩码、广播地址。配置地址（`#ifconfig`）就是往标签上写字，并顺手在"城市地图"（路由表）里登记。

---

<a id="ch06-struct"></a>

## 2. sockaddr_in 与 in_ifaddr

### struct sockaddr_in（IPv4 地址信封）

| 字段 | 含义 |
|------|------|
| `sin_len` | 结构长度（16） |
| `sin_family` | `AF_INET` |
| `sin_port` | 16 位端口（网络字节序） |
| `sin_addr` | 32 位 IPv4 地址（`struct in_addr`） |
| `sin_zero[8]` | 填充，使长度与通用 `sockaddr` 一致 |

### struct in_ifaddr（接口的 IPv4 地址对象）

| 字段 | 含义 |
|------|------|
| `ia_ifa` | **内嵌的通用 `ifaddr`，必须是第一个字段**（C 的"继承"手法） |
| `ia_addr` | 接口自身的 IPv4 地址（`sockaddr_in`） |
| `ia_dstaddr` / `ia_broadaddr` | 点对点目的地址 / 广播地址（union 复用） |
| `ia_sockmask` | 网络掩码（`sockaddr_in` 形式） |
| `ia_net` / `ia_netmask` | 网络号 / 掩码（便于快速比较） |
| `ia_next` | 全局 `in_ifaddr` 链表的下一个 |

**关键设计**：`ia_ifa` 在最前面，所以 `in_ifaddr *` 可以强转成 `ifaddr *` 传给通用代码；反过来只有确认 `sa_family == AF_INET` 才能转回。

### 地址的两条链表

| 链表 | 挂在哪 | 用途 |
|------|--------|------|
| `ifnet.if_addrlist` | 每个接口 | 该接口的所有地址（各协议族混合） |
| 全局 `in_ifaddr` 链表 | 内核全局 | 所有 IPv4 地址，供源地址选择、广播等遍历 |

---

<a id="ch06-control"></a>

## 3. in_control：地址配置入口

`in_control(so, cmd, data, ifp)` 是 IPv4 的 ioctl 处理器，由 `ifioctl` 在识别地址族后转调。

| ioctl 命令 | 作用 | 关键动作 |
|-----------|------|----------|
| `SIOCSIFADDR` | **设置**接口主地址 | 调 `in_ifinit` 落地址、算网络/掩码、加路由 |
| `SIOCGIFADDR` | 读取接口地址 | 从 `ia_addr` 拷出 |
| `SIOCSIFNETMASK` | 设置网络掩码 | 更新 `ia_sockmask`/`ia_netmask` |
| `SIOCGIFNETMASK` | 读取掩码 | 拷出 |
| `SIOCAIFADDR` | **新增别名地址**（alias） | 分配新 `in_ifaddr`，调 `in_ifinit`，挂入链表 |
| `SIOCDIFADDR` | **删除**地址 | 从链表/路由表摘除，释放 `in_ifaddr` |

### 从 ifconfig 到 in_control

```text
用户 ifconfig le0 10.0.0.1 netmask 255.255.255.0
   │  ioctl(SIOCSIFADDR)
   ▼
socket 层 → ifioctl →（AF_INET）→ in_control → in_ifinit
```

### HFT 关联

- **多 IP 别名**：行情网卡常绑多个 IP（`SIOCAIFADDR`），每个 IP 一个 `in_ifaddr`。源地址选择要遍历链表，链越长越慢——但通常很短，可忽略。
- **掩码决定直连路由**：掩码配错会让本应直连的行情源走网关，平白多一次跳转和延迟。检查 `SIOCSIFNETMASK` 的配置是排障第一步。
- **配置期操作**：地址 ioctl 是控制面（进程上下文），不在收发热路径，但影响热路径的路由查找结果。

---

<a id="ch06-ifinit"></a>

## 4. in_ifinit：地址落盘

`in_ifinit(ifp, ia, sin, scrub)` 被 `in_control` 调用，完成：

| 步骤 | 动作 |
|------|------|
| ① | 把 `sin` 里的地址写入 `ia_addr` |
| ② | 根据掩码算出 `ia_net`（网络号）、`ia_netmask` |
| ③ | 通过 `rtrequest` 在路由表加入接口的直连路由（网络路由、广播路由） |
| ④ | 处理点对点/广播地址的特殊情况 |
| ⑤ | 清理旧的 ARP 条目（地址变了，缓存失效） |

**关键**：`in_ifinit` 不只"写个地址"，它同时把**路由表更新**了——地址和直连路由是一体的（呼应第 3 章 `ifa_link` 接入 radix 树）。

---

<a id="ch06-exam"></a>

## 5. 本章考点汇总

| 考点 | 内容 |
|------|------|
| 地址信封 | `sockaddr_in`：`sin_len`/`sin_family`/`sin_port`/`sin_addr`/`sin_zero` |
| 地址对象 | `in_ifaddr` 以 `ia_ifa`（`ifaddr`）开头，可强转 |
| 两条链表 | `if_addrlist`（每接口混合族）+ 全局 `in_ifaddr` 链表 |
| 配置入口 | `in_control`，由 `ifioctl` 转调 |
| 四个 ioctl | `SIOCSIFADDR`/`SIOCSIFNETMASK`/`SIOCAIFADDR`/`SIOCDIFADDR` |
| 落盘函数 | `in_ifinit`：写地址 + 算网络掩码 + `rtrequest` 加路由 |

### 易混淆陷阱

1. **`in_ifaddr` 的第一字段**：必须是 `ia_ifa`（`ifaddr`），否则强转失败。这是 C 实现"继承"的约定。
2. **`SIOCSIFADDR` vs `SIOCAIFADDR`**：前者设主地址（覆盖），后者加别名（追加）。
3. **`ia_netmask` vs `ia_sockmask`**：前者是便于计算的 `u_long` 掩码，后者是 `sockaddr_in` 形式的掩码，用于向外提供。
4. **地址配置会改路由**：`in_ifinit` 用 `rtrequest` 加直连路由，不是只改地址字段。

---

## 延伸阅读

- 节级：[6.2 sockaddr_in 与 in_ifaddr](6.1~6.3-引言-sockaddr_in-地址指派.md#62-sockaddr_in-与-in_ifaddr-结构) · [6.4 in_control 与地址 ioctl](6.4~6.7-in_control函数-接口ioctl处理-Internet与ifnet工具函数-小结.md#64-in_control-函数与地址-ioctl)
- 上一章：[ch05 SLIP 与环回](../chapter05-slip-loopback/study.md)
- 前置：[ch03 ifaddr / sockaddr](../chapter03-interface-layer/3.1~3.3-引言-ifnetifaddrsockadd-sockaddr结构.md#32-ifnet--ifaddr--sockaddr-结构) —— 通用地址抽象
- 下一章：[ch07 域和协议](../chapter07-domains-protocols/study.md) —— `in_control` 如何被 `protosw` 找到
- 后续：[ch18 Radix 路由](../chapter18-radix-tree-routing/study.md) —— `rtrequest` 改动的树
- Linux 对照：[12-kernel-networking](../../12-kernel-networking/) —— `in_device` / `inet_rtm_newaddr`
- 一页速览：[QUICKREF 第 6 章](../QUICKREF.md)
