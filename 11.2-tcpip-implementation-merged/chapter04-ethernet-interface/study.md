# 第 4 章：接口 —— 以太网

> 逐节笔记（已补全）：[4.1 引言](4.1~4.3-引言-代码介绍-ether_input函数.md#41-引言) · [4.2 代码介绍](4.1~4.3-引言-代码介绍-ether_input函数.md#42-代码介绍) · [4.3 ether_input](4.1~4.3-引言-代码介绍-ether_input函数.md#43-ether_input-函数) · [4.4 ether_output](4.4~4.6-ether_output函数-leintr函数-leread函数.md#44-ether_output-函数) · [4.5 leintr](4.4~4.6-ether_output函数-leintr函数-leread函数.md#45-leintr-函数) · [4.6 leread](4.4~4.6-ether_output函数-leintr函数-leread函数.md#46-leread-函数) · [4.7 lestart](4.7~4.11-lestart函数-ifioctl函数-ifconf函数-if_upif_down函数-小结.md#47-lestart-函数) · [4.8 ifioctl](4.7~4.11-lestart函数-ifioctl函数-ifconf函数-if_upif_down函数-小结.md#48-ifioctl-函数) · [4.9 ifconf](4.7~4.11-lestart函数-ifioctl函数-ifconf函数-if_upif_down函数-小结.md#49-ifconf-函数) · [4.10 if_up/if_down](4.7~4.11-lestart函数-ifioctl函数-ifconf函数-if_upif_down函数-小结.md#410-if_up--if_down-函数) · [4.11 小结](4.7~4.11-lestart函数-ifioctl函数-ifconf函数-if_upif_down函数-小结.md#411-小结) · [QUICKREF §4](../QUICKREF.md)
>
> 编号说明：原书本章官方只有 4.1~4.5 五节（4.1 引言 / 4.2 代码介绍 / 4.3 以太网接口 / 4.4 ioctl / 4.5 小结）；本仓把 4.3 内的函数拆为 4.3~4.7、4.4 拆为 4.8~4.10、小结为 4.11，是本仓的细化约定。

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`net/if_ethersubr.c`、`net/if.c`、Lance 驱动（`le`）

## 本节核心目标

看透以太网这一层：**接收侧的 `ether_input` 是 L2 分用总闸**，**发送侧的 `ether_output` 是进入网卡前的最后一道软件工序**，中间夹着驱动三件套 `leintr`/`leread`/`lestart`。HFT 最关心两个点——最早的抓包时间戳位置、最后的发包排队位置——都在这一章。

---

<a id="ch04-why"></a>

## 1. 以太网接口在栈里的位置

### 战略意义

第 3 章抽象出 `ifnet`，本章填充以太网的具体实现：

| 方向 | 入口函数 | 角色 |
|------|----------|------|
| 收 | `ether_input` | 按 `ether_type` 把帧分给 IP / ARP / 其他 |
| 发 | `ether_output` | 解析目的 MAC、加以太网首部、送 `if_snd` 队列 |
| 驱动收 | `leintr` → `leread` | 硬中断读 Lance 环，搬数据进 mbuf |
| 驱动发 | `lestart` | 从 `if_snd` 取 mbuf，填发送描述符 |

### 核心心智图

```text
发送：ip_output ──► ether_output ──► IF_ENQUEUE(if_snd) ──► lestart ──► DMA
接收：DMA ──► leintr/leread ──► ether_input ──► ipintrq / arpintrq ──► ipintr
                                    ▲                    ▲
                               L2 分用点            软中断分用
```

### 新手易懂版

以太网层像**分拣中心**：发货时贴上"收件 MAC 地址"标签（`ether_output`），收货时先看标签是"普通包裹（IP）"还是"问路条（ARP）"，再丢进对应传送带（`ether_input`）。真正搬货的是码头工人（驱动 `leread`/`lestart`）。

---

<a id="ch04-input"></a>

## 2. ether_input：L2 分用点

`ether_input(ifp, m)` 在网卡硬中断上下文（`splimp`）被调用，做四件事：

| 步 | 动作 | 细节 |
|----|------|------|
| ① | 首部检查 | 帧太短或首部跨 mbuf 时，用 `m_pullup` 拉连续 |
| ② | 抓包点 | tap 实际在更早的 `leread`（4.6）里——帧到 `ether_input` 时已被 BPF 看过 |
| ③ | 读类型 | 取 `ether_type`（如 `ETHERTYPE_IP`、`ETHERTYPE_ARP`） |
| ④ | 分用入队 | IP → `ipintrq` + `schednetisr(NETISR_IP)`；ARP → `arpintrq` |

### 分用表（速记）

| ether_type | 去向 | 后续处理 |
|-----------|------|----------|
| `ETHERTYPE_IP` | `ipintrq` | 软中断里 `ipintr` |
| `ETHERTYPE_ARP` | `arpintrq` | 软中断里 `arpinput` |
| 其他/未知 | 丢弃或交给其他协议 | 统计 `if_noproto` |

### HFT 关联

- **时间戳精度**：`bpf_tap` 在这里看到帧，尚未经过协议栈排队，时间戳最接近线上真实到达时刻。将时间戳打在更靠前的驱动/硬件（PTP、网卡硬件时间戳）精度更高。
- **首跳延迟**：`ether_input` 只入队不解析，真处理要等软中断 `ipintr`——这段排队时间是输入延迟的一部分。
- **中断上下文纪律**：此处不能睡眠，分配 mbuf 用 `M_DONTWAIT`。

---

<a id="ch04-output"></a>

## 3. ether_output：发包前最后一站

`ether_output(ifp, m, dst, rt)` 做四件事：

| 步 | 动作 | 细节 |
|----|------|------|
| ① | 定目的 MAC | 单播查 ARP（`arpresolve`）；广播用 `etherbroadcastaddr`；多播做 MAC 映射 |
| ② | 加以太网首部 | `M_PREPEND` 14 字节，填源/目的 MAC + 类型 |
| ③ | 处理特殊标志 | 混杂/环回等按接口标志处理 |
| ④ | 入队并启动 | `IF_ENQUEUE(&ifp->if_snd, m)`，然后调用 `if_start`（`lestart`） |

### 目的 MAC 的三种来源

| 目的类型 | 解析方式 | HFT 影响 |
|----------|----------|----------|
| 单播 | `arpresolve`（查 ARP 缓存） | **缓存未命中 → 首包延迟** |
| 广播 | 固定 `ff:ff:ff:ff:ff:ff` | 无解析开销 |
| 多播 | IP 多播地址映射成以太网多播 MAC | 组播行情常用，加入组时更新过滤表 |

### HFT 关联

- **首包延迟**：目的 IP 的 ARP 未缓存时，`ether_output` 要等解析完成，队列里的包可能堆积。交易所行情源 IP 长期固定，预热 ARP 缓存可消除首包抖动。
- **输出排队**：`if_snd` 是单队列，突发下单队列锁/排队会成为瓶颈；现代用多队列 + RSS 分散。
- **首部空间**：`M_PREPEND` 若 mbuf 头部无空间会新分配 mbuf → 抖动。预留 headroom 可避免。

---

<a id="ch04-driver"></a>

## 4. 驱动三件套：leintr / leread / lestart

以书中的 Lance（`le`）驱动为例：

| 函数 | 上下文 | 职责 |
|------|--------|------|
| `leintr` | `splimp` 硬中断 | 读 Lance 的环形描述符，判断收/发完成 |
| `leread` | `splimp` 硬中断 | 从接收环取一帧，`m_devget` 装进 mbuf，调用 `ether_input` |
| `lestart` | `splimp`（由 `ether_output`/中断返回触发） | 从 `if_snd` 取 mbuf，填发送环描述符，启动 DMA |

### 收包路径的拷贝点

```text
网卡 DMA 到设备内存 ──m_devget 拷贝①──► mbuf ──► ether_input ──► 协议栈
```

**`m_devget` 是数据第一次进内核 mbuf 的拷贝点**（第 2 章）。现代网卡用 DMA 直接写 mbuf 簇可省掉这次拷贝；零拷贝进一步优化到用户态。

### 中断与轮询

| 模式 | 行为 | HFT 含义 |
|------|------|----------|
| 中断（本书） | 每帧一次 `leintr` | 高 pps 下中断风暴、抖动 |
| NAPI（Linux） | 关中断 + 批量轮询 | 高负载更稳 |
| DPDK/AF_XDP | 纯用户态轮询 | 延迟最低，CPU 独占 |

---

<a id="ch04-ioctl"></a>

## 5. 接口控制：ifioctl / ifconf / if_up / if_down

| 函数/命令 | 作用 |
|-----------|------|
| `ifioctl` | 通用接口 ioctl 分派：`SIOCGIFFLAGS`、`SIOCSIFFLAGS`、`SIOCGIFCONF` 等；协议专用命令转给 `pr_ioctl` |
| `ifconf` | 处理 `SIOCGIFCONF`：遍历 `ifnet`/`ifaddr`，填充接口配置缓冲区（`ifconfig -a` 的后端） |
| `if_up` | 置 `IFF_UP`，调用 `if_init` 让接口进入运行态 |
| `if_down` | 清 `IFF_UP`，停止接口 |

**分层**：`ifioctl` 管通用接口属性；地址类命令（如 `SIOCSIFADDR`）转给协议的 `in_control`（第 6 章）。

---

<a id="ch04-exam"></a>

## 6. 本章考点汇总

| 考点 | 内容 |
|------|------|
| L2 分用点 | `ether_input` 按 `ether_type` 分给 `ipintrq`/`arpintrq` |
| 发送路径 | `ether_output` → `if_snd` 队列 → `lestart` → DMA |
| 驱动三件套 | `leintr`（中断）→ `leread`（收帧/m_devget）→ `lestart`（发帧） |
| 目的 MAC | ARP 解析单播、固定广播、映射多播 |
| 抓包点 | `bpf_tap` 在 `leread`（收）/ `lestart`（发）里——比 `ether_input`/`ether_output` 更早 |
| 控制面 | `ifioctl`/`ifconf`/`if_up`/`if_down`；地址配置转 `in_control` |

### 易混淆陷阱

1. **`ether_input` 在硬中断还是软中断**：`ether_input` 在 `splimp` 硬中断上下文，只入队；`ipintr` 才在 `splnet` 软中断里解析。
2. **`ether_output` vs `lestart`**：前者是协议下发的入口（加首部、排队），后者是驱动取队列发硬件。
3. **`if_snd` 队列的空与满**：队列满时 `IF_ENQUEUE` 失败会丢包，这是突发流量的第一个丢弃点。
4. **ARP 属于哪层**：ARP 解析在 `ether_output`（接口层）触发，但 ARP 协议本身是第 21 章的内容。

---

## 延伸阅读

- 逐节（已补全）：[4.1](4.1~4.3-引言-代码介绍-ether_input函数.md#41-引言) [4.2](4.1~4.3-引言-代码介绍-ether_input函数.md#42-代码介绍) [4.3 ether_input](4.1~4.3-引言-代码介绍-ether_input函数.md#43-ether_input-函数) [4.4 ether_output](4.4~4.6-ether_output函数-leintr函数-leread函数.md#44-ether_output-函数) [4.5 leintr](4.4~4.6-ether_output函数-leintr函数-leread函数.md#45-leintr-函数) [4.6 leread](4.4~4.6-ether_output函数-leintr函数-leread函数.md#46-leread-函数) [4.7 lestart](4.7~4.11-lestart函数-ifioctl函数-ifconf函数-if_upif_down函数-小结.md#47-lestart-函数) [4.8 ifioctl](4.7~4.11-lestart函数-ifioctl函数-ifconf函数-if_upif_down函数-小结.md#48-ifioctl-函数) [4.9 ifconf](4.7~4.11-lestart函数-ifioctl函数-ifconf函数-if_upif_down函数-小结.md#49-ifconf-函数) [4.10 if_up/if_down](4.7~4.11-lestart函数-ifioctl函数-ifconf函数-if_upif_down函数-小结.md#410-if_up--if_down-函数) [4.11 小结](4.7~4.11-lestart函数-ifioctl函数-ifconf函数-if_upif_down函数-小结.md#411-小结)
- 上一章：[ch03 接口层](../chapter03-interface-layer/study.md)
- 下一章：[ch05 SLIP 与环回](../chapter05-slip-loopback/study.md) —— 对比另一种 L2
- 关键前置：[ch02 mbuf](../chapter02-mbuf/study.md) —— `m_devget`/`m_pullup`
- 后续：[ch21 ARP](../chapter21-arp/study.md) · [ch31 BPF](../chapter31-bpf/study.md)
- Linux 对照：[12-kernel-networking](../../12-kernel-networking/) —— `dev_queue_xmit` / `napi_poll`
- 一页速览：[QUICKREF 第 4 章](../QUICKREF.md)
