# 第 13 章：IGMP（Internet Group Management Protocol）

> 按书节速记：[13.1 引言](13.1~13.3-引言-代码介绍-igmp结构.md#131-引言) · [13.2 代码介绍](13.1~13.3-引言-代码介绍-igmp结构.md#132-代码介绍) · [13.3 igmp结构](13.1~13.3-引言-代码介绍-igmp结构.md#133-igmp-结构) · [13.4 joingroup/fasttimo](13.4~13.8-igmp_joingroup-IGMP的protosw-igmp_input-igmp_leavegroup-小结.md#134-igmp_joingroup-与-igmp_fasttimo) · [13.5 IGMP protosw](13.4~13.8-igmp_joingroup-IGMP的protosw-igmp_input-igmp_leavegroup-小结.md#135-igmp-的-protosw) · [13.6 igmp_input](13.4~13.8-igmp_joingroup-IGMP的protosw-igmp_input-igmp_leavegroup-小结.md#136-igmp_input-与-igmp_leavegroup) · [13.7 igmp_leavegroup](13.4~13.8-igmp_joingroup-IGMP的protosw-igmp_input-igmp_leavegroup-小结.md#137-igmp_leavegroup) · [13.8 小结](13.4~13.8-igmp_joingroup-IGMP的protosw-igmp_input-igmp_leavegroup-小结.md#138-小结) · [QUICKREF §13](../QUICKREF.md)
> 编号说明：本仓 13.2=原书13.2、13.3=原书13.3、13.4=原书13.5+13.6、13.5=原书13.4、13.6=原书13.7、13.7=原书13.8、13.8=原书13.9。

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/igmp.c`、`netinet/igmp.h`、`netinet/in_var.h`

## 本节核心目标

搞懂一件事：**"加入组"这个动作在内核里不是一次性的，而是一段需要反复维护的状态机**。ch12 把 `in_multi` 建起来了，本章解释 IGMP 如何让上游路由器知道"这个网段还有人要这个组"，以及主机如何响应查询、何时停止报告。

HFT 落点很直接：**行情组播的 join 报告什么时候发、上游多久才把流引过来、开盘前怎样提前预热**——全在这一章的状态机里。

---

<a id="ch13-struct"></a>

## 1. igmp 结构：只有 8 字节的报文

`struct igmp`（`netinet/igmp.h`）是 IGMPv1 报文首部，固定 8 字节：

| 字段 | 长度 | 作用 |
|------|------|------|
| `igmp_type` | 1 字节 | 报文类型：`IGMP_HOST_MEMBERSHIP_QUERY`（0x11）、`IGMP_HOST_MEMBERSHIP_REPORT`（0x12）、`IGMP_DVMRP`（0x13，供 `mrouted` 用） |
| `igmp_code` | 1 字节 |  subtype；DVMRP 报文中承载特定编码，普通查询/报告通常为 0 |
| `igmp_cksum` | 2 字节 | IP 风格 16 位反码校验和 |
| `igmp_group` | 4 字节 | 组播地址；查询中为 0（全部组），报告中是具体组地址 |

**注意**：IGMP 报文封装在 IP 里，协议号 `IPPROTO_IGMP`（=2），IP 首部 TTL 通常为 1——它天生是"本地网段协议"，不跨路由器转发（除非组播路由协议自己处理）。

### 新手易懂版

把 IGMP 报文想成**小区业主群的接龙消息**："谁还要看 A 频道？"（查询，组地址填 0 表示所有频道）→ "我要！"（报告，填具体频道号）。整张纸条只有 8 个字：类型、子类型、校验码、频道号。

---

<a id="ch13-protosw"></a>

## 2. igmp protosw：把自己挂进协议分用表

Net/3 用 `struct protosw` 描述"某个协议收到包后交给谁"。IGMP 在 `igmp.c` 中定义自己的 `igmpprotosw`（名字各版本略有差异），关键要素：

| 要素 | 值/含义 |
|------|---------|
| 协议族 | `AF_INET` |
| 协议号 | `IPPROTO_IGMP` |
| 插口类型 | `SOCK_RAW`（原始插口语义） |
| 输入函数 | `igmp_input` |
| 初始化 | `igmp_init`（由 IP 初始化路径调用） |

`ipintr` 收到 IP 首部 `ip_p == IPPROTO_IGMP` 的包，就通过 `inetsw`（`AF_INET` 的 `protosw` 数组）找到这个表项，把 mbuf 交给 `igmp_input`。**没有这张表，IGMP 报文会被当未知协议丢弃**。

---

<a id="ch13-state"></a>

## 3. 成员状态机：`inm_state` 的四种状态

ch12 的 `struct in_multi` 里有两个 IGMP 字段：

| 字段 | 作用 |
|------|------|
| `inm_state` | 本机在该接口上对该组的成员状态 |
| `inm_timer` | 延迟报告/抑制用的倒计时 |

四种状态（定义在 `igmp.h`）：

| 状态 | 含义 | 典型迁移 |
|------|------|----------|
| `IGMP_IDLE_MEMBER` | 空闲成员， Join 后初态 | 收到查询 → `IGMP_LAZY_MEMBER` |
| `IGMP_LAZY_MEMBER` | 已收到查询，等随机延迟 | 定时器到 → 发报告 → `IGMP_SLEEPING_MEMBER` |
| `IGMP_SLEEPING_MEMBER` | 刚报告过，进入抑制期 | 被其他主机报告抑制 / 定时器到 → `IGMP_AWAKENING_MEMBER` |
| `IGMP_AWAKENING_MEMBER` | 活跃期结束前重新声明 | 再报告 → 回到 `IGMP_SLEEPING_MEMBER` |

**设计目的**：一个网段上若有 100 台主机都订阅同一组，不能 100 台同时回答查询——否则瞬间 100 个 IGMP 报告造成微突发。随机延迟 + 听到别人报告就"闭嘴"（**报告抑制**），让只有一台主机发言。

---

<a id="ch13-joingroup"></a>

## 4. igmp_joingroup：加入即报告

`ip_setmoptions(IP_ADD_MEMBERSHIP)` → `in_addmulti()` 建好 `in_multi` 后，调用 `igmp_joingroup(inm)`：

| 步骤 | 动作 |
|------|------|
| ① | 设置 `inm_state` 为报告状态，给 `inm_timer` 一个**随机小延迟** |
| ② | 构造 `struct igmp`：`igmp_type = IGMP_HOST_MEMBERSHIP_REPORT`，`igmp_group = inm_addr` |
| ③ | 经内部发送例程（Net/3 中常见 `igmp_sendpkt` 一类函数）发往该组 |
| ④ | 报告让本地网段上的组播路由器/其他主机知道"又有人要这个组" |

**关键点**：Net/3 的 IGMPv1 没有显式 "Leave" 报文——离开靠"沉默"（见 §7）。join 是**主动通知**，leave 是**被动超时**，两者不对称。

---

<a id="ch13-fasttimo"></a>

## 5. igmp_fasttimo：周期驱动的状态机引擎

`igmp_fasttimo()` 由内核**快速定时器**周期调用（约每 200ms 量级；不同版本周期略有差异），遍历 `in_multi` 链表处理每个成员：

| 状态/事件 | fasttimo 的动作 |
|-----------|-----------------|
| 有成员要发报告 | `inm_timer--`，减到 0 就发报告并切到抑制状态 |
| 收到查询后 | 给 `inm_timer` 设随机值（打散回复时间） |
| 听到别的主机报告 | 取消本机待发报告（报告抑制） |
| 活跃期计时 | 切换 `IGMP_AWAKENING_MEMBER` ↔ `IGMP_SLEEPING_MEMBER` |

**为什么用 fasttimo 而不是慢定时器**：IGMP 报告需要"快速但非即时"——随机延迟是毫秒级，慢定时器（秒级）太粗；放到 fasttimo 既能打散又不会忙等。

---

<a id="ch13-input"></a>

## 6. igmp_input：查询与报告的处理

`igmp_input(m, ...)` 是 IGMP 输入总入口，由 `ipintr` 经 `protosw` 分用过来。

### 6.1 通用校验

| 检查 | 失败动作 |
|------|----------|
| 长度 ≥ `sizeof(struct igmp)` | 丢弃 |
| IGMP 校验和 `igmp_cksum` | 丢弃 |
| `igmp_group` 是否为合法组播地址 | 丢弃/按需处理 |

### 6.2 成员查询（Query）

| 字段 | 值 |
|------|----|
| `igmp_type` | `IGMP_HOST_MEMBERSHIP_QUERY` |
| `igmp_group` | 通常 0 = 查询所有组 |

处理：对该**接收接口**上的所有 `in_multi`：
- 若 `inm_state == IGMP_IDLE_MEMBER` → 转入 `IGMP_LAZY_MEMBER`，设随机 `inm_timer`；
- 已在抑制期的成员不重复排报告。

**按接口过滤很关键**：查询从哪个接口来，只影响那个接口上的成员——行情口和管理口的组状态互不串扰。

### 6.3 成员报告（Report）

| 字段 | 值 |
|------|----|
| `igmp_type` | `IGMP_HOST_MEMBERSHIP_REPORT` |
| `igmp_group` | 具体组地址 |

处理：若本机在该组上已有待发报告，则**取消它**（报告抑制）；否则不动作。这样同一网段只有一台主机"代表"全体回答。

### 6.4 DVMRP

`IGMP_DVMRP` 类型由 `mrouted` 使用，承载组播路由协议消息（如路由探针/剪枝），是 ch14 的输入来源。普通主机一般忽略它。

---

<a id="ch13-leavegroup"></a>

## 7. igmp_leavegroup：沉默式离开

`ip_setmoptions(IP_DROP_MEMBERSHIP)` → `in_delmulti()` → `igmp_leavegroup(inm)`：

| 行为 | 说明 |
|------|------|
| 无显式 Leave 报文（IGMPv1） | 停止对该组的报告，等上游"组成员超时"自动 prune |
| 状态清理 | 清 `inm_timer`，移除 `in_multi`，撤销 `ether_multi` 引用 |
| 上游感知延迟 | 路由器组播转发表项靠超时老化，可能持续数分钟仍有流进来 |

**现代对照**：IGMPv2 引入显式 `IGMP_HOST_LEAVE_MESSAGE`（0x16），并区分"特定组查询"，把离开延迟从分钟级降到秒级。这是"HFT 不希望退订后还被无效流轰炸"的演进方向。

---

<a id="ch13-hft"></a>

## 8. HFT 关联：行情组播的 IGMP join

| 环节 | 内核行为 | 交易系统对策 |
|------|----------|--------------|
| 启动订阅 | `igmp_joingroup` 发成员报告 | 开盘前数分钟完成 join，socket 常驻 |
| 上游生效 | 路由器/交换机感知报告后开始转发 | 监控首包到达时间，纳入巡检 |
| 报告抑制 | 同网段多台主机只有一台发言 | 别依赖"每台都发报告"判断订阅成功 |
| 查询响应 | 收到查询后随机延迟回报告 | 交换机的 IGMP snooping 表要能稳定维持 |
| 退订 | v1 靠超时，v2 有显式 leave | 退订后仍可能收到流，IP 层会丢但网卡仍中断 |

**最容易踩的坑**：以为 `setsockopt(IP_ADD_MEMBERSHIP)` 返回 0 就"已经能收行情"。它只表示**本机状态建好了**，上游是否把流引过来还取决于 IGMP 报告传播 + 组播路由收敛。生产环境要把"join 成功"和"收到第一包行情"作为两个独立监控点。

---

<a id="ch13-exam"></a>

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| IGMP 报文 | `struct igmp` 8 字节：`igmp_type/code/cksum/group` |
| 协议号 | `IPPROTO_IGMP` = 2，TTL 通常 1，本地网段协议 |
| 协议注册 | `igmpprotosw` 挂到 `AF_INET` 的 `inetsw`，`igmp_input` 为入口 |
| 成员状态 | `IGMP_IDLE/LAZY/SLEEPING/AWAKENING_MEMBER` 四态 |
| 加入 | `igmp_joingroup` 发 `IGMP_HOST_MEMBERSHIP_REPORT` |
| 定时器 | `igmp_fasttimo` 周期扫 `in_multi`，随机延迟 + 报告抑制 |
| 查询 | `igmp_input` 收 `IGMP_HOST_MEMBERSHIP_QUERY`，按接口改状态 |
| 离开 | IGMPv1 无显式 leave，靠超时；v2 才有 leave 报文 |
| HFT | join 成功 ≠ 有流；开盘前预热、双点监控 |

### 易混淆陷阱

1. **IGMP 不是"传输行情数据的协议"**：它只传组成员关系，行情数据走 UDP（ch23）。
2. **报告抑制 ≠ 所有人都收到报告**：听到别人报告的本机会**取消**自己的报告，所以抓包只看到一台主机发言是正常的。
3. **IGMPv1 没有 Leave**：`igmp_leavegroup` 不发 leave 报文，别去报文中找。
4. **查询按接口生效**：`igmp_input` 只处理查询到达的那个接口上的成员，不是全局。
5. **`igmp_group == 0` 的查询**：表示"查询所有组"，不是"查询 0 组"。
6. **DVMRP 报文也走 IGMP 协议号**：`IGMP_DVMRP` 是给 `mrouted` 的，普通主机不处理。

---

## 延伸阅读

- 节级：[13.4 igmp_joingroup / fasttimo](13.4~13.8-igmp_joingroup-IGMP的protosw-igmp_input-igmp_leavegroup-小结.md#134-igmp_joingroup-与-igmp_fasttimo) · [13.6 igmp_input / leavegroup](13.4~13.8-igmp_joingroup-IGMP的protosw-igmp_input-igmp_leavegroup-小结.md#136-igmp_input-与-igmp_leavegroup)
- 上一章：[ch12 IP 多播](../chapter12-ip-multicast/study.md)（本节接着 `in_multi` 讲）
- 下一章：[ch14 多播选路](../chapter14-multicast-routing/study.md)（IGMP 续 + `mrouted`）
- 协议分用背景：[ch07 域和协议](../chapter07-domains-protocols/study.md)
- Linux 对照：`igmp.c`、`ip_mc_join_group`、IGMPv2/v3
- 一页速览：[QUICKREF §13](../QUICKREF.md)
