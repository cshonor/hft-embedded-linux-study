# 第 5 章：接口 —— SLIP 与环回

> 按书节速记：[5.1 引言](5.1~5.3-引言-代码介绍-SLIP帧化.md#51-引言) · [5.2 代码介绍](5.1~5.3-引言-代码介绍-SLIP帧化.md#52-代码介绍) · [5.3 帧化](5.1~5.3-引言-代码介绍-SLIP帧化.md#53-slip-帧化) · [5.4 slinput/sloutput](5.4~5.8-SLIP收发路径-SLIP丢包与fastq-slclose与sltioctl-环回接口loif-小结.md#54-slip-收发路径slinput--sloutput--slstart) · [5.5 丢包与 fastq](5.4~5.8-SLIP收发路径-SLIP丢包与fastq-slclose与sltioctl-环回接口loif-小结.md#55-slip-丢包与-fastq) · [5.6 slclose/sltioctl](5.4~5.8-SLIP收发路径-SLIP丢包与fastq-slclose与sltioctl-环回接口loif-小结.md#56-slclose-与-sltioctl) · [5.7 环回 loif](5.4~5.8-SLIP收发路径-SLIP丢包与fastq-slclose与sltioctl-环回接口loif-小结.md#57-环回接口-loif) · [5.8 小结](5.4~5.8-SLIP收发路径-SLIP丢包与fastq-slclose与sltioctl-环回接口loif-小结.md#58-小结) · [QUICKREF §5](../QUICKREF.md)
> 编号说明：本仓 5.3=原书 5.3 帧化部分、5.4=原书 5.3 收发函数、5.5=原书 5.3.6/5.3.7、5.6=原书 5.3.8/5.3.9、5.7=原书 5.4、5.8=原书 5.5。

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`net/if_sl.c`、`net/if_loop.c`

## 本节核心目标

看两种"非以太网"接口：**SLIP**（串行线上的极简 IP 封装，线路规程）和**环回**（纯软件最短路径）。它们不是 HFT 的生产路径，但一个是理解"最小协议栈"的标本，一个是测量"纯软件开销"的基线——两者都是理解以太网路径的绝佳对照物。

---

<a id="ch05-why"></a>

## 1. 为什么看这两种接口

### 战略意义

以太网有 MAC、ARP、广播、多播；SLIP 和环回把这些**全部拿掉**，暴露出"最裸的 IP 收发"长什么样：

| 对比维度 | 以太网 | SLIP | 环回 |
|----------|--------|------|------|
| 链路层首部 | 14 字节以太网头 | 无（仅转义字节） | 无 |
| 地址解析 | ARP | 无（点对点固定） | 无 |
| 广播/多播 | 支持 | 无 | 无 |
| 硬件中断 | 有 | 经 tty | 无 |
| 路径长度 | 长 | 中 | **最短** |

### 新手易懂版

以太网是"正规快递公司"（有面单、分拣、门牌查询）；SLIP 是"两个人用对讲机念数字"（没有面单，念完 END 就算一句完整的话）；环回是"自己给自己写信"（不出门、不贴邮票、不查地址）。看后两者，能看清"去掉快递公司的花哨流程后，送信本身有多简单/多快"。

---

<a id="ch05-slip"></a>

## 2. SLIP 接口：线路规程

### 什么是 SLIP

SLIP（Serial Line IP，RFC 1055）把 IP 包封装在串行线上：用特殊字节做帧边界，对特殊字节做转义。它**没有**地址字段、类型字段、校验和——因为点对点链路两端唯一，不需要这些。

### 帧格式（转义规则）

| 字节 | 含义 | 转义后的字节序列 |
|------|------|------------------|
| `0xc0` | END（帧边界） | `0xdb 0xdc`（ESC_END） |
| `0xdb` | ESC（转义符） | `0xdb 0xdd`（ESC_ESC） |
| 其他 | 数据原样 | 不变 |

发送端逐字节扫描，遇到 END/ESC 就替换成两字节；接收端反向还原。

### 初始化：slinit 与 slopen

| 函数 | 时机 | 作用 |
|------|------|------|
| `slinit` | 系统引导 | 把 SLIP 注册为一种 **tty 线路规程**（line discipline） |
| `slopen` | 用户打开 tty 并切到 SLIP 规程 | 建立 `sl_softc`，调用 `if_attach` 登记接口 |

**关键**：SLIP 不是独立硬件驱动，而是挂在 tty（串口）上的线路规程——数据经过 tty 子系统进出。

### 软件结构

| 结构 | 作用 |
|------|------|
| `sl_softc` | SLIP 的软状态：内含 `ifnet`、tty 指针、输出缓冲 `sc_buf`、转义状态 |
| `sc_if` | 内嵌的 `ifnet`，`if_output = sloutput` |

### HFT 关联

- **逐字节软件转义**：`sloutput`/`slinput` 要扫描每个字节做转义，CPU 开销大、吞吐低——现代 HFT 绝不会用 SLIP 跑行情/订单。
- **无硬件校验**：SLIP 没有链路层 CRC，错误检测依赖上层（TCP/UDP 校验和）。
- **教学价值**：它演示了"接口层最小实现"——理解它，就能看清以太网层哪些是"协议必然"、哪些是"以太网特有"。

---

<a id="ch05-slip-path"></a>

## 3. SLIP 收发路径（slinput / sloutput / slstart）

| 函数 | 方向 | 职责 |
|------|------|------|
| `slinput` | 收 | tty 每收到一个字符调用它；处理转义，组装 mbuf；遇 END 交付 IP 输入 |
| `sloutput` | 发 | `if_output` 函数；把 mbuf 逐字节转义写入 `sc_buf`，排队 |
| `slstart` | 发 | 把 `sc_buf` 里转义好的字节串推给 tty 输出 |

### 收发流程

```text
收：串口字符 ──tty──► slinput（去转义、组装 mbuf）──► IP 输入
发：ip_output ──► sloutput（转义到 sc_buf）──► slstart ──tty──► 串口
```

**与以太网的关键差异**：SLIP 收包**没有** `ether_input` 的 L2 分用（无需按类型分 IP/ARP）；组好 mbuf 后直接进 IP 输入路径。

### 新手易懂版

对讲机通信：说话人（发送）把特殊字（"结束""转义"）念成两字暗号以免混淆（`sloutput` 转义），写完一句喊"完毕"（END）；听话人（`slinput`）听到暗号就还原成原字，听到"完毕"就把这一整句交给记账员（IP 输入）。`slstart` 是负责把写好的句子真正念出去的人。

---

<a id="ch05-loopback"></a>

## 4. 环回接口：loif

### 定位

| 项 | 值 |
|----|----|
| 全局对象 | `loif`（`struct ifnet`） |
| 登记函数 | `loopattach` |
| 输出函数 | `looutput`（`if_output`） |
| 标志 | `IFF_LOOPBACK`、`IFF_UP`、`IFF_NOARP` |

### 工作方式

发往本机地址的包，经 `ip_output` → `looutput` 后，**直接回到 IP 输入路径**——不出网卡、无 DMA、无中断、无 ARP、无以太网首部。

```text
应用 send ──► ip_output ──► looutput ──►（直接回到）ipintr ──► 应用 recv
```

### HFT 关联（重要）

| 用途 | 说明 |
|------|------|
| **测纯协议栈基线** | 环回无硬件开销，量到的就是协议栈 + 插口层的纯软件成本 |
| 对比定位瓶颈 | 物理网卡延迟 − 环回延迟 ≈ 驱动 + 硬件 + 中断成本 |
| 无 ARP/无 L2 | 排除了首包解析延迟，便于观察 TCP/UDP 本身行为 |
| 注意误区 | 环回不经过真实网卡，测不出抓包/时间戳在物理链路上的表现 |

---

<a id="ch05-exam"></a>

## 5. 本章考点汇总

| 考点 | 内容 |
|------|------|
| SLIP 定位 | tty 线路规程，非独立硬件驱动 |
| SLIP 特点 | 无地址、无类型、无 CRC；靠 END(0xc0)/ESC(0xdb) 分帧转义 |
| 初始化 | `slinit`（注册规程）→ `slopen`（建 `sl_softc`、`if_attach`） |
| 收发 | `slinput`（去转义组装）/`sloutput`（转义）/`slstart`（推给 tty） |
| 环回 | `loif`、`loopattach`、`looutput`；标志含 `IFF_LOOPBACK|IFF_NOARP` |
| 基线价值 | 环回 = 最短路径，测纯软件开销的基准 |

### 易混淆陷阱

1. **SLIP 有 L2 分用吗**：没有。它不需要按 `ether_type` 分 IP/ARP，组好 mbuf 直接进 IP 输入。
2. **`slopen` vs `slinit`**：`slinit` 引导时注册线路规程；`slopen` 在 tty 被打开时建接口实例。
3. **环回走 ARP 吗**：不走。`loif` 带 `IFF_NOARP`，目的地址就是本机。
4. **环回能代表生产延迟吗**：不能。它无硬件/中断/抓包，只能测纯软件基线。

---

## 延伸阅读

- 节级：[5.4 SLIP 收发路径](5.4~5.8-SLIP收发路径-SLIP丢包与fastq-slclose与sltioctl-环回接口loif-小结.md#54-slip-收发路径slinput--sloutput--slstart) · [5.7 环回接口 loif](5.4~5.8-SLIP收发路径-SLIP丢包与fastq-slclose与sltioctl-环回接口loif-小结.md#57-环回接口-loif)
- 上一章：[ch04 以太网接口](../chapter04-ethernet-interface/study.md) —— 对比有 MAC/ARP 的完整路径
- 前置：[ch03 接口层](../chapter03-interface-layer/study.md) —— `if_attach`/`ifnet`
- 下一章：[ch06 IP 编址](../chapter06-ip-addressing/study.md) —— 地址怎么配到接口上
- Linux 对照：[12-kernel-networking](../../12-kernel-networking/) —— `lo` 设备 / ppp
- 一页速览：[QUICKREF 第 5 章](../QUICKREF.md)
