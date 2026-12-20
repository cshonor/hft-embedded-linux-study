# 第 18 章：Radix 树路由表（Radix Tree Routing Tables）

> 按书节速记：[18.1 引言](18.1~18.3-引言-路由表结构-选路插口.md#181-引言) · [18.2 路由表结构](18.1~18.3-引言-路由表结构-选路插口.md#182-路由表结构) · [18.3 选路插口](18.1~18.3-引言-路由表结构-选路插口.md#183-选路插口) · [18.4 代码介绍](18.4~18.6-代码介绍-Radix结点数据结构-路由结构.md#184-代码介绍) · [18.5 radix结点](18.4~18.6-代码介绍-Radix结点数据结构-路由结构.md#185-radix-结点数据结构) · [18.6 rtentry](18.4~18.6-代码介绍-Radix结点数据结构-路由结构.md#186-路由结构) · [18.7 初始化](18.7~18.9-初始化-rn_init-重复键与掩码链表.md#187-初始化route_init-与-rtable_init) · [18.8 rn_init/rn_inithead](18.7~18.9-初始化-rn_init-重复键与掩码链表.md#188-rn_init-与-rn_inithead) · [18.9 重复键/掩码链表](18.7~18.9-初始化-rn_init-重复键与掩码链表.md#189-重复键与掩码链表) · [18.10 rn_match/LPM](18.10~18.12-rn_match与最长前缀匹配-rn_search与rn_match-小结.md#1810-rn_match-与最长前缀匹配lpm) · [18.11 rn_search](18.10~18.12-rn_match与最长前缀匹配-rn_search与rn_match-小结.md#1811-rn_search-与-rn_match) · [18.12 小结](18.10~18.12-rn_match与最长前缀匹配-rn_search与rn_match-小结.md#1812-小结) · [QUICKREF §18](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`net/radix.h`、`net/radix.c`、`net/route.h`、`net/route.c`

## 本节核心目标

搞懂一件事：**内核如何用一棵与协议无关的比特树，为任意目的地址挑出"最具体"的那条路由**。Net/3 不用哈希表而用 radix（Patricia 变体）树，是因为路由匹配是"最长前缀匹配（LPM）"而非精确相等。HFT 视角：每个外发包的"发往哪个接口、下一跳是谁"都要先过这棵树，它是收包热路径之前的一道必经关卡。

---

<a id="ch18-why"></a>

## 1. 为什么不是哈希表

### 战略意义

路由表的查询语义是 LPM：`/32` 主机路由 > `/24` 子网路由 > `/16` 网络路由 > 默认路由。哈希表擅长精确匹配，无法直接表达"前缀长度优先级"。

| 方案 | 精确查找 | 最长前缀 | Net/3 选择 |
|------|----------|----------|------------|
| 线性链表 | O(N) | O(N) | 早期简单实现，条目多则慢 |
| 哈希表 | O(1) | 需按掩码长度分表逐次试 | 现代内核常用（配合 trie） |
| radix/Patricia 树 | O(W) | **一次下树 + 局部回溯** | ✅ Net/3 采用 |

`W` 是键的比特宽度。树按**键的比特序列**比较，与地址族无关——同一套 `radix.c` 同时服务 IPv4、IPv6、ISO 等协议族。

### 新手易懂版

**生活类比**：查字典不是从头翻到尾，而是按字母一级级缩小范围。radix 树就像一棵"按 0/1 字母分支"的字典树：每个内部节点问一个问题（"第 N 位是 0 还是 1？"），走到底落在一条具体路由上。若没落到完全相同的地址，就"往回走几步"看看路上有没有更宽的匹配——这就是回溯。

---

<a id="ch18-node"></a>

## 2. Radix 结点数据结构

### struct radix_node 的关键字段

| 字段 | 内部节点含义 | 叶子节点含义 |
|------|--------------|--------------|
| `rn_bit` | ≥0：需要测试的位序号 | 负值：`-1 - 掩码索引`（第一个 0 位的位置） |
| `rn_bmask` | 单字节位掩码，直接对某字节做 `&` 测试 | 0 |
| `rn_mklist` | 子树中"能让本测试位变 0"的掩码链表 | 指向自己掩码所在的 `radix_mask` 节点 |
| `rn_parent` | 父节点 | 父节点（回溯路径） |
| `rn_off` | 字节偏移（从 sockaddr 起始算） | — |
| `rn_l` / `rn_r` | 左右孩子 | — |
| `rn_key` / `rn_mask` | — | 键（sockaddr）/ 网络掩码 |
| `rn_dupedkey` | — | 重复键链表（同一键挂多条路由） |
| `rn_flags` | `RNF_ROOT` / `RNF_ACTIVE` / `RNF_NORMAL` | 同左 |

**union 手法**：内部节点与叶子共用一块内存——`rn_l/rn_r` 和 `rn_key/rn_mask/rn_dupedkey` 是 union 的两个视图，由"是否叶子"决定解释方式，和 mbuf 的 union 思路一脉相承（[ch02](../chapter02-mbuf/2.4~2.6-mbuf结构-简单mbuf宏与函数-m_devget与m_pullup.md#24-mbuf-结构)）。

### struct radix_mask（掩码节点）

| 字段 | 作用 |
|------|------|
| `rm_mask` | 掩码字节序列（与键等长） |
| `rm_leaf` | 使用该掩码的叶子 |
| `rm_mklist` | 更宽一级的掩码链（回溯时继续尝试） |
| `rm_refs` | 引用计数，删除时归零才回收 |

### 三个哨兵节点

`rn_inithead` 初始化时预置全 0 键与全 1 键两个根叶子，再加"默认路由"（掩码全 0）作为全 0 叶子的重复键。**意义**：任何查找都能落到一个叶子，不必处理"走不到底"的分支；默认路由天然是最后兜底。

---

<a id="ch18-key"></a>

## 3. 键值编码：按位交错测试

### 测试位从哪开始

键是 `sockaddr_in` 的**整个字节序列**，不只是 32 位 IP：

| 字节区间 | 内容 | 位序 |
|----------|------|------|
| 0–1 | `sin_len`、`sin_family` | 0–15 |
| 2–3 | `sin_port` | 16–31 |
| 4–7 | `sin_addr` | **32–63** |

因此书里的位号从 32 起算才是 IP 地址第一位。`rn_off`（字节偏移）+ `rn_bmask`（单字节内某一位）预先算好，查找时**一次 `&` 测试一个字节**，不必每次做除法求位偏移。

### 按掩码位交错

对 `140.252.13.32/27` 这类网络路由，树只测试掩码为 1 的那些位——相当于把路由按掩码 bit 交错地铺在树上。掩码中**第一个 0 的位置**决定了叶子的 `rn_bit` 负值编码，查找时据此快速判断"这个叶子带多宽的掩码"。

### HFT 关联：位并行的思想

| radix 的做法 | 现代硬件/软件对应 |
|--------------|-------------------|
| 逐位分支 + 单字节 `bmask` 测试 | TCAM 的**全并行比较**：所有表项同时比对，取优先级最高者 |
| 一次下树 + 少量回溯 | DIR-24-8 / poptrie：按 8 位一跳，用位图压平树高 |
| 与地址族无关 | DPDK `rte_lpm` 用 24 位数组 + 8 位步长做查表 |

**结论**：Net/3 用软件模拟了"位并行"的近似——尽量少测试位、少回溯。HFT 把这件事交给 TCAM/ASIC，本质是把 radix 的 O(W) 次内存访问压成一次并行查询。

---

<a id="ch18-ops"></a>

## 4. 插入、删除与查找

### 插入（rn_addroute / rn_insert / rn_addmask）

1. 从树顶按位测试走到叶子；
2. 若落点键相同 → 挂进 `rn_dupedkey` 重复键链；
3. 若不同 → 找到两键第一次分叉的位，`rn_newpair` 创建内部节点把两边分开；
4. 若带掩码 → `rn_addmask` 把掩码挂到相关祖先的 `rn_mklist`，供回溯使用。

### 删除（rn_delete）

摘叶子或重复键项 → 若内部节点退化为单孩子则合并（保持 Patricia 无单路分支的性质）→ `rm_refs` 归零时释放掩码节点。

### 查找三步（rn_match 的核心）

| 步骤 | 动作 | 失败后 |
|------|------|--------|
| ① Patricia 寻叶 | 按 `rn_bit`/`rn_bmask` 走到叶子 | — |
| ② 叶内匹配 | 比较 `rn_key` 全等；否则在 `rn_dupedkey` 链上逐条做 `(key & mask) == route` | 继续 ③ |
| ③ 回溯 | 沿 `rn_parent` 向上，检查各祖先 `rn_mklist`，找最宽仍匹配的掩码 | 到根仍未命中 → 默认路由 |

**优先级**：完全相同的主机路由 > 最长掩码匹配 > 默认路由。`rn_search` 只做"走到叶子 + 精确比较"，不回溯、不看掩码；`rn_lookup` 是按"键 + 掩码"做精确查找的入口（`rnh_lookup`），**真正承担 LPM 的是 `rn_match`（`rnh_match`）**。

<a id="ch18-dupmask"></a>

### 重复键与掩码列表的意义

同一个网络地址可能同时存在网络路由、克隆出的主机路由、默认路由。它们键相同但掩码不同，只能靠 `rn_dupedkey` 串起来；掩码按宽度组织在 `rn_mklist` 里。这是"为什么路由表不能只按 key 建索引"的根本原因。

---

<a id="ch18-hft"></a>

## 5. HFT 关联：查找开销与路由缓存

### 每包成本

| 环节 | 成本 | HFT 关注点 |
|------|------|-----------|
| radix 下树 | 约 32 次（IPv4）指针追逐 + 字节 `&` | 指针追逐 = cache miss，比算术贵得多 |
| 回溯 | 通常 0–几次 | 掩码越分散，回溯越多 |
| 命中后 | `rt_refcnt++`，拿 `rt_gateway`/`rt_ifp` | 路由项常驻 cache 才好 |

### 为什么必须有路由缓存

1. **下树是随机内存访问**：行情目的 IP 往往集中在一两个地址，每包重算 LPM 纯属浪费；
2. **Net/3 的做法**：`rtalloc`/`rtalloc1` 查表后增加 `rt_refcnt`，结果缓存在 `struct route` / PCB 中，后续包直接复用；`RTF_CLONING` 路由还能克隆出精确主机项（见 [ch19](../chapter19-routing-requests-messages/study.md)）；
3. **缓存失效代价**：路由变更（`RTM_CHANGE`）或接口 down 会让缓存指向错误出口，触发丢包/绕路；
4. **HFT 实践**：开盘前把行情源、网关、订单目的地的路由**预热**进缓存并核对 `rt_gateway`；交易网段避免动态路由协议抖动；用静态路由 + 独立管理网卡隔离控制面。

**一句话**：radix 树解决了"怎么找对"，路由缓存解决"别每包都找"。现代 DPDK 把两者合并为预置的精确匹配表（`rte_lpm` + hash），命中即转发。

---

<a id="ch18-exam"></a>

## 6. 本章考点汇总

| 考点 | 内容 |
|------|------|
| 树类型 | radix（Patricia 变体），按 `sockaddr` **比特序列**比较，与协议族无关 |
| 节点复用 | `struct radix_node` 内部节点/叶子用 union 共享存储 |
| 位测试 | `rn_bit`（位序）+ `rn_bmask`（单字节掩码）+ `rn_off`（字节偏移） |
| 叶子编码 | `rn_bit < 0`，值为 `-1 - 掩码第一个 0 位的位置` |
| 掩码节点 | `struct radix_mask`：`rm_mask`/`rm_leaf`/`rm_mklist`/`rm_refs` |
| 查找三步 | 寻叶 → 叶内/重复键匹配 → 沿 `rn_parent` 回溯查 `rn_mklist` |
| LPM 函数 | **`rn_match`** 做最长前缀；`rn_lookup` 做键+掩码精确查找；`rn_search` 只精确寻叶 |
| 重复键 | `rn_dupedkey`，解决"同键不同掩码" |
| 缓存 | `rtalloc`/`rt_refcnt`/`RTF_CLONING`；避免每包查树 |

### 易混淆陷阱

1. **`rn_lookup` ≠ LPM**：常有人把"查路由"统称 `rn_lookup`，Net/3 里 LPM 实际由 `rn_match` 完成；`rn_lookup` 是精确键+掩码查找。
2. **`rn_bit` 正负号**：内部节点 ≥0 表示测试位；叶子 <0 编码的是掩码索引，不是"无效位"。
3. **`rn_mklist` 只在祖先**：掩码挂在能让其测试位变 0 的祖先上，回溯时才用；不是每个节点都有。
4. **键含 sockaddr 头**：位号 32 起才是 IPv4 地址，别把 `rn_off` 当成 IP 内的偏移。
5. **默认路由是重复键**：它和全 0 哨兵叶重叠，不是独立的一棵子树。

---

## 延伸阅读

- 节级：[18.5 Radix 结点数据结构](18.4~18.6-代码介绍-Radix结点数据结构-路由结构.md#185-radix-结点数据结构) · [18.10 rn_match 与 LPM](18.10~18.12-rn_match与最长前缀匹配-rn_search与rn_match-小结.md#1810-rn_match-与最长前缀匹配lpm)
- 上一章：[ch17 插口选项](../chapter17-socket-options/study.md)
- 前置：[ch03 ifaddr/sockaddr](../chapter03-interface-layer/study.md) —— 树里存的键就是 `sockaddr`
- 相关：[ch06 IP 编址](../chapter06-ip-addressing/study.md) —— `in_ifinit` 用 `rtrequest` 往这棵树加直连路由
- 下一章：[ch19 选路请求和选路消息](../chapter19-routing-requests-messages/study.md) —— 谁在改这棵树
- 后续：[ch20 选路插口](../chapter20-routing-socket/study.md) · [ch21 ARP](../chapter21-arp/study.md) —— LPM 命中后如何找到 MAC
- Linux 对照：[12-kernel-networking](../../12-kernel-networking/) —— `fib_trie` / `fib_lookup`
- 一页速览：[QUICKREF 第 18 章](../QUICKREF.md)
