# 第 12 章：IP 多播（IP Multicast）

> 按书节速记：[12.1 引言](12.1~12.3-引言-以太网多播地址映射-代码介绍.md#121-引言) · [12.2 以太网多播地址](12.1~12.3-引言-以太网多播地址映射-代码介绍.md#122-以太网多播地址映射与-ether_multi) · [12.3 代码介绍](12.1~12.3-引言-以太网多播地址映射-代码介绍.md#123-代码介绍) · [12.4 ether_multi](12.4~12.6-ether_multi结构-in_multi结构-ip_moptions结构.md#124-ether_multi-结构) · [12.5 in_multi](12.4~12.6-ether_multi结构-in_multi结构-ip_moptions结构.md#125-in_multi-结构) · [12.6 ip_moptions](12.4~12.6-ether_multi结构-in_multi结构-ip_moptions结构.md#126-ip_moptions-结构) · [12.7 多播插口选项](12.7~12.9-多播插口选项-ip_setmoptions-多播TTL.md#127-多播插口选项) · [12.8 ip_setmoptions](12.7~12.9-多播插口选项-ip_setmoptions-多播TTL.md#128-ip_setmoptionsif--ttl--loop-与加入离开组) · [12.9 多播TTL](12.7~12.9-多播插口选项-ip_setmoptions-多播TTL.md#129-多播-ttl) · [12.10 加入组](12.10~12.12-加入组-退出组-ip_getmoptions.md#1210-加入组) · [12.11 退出组](12.10~12.12-加入组-退出组-ip_getmoptions.md#1211-退出组) · [12.12 ip_getmoptions](12.10~12.12-加入组-退出组-ip_getmoptions.md#1212-ip_getmoptions) · [12.13 多播输入](12.13~12.16-多播输入处理-多播输出处理-性能考虑-小结.md#1213-多播输入处理) · [12.14 多播输出](12.13~12.16-多播输入处理-多播输出处理-性能考虑-小结.md#1214-多播输出处理) · [12.15 性能](12.13~12.16-多播输入处理-多播输出处理-性能考虑-小结.md#1215-性能考虑) · [12.16 小结](12.13~12.16-多播输入处理-多播输出处理-性能考虑-小结.md#1216-小结) · [QUICKREF §12](../QUICKREF.md)
> 编号说明：本仓 12.2=原书12.3+12.5、12.3=原书12.2、12.4=原书12.4、12.5=原书12.6、12.6=原书12.7、12.7=原书12.8、12.8=原书12.10、12.9=原书12.9、12.10=原书12.11、12.11=原书12.12、12.12=原书12.13、12.13=原书12.14、12.14=原书12.15、12.15=原书12.16、12.16=原书12.17。

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`net/if_ether.h`、`netinet/in_var.h`、`netinet/ip_var.h`、`netinet/ip_input.c`、`netinet/ip_output.c`

## 本节核心目标

搞懂一件事：**一份行情组播包，从"应用加入组"到"网卡收包"再到"内核决定要不要把它交给插口"，中间维护了哪几张表、走了哪几个函数**。

单播只有"我对它"一条线；多播多出三个维度：**哪个接口**（`imo_multicast_ifp`）、**传多远**（TTL）、**本机是否加入**（`in_multi` + `ip_moptions` 成员列表）。这一章就是把这三个维度在 Net/3 里的落点讲清楚。

---

<a id="ch12-map"></a>

## 1. 以太网多播地址映射：32 个 IP 组挤一个 MAC

### 映射规则

IPv4 组播地址是 D 类（`224.0.0.0/4`，高 4 位固定 `1110`）。以太网多播 MAC 固定前缀 `01:00:5e`，把 IP 地址的**低 23 位**直接填入 MAC 低 23 位，最高位为 0：

| 层次 | 位数 | 内容 |
|------|------|------|
| IP 组播地址 | 32 bit | 高 4 位 `1110` + 28 位组 ID |
| 参与映射 | 23 bit | 只取组 ID 的**低 23 位** |
| 丢弃 | 5 bit | 组 ID 的高 5 位被舍弃 |
| 以太网 MAC | 48 bit | `01:00:5e` + 0 + 上述 23 位 |

**结论**：`2^28` 个组 ID 映射到 `2^23` 个 MAC → **平均 32 个 IP 组共用一个 MAC**。网卡只能按 MAC 过滤，多出来的包靠 IP 层再筛一遍。

### HFT 关联

交易所行情常用 `239.x.x.x`（admin-scoped）组播。两个不同品种若组 ID 仅在**被丢弃的高 5 位**不同（例如 `239.1.1.1` 与 `239.129.1.1`，低 23 位同为 `0x010101`），**会落到同一个多播 MAC**。网卡硬件过滤放行后，协议栈还要按 IP 目的地址丢弃约 31/32 的包——这就是"MAC 折叠导致的多播接收开销"，HFT 选组地址时应让各组落在不同的 23 位映射桶里，避免互相污染。

---

<a id="ch12-ether-multi"></a>

## 2. ether_multi 结构：接口的"多播 MAC 名单"

### 结构拆解

`struct ether_multi`（`net/if_ether.h`）挂在每个以太网接口的多播地址链表上，记录"本接口要收哪些 MAC"：

| 字段（Net/3 名） | 作用 |
|------------------|------|
| `enm_addrlo` / `enm_addrhi` | 地址范围的低/高值；相等表示单个地址 |
| `enm_ac` | 使用该范围的**引用计数**（多个 IP 组可能映射到同一 MAC） |
| `enm_next` | 链表下一个 `ether_multi` |

**关键点**：因为 32:1 折叠，`enm_ac` 常常 >1——两个 IP 组加入后，`ether_addmulti` 发现 MAC 已存在，只把 `enm_ac` 加一，不重复编程网卡。只有当计数归零（最后一个组离开）才真正下发 `SIOCDELMULTI` 让网卡过滤掉该 MAC。

### 新手易懂版

把网卡想成**小区门卫**，他只认"访客名单"（MAC 名单）。`ether_multi` 就是名单上的一行，`enm_ac` 是"这行被几户人家共用"。32 户共用一个访客码，门卫放进来 32 份信，其中 31 份是送给别家的——信箱主人（IP 层）还得自己再挑一遍。

---

<a id="ch12-recv"></a>

## 3. 以太网多播接收：硬件过滤 + 软件再筛

### 接收路径

| 步骤 | 位置 | 动作 |
|------|------|------|
| ① | 网卡 | 目的 MAC 首字节最低位为 1 → 多播帧；对照 `ether_multi` 名单过滤 |
| ② | `ether_input` | 拆以太网首部，判断 `ETHERTYPE_IP` → 上送 IP 输入 |
| ③ | `ipintr` | 按 IP 目的地址判断本机是否加入该组（见 §9） |
| ④ | 插口层 | 匹配到 `ip_moptions.imo_membership[]` 的插口才投递 |

**易错**：网卡的"多播过滤"是**不完全过滤**——硬件按 MAC 放行，IP 层按 32 位地址精确丢弃。所以"收包量"由 MAC 决定，"真正处理的包量"由 IP 地址决定，两者差约 32 倍。

---

<a id="ch12-in-multi"></a>

## 4. in_multi 结构：每接口 × 每组的本机状态

### 结构拆解

`struct in_multi`（`netinet/in_var.h`）由 `in_addmulti` 分配，描述"本机在**某个接口**上加入了**某个组**"：

| 字段（Net/3 名） | 作用 |
|------------------|------|
| `inm_addr` | 组播 IP 地址 |
| `inm_ifp` | 指向加入该组的 `ifnet` 接口 |
| `inm_next` | 链表下一个 `in_multi` |
| `inm_refcount` | 被多少插口/成员关系引用 |
| `inm_timer` / `inm_state` | IGMP 报告定时器与成员状态（供 ch13 使用） |

**为什么按接口分开**：同一个组可以在 `em0` 加入、在 `em1` 不加入。行情组播往往**只订阅专网口**，另一个口不能收到——`inm_ifp` 就是这个约束的载体。

### HFT 关联

| 场景 | 影响 |
|------|------|
| 行情网卡与管理网卡分离 | `in_addmulti(group, ifp)` 必须绑到行情口，绑错口 = 收不到行情 |
| 多插口订阅同一组 | `inm_refcount` 增加；最后一个插口退出才真正发 IGMP leave |
| 接口 down/up | `in_multi` 随接口状态失效，需重新 join |

---

<a id="ch12-ipmoptions"></a>

## 5. ip_moptions 结构：每插口的多播"发送参数包"

### 结构拆解

`struct ip_moptions`（`netinet/ip_var.h`）由 `ip_setmoptions` 维护，作为 `ip_output` 的可选参数传入：

| 字段（Net/3 名） | 对应插口选项 | 作用 |
|------------------|--------------|------|
| `imo_multicast_ifp` | `IP_MULTICAST_IF` | 指定外出接口，NULL 表示由路由决定 |
| `imo_multicast_ttl` | `IP_MULTICAST_TTL` | 外出组播 TTL，默认 1 |
| `imo_multicast_loop` | `IP_MULTICAST_LOOP` | 是否把本机发出的组播回环给自己 |
| `imo_num_memberships` | `IP_ADD_MEMBERSHIP` | 本插口已加入的组数 |
| `imo_membership[]` | — | 指向 `in_multi` 的数组，上限 `IP_MAX_MEMBERSHIPS` |

**两套状态别混**：`in_multi` 是"接口级组成员状态"，`ip_moptions` 是"插口级发送/订阅状态"。前者回答"网卡要不要收这个 MAC"，后者回答"这个插口想发多远、想收哪些组"。

---

<a id="ch12-sockopt"></a>

## 6. 多播插口选项一览

| 选项 | 方向 | 内核动作 |
|------|------|----------|
| `IP_MULTICAST_IF` | 设/取 | 存/读 `imo_multicast_ifp` |
| `IP_MULTICAST_TTL` | 设/取 | 存/读 `imo_multicast_ttl` |
| `IP_MULTICAST_LOOP` | 设/取 | 存/读 `imo_multicast_loop` |
| `IP_ADD_MEMBERSHIP` | 设 | `in_addmulti` + IGMP join |
| `IP_DROP_MEMBERSHIP` | 设 | `in_delmulti` + IGMP leave |

所有选项都经 `ip_setmoptions(optname, &imop, m)` / `ip_getmoptions(optname, imo, &m)` 落到 `inpcb` 上挂的 `ip_moptions`。

---

<a id="ch12-setmoptions"></a>

## 7. ip_setmoptions：三个基础选项怎么落盘

`ip_setmoptions` 的分支逻辑（细节见 [12.8 节级笔记](12.7~12.9-多播插口选项-ip_setmoptions-多播TTL.md#128-ip_setmoptionsif--ttl--loop-与加入离开组)）：

| 选项 | 入参来源 | 处理要点 |
|------|----------|----------|
| `IP_MULTICAST_IF` | `struct in_addr` 或接口索引 | 找到对应 `ifnet`，存入 `imo_multicast_ifp` |
| `IP_MULTICAST_TTL` | 1 字节 | 校验 0~255，存 `imo_multicast_ttl` |
| `IP_MULTICAST_LOOP` | 1 字节布尔 | 存 `imo_multicast_loop`，默认开 |

注意：`IP_MULTICAST_IF` 若给的是地址，内核要遍历接口地址找匹配 `ifnet`；给错地址 → 返回错误，多播包仍走默认路由。

---

<a id="ch12-getmoptions"></a>

## 8. ip_getmoptions：读回当前值

| 选项 | 返回内容 |
|------|----------|
| `IP_MULTICAST_IF` | 接口地址（若 `imo_multicast_ifp` 为 NULL 则返回 `INADDR_ANY`） |
| `IP_MULTICAST_TTL` | `imo_multicast_ttl` |
| `IP_MULTICAST_LOOP` | `imo_multicast_loop` |

`getmoptions` 不分配 `ip_moptions`（若无则用临时零值结构返回默认值），与 `setmoptions` 需要 `**imop` 以便**懒分配**不同——这是初学时最常见的签名困惑点。

---

<a id="ch12-join"></a>

## 9. 加入组：in_addmulti → SIOCADDMULTI → ether_addmulti

### 调用链

| 步骤 | 函数/ioctl | 动作 |
|------|-----------|------|
| ① | `in_addmulti(addr, ifp)` | 查/建 `in_multi`，`inm_refcount++`，若首次则发 IGMP join |
| ② | `if_ioctl(ifp, SIOCADDMULTI, ...)` | 把 IP 组映射成多播 MAC，交给驱动 |
| ③ | `ether_addmulti(enm, ac)` | 在 `ether_multi` 链表增项或 `enm_ac++`，编程网卡过滤器 |
| ④ | `igmp_joingroup(inm)` | 发 IGMP 成员报告（见 ch13） |

**去重逻辑**：同一接口同一组只建一个 `in_multi`；不同组映射到同一 MAC 时，`ether_multi.enm_ac` 累加。最终"离开"必须等所有引用都释放。

### HFT 关联：行情组播启动序列

生产环境的订阅顺序应该是：
1. 创建 UDP socket → `bind` 到行情端口；
2. `setsockopt(IP_ADD_MEMBERSHIP)` 指定行情组 + **行情网卡地址**；
3. 立刻 `igmp_joingroup` 发出成员报告；
4. 等 IGMP 报告被交换机/路由器感知（毫秒级）后才有组播流到达。

**启动竞态**：join 报告发出到上游组播转发生效有延迟。开盘前几分钟就该完成 join 并保持 socket 常驻，否则开盘瞬间的行情头几拍会丢——这正是 HFT "邻居缓存预热"思路在组播侧的对应物。

---

<a id="ch12-leave"></a>

## 10. 离开组：in_delmulti / ether_delmulti

| 函数 | 动作 |
|------|------|
| `in_delmulti(inm)` | `inm_refcount--`；归零则从 `in_multi` 链表摘除，调用 IGMP leave |
| `if_ioctl(SIOCDELMULTI, ...)` | 通知驱动撤销 MAC 过滤 |
| `ether_delmulti(enm, ac)` | `enm_ac--`；归零才摘 `ether_multi` 并重编程网卡 |

**陷阱**：只要还有一个插口订阅着映射到同一 MAC 的**别的组**，`enm_ac` 就不为 0，网卡仍收这个 MAC 的所有包——"我退订了却还在收包"是正常现象，包在 IP 层被丢。

---

<a id="ch12-ttl"></a>

## 11. 多播 TTL：MBONE 与扩展环搜索

### 语义

| TTL | 含义 |
|-----|------|
| 0 | 只在本机回环（不出网卡） |
| 1（默认） | 仅本地网段，不经过路由器 |
| >1 | 每过一个组播路由器减 1，归 0 丢弃 |
| 阈值 32/64/128/255 | MBONE 早期约定的"作用域"等级 |

### 扩展环搜索（Expanding Ring Search）

客户端把同一查询以 **TTL=1,2,3,…** 递增发送：先探最近网段，没有回应就加大 TTL 向外扩一圈。优点是**用最小范围找到最近的服务**，避免全网广播风暴。

### HFT 关联

| 场景 | 建议 |
|------|------|
| 行情源在本机房 | TTL=1，跨网段由组播路由（ch14）处理，不要放大 |
| 行情源跨数据中心 | 由 `mrouted` 的 `v_threshold` 控制边界，TTL 只是第一道门 |
| 组播探测/发现 | 扩展环搜索找最近的行情网关，比单播轮询省带宽 |
| 组播 TTL 设太小 | 包过不了第一跳组播路由器 → "join 成功但收不到流" |

TTL 选项经 `ip_setmoptions(IP_MULTICAST_TTL, ...)` 设置，最终写入 `ip_output` 发出的 IP 首部 `ip_ttl`。

---

<a id="ch12-input"></a>

## 12. 多播输入：ipintr 的额外判断

`ipintr` 是 IP 输入总闸（见 ch08）。对组播包，它比单播多做几件事：

| 判断 | 目的 |
|------|------|
| 目的地址是否 `IN_MULTICAST` | 区分组播/单播路径 |
| TTL 是否合法 | 丢弃 TTL=0 或源路由异常的组播 |
| 本机是否加入该组（查 `in_multi`） | 没加入的直接丢，不浪费插口查找 |
| `imo_multicast_loop` | 决定是否接收**本机自己发出**的组播副本 |

**回环细节**：本机发组播时，`ip_output` 会根据 `imo_multicast_loop` 把一份副本**重新注入 `ipintr`**。若应用既发又收同一组且 loop 开着，会收到自己发的包——行情系统做"发订阅请求 / 收行情"时要留意这种自环。

---

<a id="ch12-output"></a>

## 13. 多播输出：ip_output 的多播分支

`ip_output(m, opt, ro, flags, imo, ...)` 收到 `imo != NULL` 且目的为组播时：

1. **选接口**：优先 `imo_multicast_ifp`，否则查路由；
2. **TTL**：取 `imo_multicast_ttl`（默认 1）写入 `ip_ttl`；
3. **转 MAC**：`ip` 组播地址 → `01:00:5e` + 低 23 位；
4. **回环**：若 `imo_multicast_loop` 为真，复制一份走 `ipintr`；
5. **若配置了多播路由**（ch14），调用内核转发入口交给 `mrouted` 建立的 `vif` 转发表。

---

<a id="ch12-perf"></a>

## 14. 性能考虑

| 因素 | 后果 | 对策 |
|------|------|------|
| 32:1 MAC 折叠 | 网卡收约 32 倍无关包 | 组地址错开 23 位映射桶；硬件多播过滤 |
| 地址过滤在 IP 层 | 每包多一次 `in_multi` 链表查找 | 减少组成员数量；哈希化（现代内核） |
| `m_pullup` | 首部断裂时多一次拷贝 | 预留 headroom（见 ch02） |
| IGMP 定时器 | 周期性报告/查询占用 CPU | 控制组数量 |
| 多插口共享组 | `inm_refcount`/`enm_ac` 争用 | 单插口复用，避免每线程一个 socket |

---

<a id="ch12-exam"></a>

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| MAC 映射 | `01:00:5e` + IP 低 23 位 → **32:1 折叠** |
| `ether_multi` | 接口的多播 MAC 名单，`enm_ac` 是共享引用计数 |
| `in_multi` | 每接口 × 每组的本机状态，`inm_refcount` + IGMP 状态 |
| `ip_moptions` | 每插口发送参数：IF / TTL / LOOP / membership[] |
| 加入组 | `in_addmulti` → `SIOCADDMULTI` → `ether_addmulti` → IGMP join |
| 离开组 | `in_delmulti` / `ether_delmulti`，计数归零才真生效 |
| TTL | 默认 1；MBONE 阈值；扩展环搜索 |
| 输入 | `ipintr` 多播额外判断 + 本机发包的 loopback |
| 输出 | `ip_output` 用 `imo` 选接口/TTL/MAC |

### 易混淆陷阱

1. **`in_multi` vs `ip_moptions`**：前者"接口加入了哪些组"，后者"这个插口怎么发、订阅哪些组"。一个在接口层，一个在插口层。
2. **MAC 过滤 ≠ IP 投递**：网卡放行的是整个 23 位桶，IP 层才做 28 位精确匹配；"收到包"不等于"应用拿到包"。
3. **`enm_ac` 不为 0**：别的组共用同一 MAC 时，你退订了网卡仍在收——别误判为内核 bug。
4. **TTL=0 不是"不发"**：只在本机回环；`IP_MULTICAST_LOOP=0` 才是关闭自环。
5. **多播地址必须用 D 类**：`239.x.x.x` 合法，`224.0.0.x` 是保留本地网段地址，别乱用。
6. **`ip_getmoptions` 的 `imo` 可为 NULL**：读默认值的路径和`setmoptions` 的懒分配不一样。

---

## 延伸阅读

- 节级：[12.2 以太网多播地址](12.1~12.3-引言-以太网多播地址映射-代码介绍.md#122-以太网多播地址映射与-ether_multi) · [12.8 ip_setmoptions](12.7~12.9-多播插口选项-ip_setmoptions-多播TTL.md#128-ip_setmoptionsif--ttl--loop-与加入离开组)
- 上一章：[ch11 ICMP](../chapter11-icmp/study.md) · 下一章：[ch13 IGMP](../chapter13-igmp/study.md)
- 组播三线：[ch13 IGMP](../chapter13-igmp/study.md) → [ch14 多播选路](../chapter14-multicast-routing/study.md)
- 收发热路径：[ch08 IP](../chapter08-ip-protocol/study.md) · [ch23 UDP](../chapter23-udp/study.md)
- 一页速览：[QUICKREF §12](../QUICKREF.md)
