# 第 31 章：BPF —— BSD 分组过滤程序（BSD Packet Filter）

> 按书节速记：[31.1 引言](31.1~31.3-引言-代码介绍-bpf_if结构.md#311-引言) · [31.2 代码介绍](31.1~31.3-引言-代码介绍-bpf_if结构.md#312-代码介绍) · [31.3 bpf_if 结构](31.1~31.3-引言-代码介绍-bpf_if结构.md#313-bpf_if-结构) · [31.4 bpf_d 结构](31.4~31.7-bpf_d结构与设备控制-BPF的输入-BPF输出-小结.md#314-bpf_d-结构与设备控制bpf_d-structure) · [31.5 BPF 的输入](31.4~31.7-bpf_d结构与设备控制-BPF的输入-BPF输出-小结.md#315-bpf-的输入bpf-input) · [31.6 BPF 的输出](31.4~31.7-bpf_d结构与设备控制-BPF的输入-BPF输出-小结.md#316-bpf-输出) · [31.7 小结](31.4~31.7-bpf_d结构与设备控制-BPF的输入-BPF输出-小结.md#317-小结) · [QUICKREF §31](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`net/bpf.c`、`net/bpf.h`、`net/bpf_filter.c`、`net/if.h`

## 本节核心目标

搞懂"抓包为什么能在内核里先过滤"：BPF 在接口驱动收包路径上挂一个 tap（`bpf_tap`），用用户安装的过滤程序在内核判定要不要这个包，只有命中的才进入 BPF 缓冲、再被读到用户态。这就是 `tcpdump` 的后端，也是现代 eBPF/XDP"把处理放在离数据最近的地方"的思想源头。

---

<a id="ch31-why"></a>

## 1. 为什么需要 BPF

| 朴素做法 | 问题 |
|----------|------|
| 把每个包都拷到用户态再过滤 | 总线/内存带宽与系统调用开销爆炸，高速链路下必然丢包 |
| 在驱动里硬编码过滤逻辑 | 每换一个需求就要改内核、重启 |
| BPF 做法 | 用户下发**过滤程序**到内核，内核在 tap 点执行，只把命中的包放进缓冲 |

**核心收益**：过滤发生在**用户态拷贝之前**。一个只关心 RARP 的进程，不会让全部以太网帧都进入用户态——省掉的是最贵的那次 `uiomove` 拷贝。

**HFT 关联**：抓包本身会抢 CPU 和内存带宽。BPF 让"只抓我关心的行情流"成为低成本操作；现代对应物是 `AF_PACKET` TPACKET_V3 的环形缓冲、XDP 在驱动最早点过滤/丢弃——一脉相承。

---

<a id="ch31-if"></a>

## 2. bpf_if 结构（31.3）：把 tap 挂到接口上

BPF 维护一个全局链表 `bpf_iflist`，每个支持 BPF 的接口有一个 `struct bpf_if`。

| 字段 | 作用 |
|------|------|
| `bif_next` | 链表下一个接口 |
| `bif_dlist` | 该接口上已打开并配置好的 BPF 设备链表 |
| `bif_driverp` | 指向接口的 `if_bpf` 指针（注意：指向的是指针本身，不是 `ifnet`） |
| `bif_dlt` | 链路类型：`DLT_EN10MB`、`DLT_SLIP`、`DLT_NULL` 等 |
| `bif_hdrlen` | 每包附加的 `bpf_hdr` 长度 |
| `bif_ifp` | 对应的 `ifnet` |

驱动在初始化时调用 `bpfattach(ifp, dlt, hdrlen)` 建立这个结构。以太网、SLIP、环回接口都调用了它——所以 `tcpdump` 能抓这三种接口的包。

**开关语义**：`bif_driverp` 为空表示接口没挂 BPF；配置设备后它指向 `if_bpf`，等于告诉驱动"开始向 BPF 递包"。这就是书里说的"给网络接口加上开关"。

---

<a id="ch31-d"></a>

## 3. bpf_d 结构（31.4）：设备描述与 ioctl

进程打开 `/dev/bpf0`、`/dev/bpf1`… 得到一个 BPF 设备。每个设备**同一时刻只能被一个进程打开**（被占用则 `open` 返回 `EBUSY`，`tcpdump` 会依次尝试下一个）。

| 组成 | 内容 |
|------|------|
| 设备状态 | `bpf_d` 结构，挂到 `bif_dlist` |
| 过滤程序 | `bd_filter`（`bpf_insn` 数组）+ 长度 |
| 三缓冲 | `bd_sbuf`（store）、`bd_fbuf`（free）、`bd_hbuf`（hold） |
| 超时 | `bd_rtout`（读取超时） |
| 统计 | `bd_rcount`（收到的分组数）、`bd_dcount`（缓冲满而丢弃的分组数） |

### 关键 ioctl

| ioctl | 作用 | HFT 意义 |
|-------|------|----------|
| `BIOCSETIF` | 把设备绑定到某个接口 | 选对抓包网卡 |
| `BIOCSETF` | 安装过滤程序（指令数组） | **过滤下沉到内核的关键调用** |
| `BIOCGBLEN` | 查询缓冲长度 | 观测默认 8192 字节是否够用 |
| `BIOCSBLEN` | 设置缓冲长度 | 缓冲太小 → `bd_dcount` 增长 → 抓包丢样本 |
| `BIOCPROMISC` | 置混杂模式 | 抓经过本机的所有帧 |
| `BIOCFLUSH` | 丢弃缓冲中现有数据 | 切换过滤条件后清场 |
| `BIOCGSTATS` / `BIOCGDLT` | 取统计 / 链路类型 | 用 `bd_dcount/bd_rcount` 判断丢包率 |

**默认缓冲 8192 字节**：书里明确提到每个 BPF 设备默认分配 8192 字节，所以系统管理员通常限制 BPF 设备数量。HFT 上抓行情时若缓冲太小，丢的不是网络包，而是**样本**——分析结论会失真。

---

<a id="ch31-filter"></a>

## 4. 过滤器指令集（31.4 衔接）

BPF 过滤器是一个小型虚拟机程序，指令结构 `struct bpf_insn` 含 `code`、`jt`、`jf`、`k` 四个字段：操作码、真分支偏移、假分支偏移、常数/参数。

| 指令族 | 典型操作 |
|--------|----------|
| 加载 | `BPF_LD` / `BPF_LDX`，地址模式 `BPF_ABS`（绝对偏移）、`BPF_IND`（间接）、`BPF_LEN`（包长）、`BPF_MEM` |
| 运算 | `BPF_ALU`：加减乘除、与或移位 |
| 跳转 | `BPF_JMP`：`BPF_JA`、`BPF_JEQ`、`BPF_JGT`、`BPF_JGE`、`BPF_JSET` |
| 返回 | `BPF_RET`：`BPF_K`（返回常数）或 `BPF_A`（返回累加器值），决定保留字节数（0 = 丢弃） |
| 杂项 | `BPF_MISC` / `BPF_MSH` 等 |

过滤程序由 `bpf_validate` 校验后再安装，由 `bpf_filter` 在收包路径上执行。`tcpdump -d` 能把表达式 dump 成这套指令——看得见、可验证。

**HFT 关联**：过滤是**解释执行的轻量 VM**，每条指令成本可控且可预测。它不像通用脚本语言那样有不可控的停顿——这是抓包不干扰交易的前提。eBPF 后来引入 JIT、maps 和 verifier，但"在内核近源处执行用户下发的小程序"这个范式没变。

---

<a id="ch31-input"></a>

## 5. 输入路径：bpf_tap → catchpacket → bpfread（31.5）

| 阶段 | 函数 | 动作 |
|------|------|------|
| 接口 tap | `bpf_tap`（线性缓冲）/ `bpf_mtap`（mbuf） | 驱动在收/发路径上调用，把包递给接口上的所有 BPF 设备 |
| 过滤与捕获 | `catchpacket` | 执行过滤程序；命中则加 `bpf_hdr` 拷入 store 缓冲 |
| 读取 | `bpfread` | store 缓冲满或超时到期 → 与 hold 缓冲交换 → `uiomove` 拷给用户 |

每个交给用户的包前附 `struct bpf_hdr`：`bh_tstamp`（捕获时间戳）、`bh_caplen`（实际保存字节数）、`bh_datalen`（原始包长）、`bh_hdrlen`（首部长度+填充）。

### 三缓冲为什么是三个

| 缓冲 | 角色 |
|------|------|
| store（`bd_sbuf`） | 当前正在装包 |
| hold（`bd_hbuf`） | 已装满，等用户来读 |
| free（`bd_fbuf`） | 空闲备用 |

三缓冲让"写入"和"用户读取"不必互相等待：store 满时与 free 交换，读之前 hold 与 store 交换。代价是缓冲满时新包只能丢弃（`bd_dcount++`）。

---

<a id="ch31-output"></a>

## 6. 输出路径（31.6）

BPF 不只听，还能往接口队列注入分组：进程向 BPF 设备 `write`，数据经接口的输出路径发出。典型用途是注入测试帧或构造协议报文。HFT 场景里这个能力很少用，但它说明 BPF 是**双向设备**，不只是被动探针。

---

<a id="ch31-hft"></a>

## HFT 关联：BPF → eBPF/XDP 的脉络

| 维度 | classic BPF（本书） | 现代对应 |
|------|---------------------|----------|
| 执行位置 | 接口驱动 tap 点，内核态 | eBPF 在 hook 点（socket/TC/XDP），XDP 在驱动 RX 最早点 |
| 过滤效果 | 内核先过滤，减少拷到用户态 | XDP 可在**驱动层直接丢弃**，包根本不进协议栈 |
| 拷贝 | 仍有"tap → 内核缓冲 → uiomove 到用户"两次拷贝 | `AF_XDP` UMEM / TPACKET_V3 环形缓冲做到用户与内核共享内存，接近零拷贝 |
| 安全性 | `bpf_validate` 校验跳转与长度 | eBPF verifier + JIT，安全性与性能同时提升 |
| 可观测性 | `tcpdump` / libpcap | `bpftool`、eBPF tracing、XDP 统计 |

**要讲清楚的一点**：BPF 的历史贡献是"**过滤在内核做，减少用户态拷贝**"，它不是严格意义上的零拷贝；真正的零拷贝要等到 AF_XDP/UMEM 这类共享内存方案。HFT 选型时应区分这两个层次，别把"BPF 减少拷贝"说成"BPF 零拷贝"。

**实践建议**：HFT 抓包应（1）用精准过滤表达式只抓目标流；（2）调大 `BIOCSBLEN` 并监控 `bd_dcount/bd_rcount`；（3）优先在交换机做端口镜像/ERSPAN 分流，别让抓包和交易抢同一块网卡的中断预算。

---

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| 设备 | `/dev/bpfN`，同一设备同时只供一个进程打开（`EBUSY`） |
| 挂接点 | `bpfattach` 建 `bpf_if`，`bif_driverp` 指向 `if_bpf` 作为开关 |
| 结构 | `struct bpf_d`：三缓冲、过滤程序、超时、统计 |
| 核心 ioctl | `BIOCSETIF`、`BIOCSETF`、`BIOCGBLEN`/`BIOCSBLEN`、`BIOCPROMISC`、`BIOCGSTATS` |
| 指令集 | `BPF_LD/LDX`、`BPF_ALU`、`BPF_JMP`、`BPF_RET`；`bpf_validate` + `bpf_filter` |
| 输入路径 | `bpf_tap`/`bpf_mtap` → `catchpacket` → `bpfread` |
| 首部 | `bpf_hdr`：`bh_tstamp`、`bh_caplen`、`bh_datalen`、`bh_hdrlen` |
| 默认缓冲 | 8192 字节，满则丢包并计入 `bd_dcount` |
| 现代演进 | classic BPF → eBPF verifier/JIT → XDP 最早点过滤 → AF_XDP 近零拷贝 |

### 易混淆陷阱

1. BPF 是"内核过滤减少用户态拷贝"，**不是**严格零拷贝；真正零拷贝是 AF_XDP/UMEM 那类方案。
2. `bif_driverp` 指向的是接口的 `if_bpf` **指针**，不是 `ifnet` 结构本身。
3. `bh_caplen` 是实际保存的字节数，`bh_datalen` 是原始长度；抓包设 snaplen 时两者会不同。
4. `bd_dcount` 统计的是**因为 BPF 缓冲满而丢弃**的包，不是网络丢包——别和网络指标混用。
5. `BIOCSETF` 安装的是过滤**程序**（指令数组），不是简单的五元组结构体。

---

## 延伸阅读

- 节级：[31.4 bpf_d 结构](31.4~31.7-bpf_d结构与设备控制-BPF的输入-BPF输出-小结.md#314-bpf_d-结构与设备控制bpf_d-structure) · [31.5 BPF 的输入](31.4~31.7-bpf_d结构与设备控制-BPF的输入-BPF输出-小结.md#315-bpf-的输入bpf-input)
- 上一章：[ch30 TCP 用户需求](../chapter30-tcp-user-requests/study.md)
- 前置：[ch04 以太网](../chapter04-ethernet-interface/study.md) · [ch02 mbuf](../chapter02-mbuf/study.md)
- 相关：[ch23 UDP](../chapter23-udp/study.md)（行情封装）· QUICKREF §31：[../QUICKREF.md](../QUICKREF.md)
- Linux 对照：`AF_PACKET` / classic BPF → eBPF / XDP（`11.5` 抓包与内核旁路主题）
- 一页速览：[QUICKREF 第 31 章](../QUICKREF.md)
