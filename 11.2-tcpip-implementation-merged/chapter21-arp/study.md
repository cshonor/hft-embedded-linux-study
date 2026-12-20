# 第 21 章：ARP（地址解析协议）

> 按书节速记：[21.1 引言](21.1~21.3-引言-arpinput缓存超时与代理ARP-arpresolve.md#211-引言) · [21.2 arpinput/超时](21.1~21.3-引言-arpinput缓存超时与代理ARP-arpresolve.md#212-arpinput缓存超时与代理-arp) · [21.3 arpresolve/arprequest](21.1~21.3-引言-arpinput缓存超时与代理ARP-arpresolve.md#213-arpresolve-与-arprequest首包延迟的来龙去脉) · [21.4 ARP与路由表](21.4~21.6-ARP与路由表-ARP结构-arpwhohas.md#214-arp-与路由表) · [21.5 ARP结构](21.4~21.6-ARP与路由表-ARP结构-arpwhohas.md#215-arp-结构) · [21.6 arpwhohas](21.4~21.6-ARP与路由表-ARP结构-arpwhohas.md#216-arpwhohas) · [21.7 arpintr](21.7~21.10-arpintr-arplookup-代理ARP.md#217-arpintr) · [21.9 arplookup](21.7~21.10-arpintr-arplookup-代理ARP.md#219-arplookup) · [21.10 代理ARP](21.7~21.10-arpintr-arplookup-代理ARP.md#2110-代理-arp) · [21.11 arp_rtrequest](21.11~21.13-arp_rtrequest-ARP与多播-小结.md#2111-arp_rtrequest) · [21.12 ARP与多播](21.11~21.13-arp_rtrequest-ARP与多播-小结.md#2112-arp-与多播) · [21.13 小结](21.11~21.13-arp_rtrequest-ARP与多播-小结.md#2113-小结) · [QUICKREF §21](../QUICKREF.md)
> 编号说明：本仓 21.2=原书21.8+21.9、21.3=原书21.6+21.10、21.4=原书21.2、21.5=原书21.3+21.4、21.6=原书21.5、21.7=原书21.7、21.9=原书21.11、21.10=原书21.12、21.11=原书21.13、21.12=原书21.14、21.13=原书21.15。

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/if_ether.c`、`net/if_ether.h`、`net/route.h`

## 本节核心目标

搞懂一件事：**IP 地址怎样变成以太网 MAC，以及这个"翻译"为什么要缓存、为什么首包会慢**。

ARP 看似简单，却是 HFT 最容易被忽视的延迟源之一：订单发往网关的第一包要等 ARP 广播—应答往返；缓存过期又要重来。本章把 `arpinput`、`arpresolve`、`llinfo_arp`、`arprequest`、超时与代理 ARP 串成一条完整路径。

---

<a id="ch21-where"></a>

## 1. ARP 在 Net/3 里的位置

| 方向 | 入口 | 动作 |
|------|------|------|
| 收 | `ether_input` 见 `ETHERTYPE_ARP`（0x0806） | 交给 `arpinput` |
| 发 | `ether_output` 要填目的 MAC | 调 `arpresolve` 查/解析 |
| 缓存 | 路由表项带 `RTF_LLINFO` 标志 | `rt_llinfo` 指向 `struct llinfo_arp` |

**核心洞察**：Net/3 把 ARP 缓存**挂在路由表上**，而不是单独一张哈希表。查 ARP 缓存 = 查路由表项 + 看它的 `rt_llinfo`。这意味着"路由"和"邻居"是一体维护的——理解这点，后面所有函数都顺了。

### 报文结构

`struct ether_arp`（`net/if_ether.h`）由 `struct arphdr ea_hdr` + 四组地址组成：

| 字段 | 内容 |
|------|------|
| `ar_hrd` | 硬件类型（以太网 = 1） |
| `ar_pro` | 协议类型（IPv4 = 0x0800） |
| `ar_hln` / `ar_pln` | 硬件/协议地址长度（6 / 4） |
| `ar_op` | 操作码：`ARPOP_REQUEST`（1）/ `ARPOP_REPLY`（2） |
| `arp_sha` / `arp_spa` | 发送方 MAC / IP |
| `arp_tha` / `arp_tpa` | 目标 MAC / IP |

---

<a id="ch21-llinfo"></a>

## 2. llinfo_arp：挂在路由项上的邻居缓存

`struct llinfo_arp`（`netinet/if_ether.h`）字段：

| 字段 | 作用 |
|------|------|
| `la_next` / `la_prev` | 全局 `llinfo_arp` 链表指针（供定时器扫描） |
| `la_rt` | 指回所属 `rtentry` |
| `la_hold` | **待解析期间暂存的数据包**（关键！） |
| `la_asked` | 已发送 ARP 请求的次数 |

| 路由表字段 | 含义 |
|-----------|------|
| `RTF_LLINFO` | 该项"含链路层信息"，即已解析或正在解析 |
| `rt_llinfo` | 指向 `llinfo_arp` 的指针 |

**生命周期**：`rtalloc` 建路由 → 置 `RTF_LLINFO` + 挂 `llinfo_arp` → 发 ARP 请求 → 收到应答填 `rt_gateway` 的 MAC → 后续包直接用。

---

<a id="ch21-arpinput"></a>

## 3. arpinput：接收与缓存更新

`arpinput` 是 ARP 输入总入口（`ether_input` 分用过来）：

| 步骤 | 动作 |
|------|------|
| ① | 校验报文长度、硬件类型、协议类型、操作码 |
| ② | 在路由表中找 `arp_spa`（发送方 IP）对应的 `rtentry` |
| ③ | **用 `arp_sha` 更新缓存**（无论请求还是应答）——"搭便车"学习 |
| ④ | 若是 `ARPOP_REQUEST` 且 `arp_tpa` 是本机地址 → 构造 `ARPOP_REPLY` 单播回送 |
| ⑤ | 若本机有待发包挂在 `la_hold` 且地址已解析 → 取出发送 |

**关键细节**：收到**任何** ARP 报文都会用"发送方 IP → MAC"更新本机缓存。这是"搭便车学习"（gratuitous ARP 的基础），也是 ARP 缓存投毒的风险来源。

### 新手易懂版

门卫（内核）看到任何人喊"我是 10.0.0.5，我的 MAC 是 AA:BB…"，就顺手记进小本本——**不管他是不是在问我**。这样以后我要找 10.0.0.5 就不用再喊一遍了。

---

<a id="ch21-arpresolve"></a>

## 4. arpresolve：首包延迟的根源

`arpresolve(rt, m, dst, desten)` 被 `ether_output` 调用：

| 返回值 | 含义 |
|--------|------|
| 1 | **已解析**：`desten` 填入目的 MAC，包可立即发出 |
| 0 | **未解析**：已发 ARP 请求，包暂存 `la_hold`，调用方**暂停发送** |
| -1 | 出错 |

### 首包路径（HFT 重点）

```text
应用 send() → ip_output → ether_output
  → arpresolve(rt, m, dst, desten)
      → 查 rt_llinfo：无 MAC
      → 调 arprequest 广播 "谁是 网关IP？"
      → m 挂入 la_hold，返回 0
  → 包在此停住（微秒~毫秒级）
  ↓ 网络往返
arpinput 收到 ARP REPLY
  → 填 rt_gateway MAC，la_asked 清零
  → 取 la_hold 中的包发出
```

**这就是"首包 ARP 延迟"**：一次广播 + 一次应答的往返时间。对 HFT 订单路径，网关 MAC 必须在开盘前就解析好；否则第一笔订单比后续订单慢一个 RTT。

### HFT 对策：邻居缓存预热

| 措施 | 做法 |
|------|------|
| 开盘前预热 | 启动后主动向网关/行情源发探测包，触发 `arpresolve` 完成解析 |
| 静态表项 | 关键网关配置静态 ARP（`arp -s`），绕过解析 |
| 长连接保持 | 包在缓存老化前持续有流量，避免重新解析 |
| 监控 `la_hold` | 有包长期挂起说明解析失败，应立即告警 |

---

<a id="ch21-arprequest"></a>

## 5. arprequest：发广播请求

`arprequest` 构造 `ARPOP_REQUEST` 报文：

| 字段 | 值 |
|------|----|
| `arp_sha` | 外出接口 MAC |
| `arp_spa` | 外出接口 IP |
| `arp_tha` | 全 0（未知） |
| `arp_tpa` | 要解析的目的 IP |

以太网目的 MAC 为**广播**（`ff:ff:ff:ff:ff:ff`），所以网段内所有网卡都会中断 CPU 处理这个帧——这就是 ARP 广播的"全员打断"成本。HFT 网段要控制广播量，避免与行情流量争抢中断预算。

---

<a id="ch21-timeout"></a>

## 6. ARP 缓存超时

Net/3 用周期定时器（常见实现为 `arptimer`）扫描 `llinfo_arp` 全局链表：

| 事件 | 处理 |
|------|------|
| 表项过期 | 从路由表/链表中删除，清 `RTF_LLINFO` |
| `la_hold` 中仍有包 | 超时后**丢弃**这些包（不会无限等待） |
| `la_asked` 达上限 | 判定目的不可达，删除表项并通知等待者 |

**陷阱**：缓存过期后**下一包又要重新 ARP**。HFT 场景下若行情源或网关 IP 长期不被访问，恰好在开盘时过期 → 首包延迟重现。预热要覆盖"临近开盘"的时点，而不是启动时做一次就完事。

---

<a id="ch21-proxy"></a>

## 7. 代理 ARP（Proxy ARP）

**场景**：主机 A 以为 10.0.0.99 和自己在同一网段，直接发 ARP 请求；实际 10.0.0.99 在路由器另一侧。

**行为**：路由器（若配置了代理 ARP）发现：
- 请求的 `arp_tpa` 不是本机地址；
- 但自己**有到该地址的路由**。

于是用自己的 MAC 回答 ARP REPLY。A 把包发给路由器，路由器再转发到真实目的地。

| 取舍 | 说明 |
|------|------|
| 优点 | 主机不用配网关、不用改子网掩码 |
| 缺点 | 掩盖拓扑错误、扩大 ARP 广播域、可能被滥用于欺骗 |
| HFT 态度 | 生产环境**避免**依赖代理 ARP；显式配置网关 + 静态邻居更可控 |

---

<a id="ch21-hft"></a>

## 8. HFT 关联汇总

| 机制 | 延迟/风险 | 对策 |
|------|-----------|------|
| 首包 `arpresolve` | 广播 + 应答往返，包停 `la_hold` | 开盘前预热网关/行情源 |
| ARP 广播 | 全段网卡中断，与行情争 CPU | 控制广播域、静态表项 |
| 缓存超时 | 过期后首包延迟重现 | 临近开盘再预热一次 |
| `la_hold` 丢包 | 解析失败时包被丢弃 | 监控挂起包数量 |
| 代理 ARP | 拓扑不透明、额外跳 | 显式网关 + 静态邻居 |

---

<a id="ch21-exam"></a>

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| 位置 | `ether_input` → `arpinput`；`ether_output` → `arpresolve` |
| 报文 | `struct ether_arp` / `struct arphdr`，`ARPOP_REQUEST`=1 / `REPLY`=2 |
| 缓存 | ARP 表**挂在路由表**上：`RTF_LLINFO` + `rt_llinfo` → `llinfo_arp` |
| `llinfo_arp` | `la_rt` / `la_hold`（暂存包）/ `la_asked` / 链表指针 |
| `arpresolve` | 1=已解析，0=未解析（包入 `la_hold`），-1=错 |
| `arpinput` | 用 `arp_spa`/`arp_sha` **搭便车更新缓存**；请求则回 REPLY |
| `arprequest` | 广播请求，`arp_tha` 全 0 |
| 超时 | 周期扫描 `llinfo_arp`，过期删项并丢 `la_hold` 的包 |
| 代理 ARP | 有路由就代答，用自己的 MAC；生产慎用 |
| HFT | 首包延迟、缓存预热、`la_hold` 监控 |

### 易混淆陷阱

1. **ARP 缓存不是独立哈希表**：它挂在路由项上（`rt_llinfo`），查缓存先查路由。
2. **`arpresolve` 返回 0 不是失败**：是"正在解析"，包已被暂存，调用方应等应答。
3. **`la_hold` 只存一个包**：后续包可能覆盖/丢弃，别以为所有包都会排队等解析。
4. **`arpinput` 对请求也更新缓存**：用发送方信息学习，不只是在收到 REPLY 时更新。
5. **代理 ARP 的 REPLY 里 MAC 是路由器的**：不是目的主机的，主机把流量交给路由器代转。
6. **TTL ≠ ARP 超时**：IP TTL 是跳数，ARP 缓存超时是时间，两者无关。

---

## 延伸阅读

- 节级：[21.3 arpresolve / arprequest](21.1~21.3-引言-arpinput缓存超时与代理ARP-arpresolve.md#213-arpresolve-与-arprequest首包延迟的来龙去脉) · [21.2 arpinput / 超时](21.1~21.3-引言-arpinput缓存超时与代理ARP-arpresolve.md#212-arpinput缓存超时与代理-arp)
- 上一章：[ch20 选路插口](../chapter20-routing-socket/study.md) · 后续：[ch22 协议控制块](../chapter22-protocol-control-block/study.md)
- 二层背景：[ch04 以太网接口](../chapter04-ethernet-interface/study.md)
- 发包路径：[ch08 ip_output](../chapter08-ip-protocol/study.md)
- Linux 对照：`neigh_table` / `neigh_resolve_output` / `arp_process`
- 一页速览：[QUICKREF §21](../QUICKREF.md)
