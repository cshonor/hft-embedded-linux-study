# 第 9 章：IP 选项处理（IP Options）

> 按书节速记：[9.1 引言](9.1~9.3-引言-代码介绍-选项格式.md#91-引言) · [9.2 代码介绍](9.1~9.3-引言-代码介绍-选项格式.md#92-代码介绍) · [9.3 选项格式](9.1~9.3-引言-代码介绍-选项格式.md#93-选项格式) · [9.4 ip_dooptions](9.4~9.6-ip_dooptions函数-记录路由选项-源站和记录路由选项.md#94-ip_dooptions-函数) · [9.5 记录路由](9.4~9.6-ip_dooptions函数-记录路由选项-源站和记录路由选项.md#95-记录路由选项) · [9.6 源站和记录路由](9.4~9.6-ip_dooptions函数-记录路由选项-源站和记录路由选项.md#96-源站和记录路由选项) · [9.7 时间戳](9.7~9.11-时间戳选项-ip_insertoptions函数-ip_pcbopts-限制-小结.md#97-时间戳选项) · [9.8 ip_insertoptions](9.7~9.11-时间戳选项-ip_insertoptions函数-ip_pcbopts-限制-小结.md#98-ip_insertoptions-函数) · [9.9 ip_pcbopts](9.7~9.11-时间戳选项-ip_insertoptions函数-ip_pcbopts-限制-小结.md#99-ip_pcbopts) · [9.10 限制](9.7~9.11-时间戳选项-ip_insertoptions函数-ip_pcbopts-限制-小结.md#910-限制) · [9.11 小结](9.7~9.11-时间戳选项-ip_insertoptions函数-ip_pcbopts-限制-小结.md#911-小结) · [QUICKREF §9](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/ip_var.h`、`netinet/ip_input.c`、`netinet/ip_output.c`

## 本节核心目标

搞懂 IP 选项**为什么是慢路径**：选项最多 40 字节，却要为它增加解析分支、路由查找、ICMP 差错、分片复制和更长的校验和输入。HFT 场景应当**默认不带选项**；本章的价值在于让你看清"一旦带选项，包会在哪些地方被多摸几遍"。

---

<a id="ch09-format"></a>

## 1. 选项格式：40 字节里的微型协议

标准 20 字节首部后最多跟 **40 字节选项**（`ip_hl` 最大 15，即 60 字节首部）。

| 项 | 结构 | 说明 |
|----|------|------|
| 单字节选项 | `type` | 只有类型字节，如 `IPOPT_EOL`（结束）、`IPOPT_NOP`（填充） |
| 多字节选项 | `type` + `len` + `data` | `len` 覆盖**类型、长度、数据**三部分 |
| 类型子字段 | copied(1bit) + class(2bit) + number(5bit) | 宏：`IPOPT_COPIED`、`IPOPT_CLASS`、`IPOPT_NUMBER` |
| 位移字段 | 数据区第 1 字节 | 选项内字节序号，从 type 开始计数，最小 `IPOPT_MINOFF = 4` |

| 常用常量 | 含义 | copied 位 |
|----------|------|-----------|
| `IPOPT_EOL` | 选项表结束 | 0 |
| `IPOPT_NOP` | 无操作，用于对齐 | 0 |
| `IPOPT_RR` | 记录路由 | 0 |
| `IPOPT_TS` | 时间戳 | 0 |
| `IPOPT_LSRR` / `IPOPT_SSRR` | 宽松 / 严格源路由 | 1 |

**copied 位的意义**：分片时，copied=1 的选项要复制到**每个分片**；copied=0 的只在第一个分片保留。这是选项与第 10 章的直接交叉点。

---

<a id="ch09-dooptions"></a>

## 2. 总调度：ip_dooptions

`ip_dooptions(m)` 由 `ipintr` 在**验证之后、判断目的地址之前**调用——路径上每个路由器和最终主机都会跑它。

| 返回值 | 含义 | `ipintr` 的动作 |
|--------|------|-----------------|
| 0 | 未转发也未丢弃 | 继续正常处理该数据报 |
| 1 | 已转发（源路由）或因差错已丢弃 | 不再处理，防止重复 |

| 分支 | 处理 |
|------|------|
| `IPOPT_EOL` / 非法长度 | 终止选项循环 |
| `IPOPT_NOP` | 忽略，继续下一个 |
| 未知选项 | **必须忽略**（协议要求向前兼容） |
| 出错 | 跳到 `bad` 标号，调 `icmp_error` 发参数问题差错 |
| 源路由需转发 | 调 `ip_forward(m, 1)`，第二参数表示按源路由转发 |

**关键点**：源路由转发只在 `ipforwarding != 0`（配置为路由器）时发生；主机即使收到源路由选项也不会替你转发。

---

<a id="ch09-rr"></a>

## 3. 记录路由选项（IPOPT_RR）

每经过一个系统，把自己的接口地址写进选项的地址表。

| 项 | 值 |
|----|----|
| 开销 | 3 字节（type + len + offset） |
| 每地址 | 4 字节 |
| 最大地址数 | `3 + 4×9 = 39 ≤ 40`，即 **9 个** |
| 写哪个地址 | 目的为本地 → 接收接口地址；否则 → `ip_rtaddr` 返回的外出接口地址 |
| 找不到路由 | 发 ICMP 主机不可达差错 |

`ip_rtaddr(dest)` 查路由缓存，未命中再用 `rtalloc` 查完整路由表，返回对应的 `in_ifaddr`。又是一次"缓存命中 vs 查表"的成本分叉。

---

<a id="ch09-srcrt"></a>

## 4. 源站和记录路由：save_rte 与 ip_srcroute

源路由允许**源站覆盖中间路由器的选路决定**，同时把实际路径记录下来。

| 类型 | 常量 | 约束 |
|------|------|------|
| 严格源路由 | `IPOPT_SSRR` | 列出的每个中间系统都必须在**直连网络**上，否则发 ICMP 源路由失败 |
| 宽松源路由 | `IPOPT_LSRR` | 只列部分中间系统，其余由路由器自由选路 |

| 场景 | `ipintr` 侧动作 |
|------|----------------|
| 目的 = 本地且 offset 走过末尾 | 到达终点，调 `save_rte` 保存路由 |
| 目的 = 本地且 offset 指向表内地址 | 本机是中间站，把 `ip_dst` 改为下一跳，并用外出接口地址替换表中地址，offset 前进 |
| 新目的不是多播 | 置 `forward`，交 `ip_forward` |

| 函数 | 作用 |
|------|------|
| `save_rte` | 把到达分组的源路由存入全局 `ip_srcrt`，记下跳数 `ip_nhops` 和返回目的地址 `dst` |
| `ip_srcroute` | 构造**逆转**后的路由 mbuf，供 ICMP 与运输协议把应答沿原路送回 |

**HFT 含义**：`ip_srcrt` 是**全局静态结构**——多个并发流同时带源路由会互相覆盖。这是时代局限，现代网络基本禁用源路由（安全风险 + 延迟不可控）。

---

<a id="ch09-ts"></a>

## 5. 时间戳选项（IPOPT_TS）

每个系统把当前 UTC 毫秒数写入 32 位字段。非标准时间（无准确 UTC 或每秒更新不足 15 次）要把时间戳字段高位置 1。

| 类型常量 | 值 | 记录内容 |
|----------|----|----------|
| `IPOPT_TS_TSONLY` | 0 | 只记时间戳 |
| `IPOPT_TS_TSANDADDR` | 1 | 地址 + 时间戳对 |
| `IPOPT_TS_PRESPEC` | 3 | 只对预先指定的地址记时间戳 |

Net/3 用 `struct ip_timestamp` 访问，主要字段有 `ipt_code`、`ipt_len`、`ipt_ptr`（当前写入位置）、`ipt_flg`（类型）和溢出计数 `ipt_oflw`。受 40 字节限制，最多记 **9 个时间戳**或 **4 个地址+时间戳对**。

---

<a id="ch09-insert"></a>

## 6. 外发侧：ip_insertoptions 与 ip_pcbopts

| 函数 | 调用时机 | 作用 |
|------|----------|------|
| `ip_pcbopts(optname, m, inp)` | 应用 `setsockopt(IP_OPTIONS)` | 校验选项合法性，存到 `inpcb` 的 `inp_options` |
| `ip_insertoptions(m, opt, phlen)` | `ip_output` 之前 | 把保存的选项插到 IP 首部后，调整 `ip_hl` |

链路：`sosetopt` → `ip_ctloutput` → `ip_pcbopts` → `inp_options` → 发包时 `ip_insertoptions` → `ip_output`。

---

<a id="ch09-hft"></a>

## HFT 关联：选项为何必须避开

| 开销来源 | 说明 |
|----------|------|
| 逐跳解析 | 每个路由器都在 `ipintr` 软中断里跑 `ip_dooptions` 的循环 |
| 路由查找 | RR / LSRR 需要 `ip_rtaddr`，缓存未命中就查完整路由表 |
| 校验和变长 | 选项算进 IP 首部，`in_cksum` 输入从 20 字节涨到最多 60 字节 |
| 分片放大 | copied=1 的选项复制进每个分片，首部更长、片更多 |
| 全局状态 | `ip_srcrt` 是全局静态区，多流并发有覆盖风险 |

**结论**：HFT 主机默认不发 IP 选项；路由选项带来的路径控制**收益远小于延迟与不确定性成本**。真正需要"固定路径"时用源目的地址 + 显式路由表，而不是让每跳都解析选项。

---

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| 选项上限 | 最多 40 字节，受 `ip_hl` 4 位限制 |
| 类型子字段 | copied / class / number，分别由 `IPOPT_COPIED` / `IPOPT_CLASS` / `IPOPT_NUMBER` 取 |
| 总调度 | `ip_dooptions` 返回 0 继续处理、返回 1 表示已转发/已丢弃 |
| 记录路由 | `IPOPT_RR` 最多 9 个地址，用 `ip_rtaddr` 找外出接口 |
| 源路由 | `IPOPT_LSRR` / `IPOPT_SSRR`；`save_rte` 保存、`ip_srcroute` 逆转 |
| 时间戳 | 三种类型，UTC 毫秒，最多 9 个时间戳 |
| 外发插入 | `ip_pcbopts` 存、`ip_insertoptions` 插 |

### 易混淆陷阱

1. **copied 位不是"是否处理"**，而是"分片时是否复制到每片"。
2. `ip_dooptions` 返回 1 **不代表出错**——源路由正常转发也返回 1。
3. 未知选项必须**忽略**而不是报错，否则新选项会让老路由器丢包。
4. `IP_HDRINCL` 时用户自写首部，选项由用户自己插入，`ip_insertoptions` 不会替你做。

---

## 延伸阅读

- 节级：[9.4 ip_dooptions](9.4~9.6-ip_dooptions函数-记录路由选项-源站和记录路由选项.md#94-ip_dooptions-函数) · [9.6 源站和记录路由](9.4~9.6-ip_dooptions函数-记录路由选项-源站和记录路由选项.md#96-源站和记录路由选项) · [9.8 ip_insertoptions](9.7~9.11-时间戳选项-ip_insertoptions函数-ip_pcbopts-限制-小结.md#98-ip_insertoptions-函数)
- 上一章：[ch08 IP](../chapter08-ip-protocol/study.md) · 下一章：[ch10 分片重装](../chapter10-ip-fragment-reassembly/study.md)
- Linux 对照：`ip_options_compile` / `ip_options_rcv_srr`
- 一页速览：[QUICKREF 第 9 章](../QUICKREF.md)
