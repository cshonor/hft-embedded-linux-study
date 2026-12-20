# 第 11 章：ICMP —— Internet 控制报文协议

> 按书节速记：[11.1 引言](11.1~11.3-引言-代码介绍-icmp结构.md#111-引言) · [11.2 代码介绍](11.1~11.3-引言-代码介绍-icmp结构.md#112-代码介绍) · [11.3 icmp结构](11.1~11.3-引言-代码介绍-icmp结构.md#113-icmp-结构) · [11.4 protosw](11.4~11.6-ICMP的protosw-输入处理-差错处理.md#114-icmp-的-protosw) · [11.5 icmp_input](11.4~11.6-ICMP的protosw-输入处理-差错处理.md#115-输入处理icmp_input-函数) · [11.6 差错处理](11.4~11.6-ICMP的protosw-输入处理-差错处理.md#116-差错处理) · [11.7 请求处理](11.7~11.9-请求处理-重定向处理-应答处理.md#117-请求处理request-handling) · [11.8 重定向](11.7~11.9-请求处理-重定向处理-应答处理.md#118-重定向处理) · [11.9 应答处理](11.7~11.9-请求处理-重定向处理-应答处理.md#119-应答处理) · [11.10 输出处理](11.10~11.12-输出处理-icmp_error函数-icmp_reflect.md#1110-输出处理) · [11.11 icmp_error](11.10~11.12-输出处理-icmp_error函数-icmp_reflect.md#1111-icmp_error-函数) · [11.12 icmp_reflect](11.10~11.12-输出处理-icmp_error函数-icmp_reflect.md#1112-icmp_reflect) · [11.13 icmp_send](11.13~11.15-icmp_send-icmp_sysctl-小结.md#1113-icmp_send) · [11.14 icmp_sysctl](11.13~11.15-icmp_send-icmp_sysctl-小结.md#1114-icmp_sysctl) · [11.15 小结](11.13~11.15-icmp_send-icmp_sysctl-小结.md#1115-小结) · [QUICKREF §11](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/ip_icmp.c`、`netinet/ip.h`、`netinet/in.h`

## 本节核心目标

搞懂 ICMP 的两个身份：**差错报告者**（不可达、超时、需分片）和**查询应答者**（echo、时间戳、地址掩码、路由器发现）。对 HFT 而言，ICMP 不传业务数据，却直接决定**PMTUD 能否收敛、丢包原因能否被诊断、重定向会不会悄悄改路由**。

---

<a id="ch11-struct"></a>

## 1. icmp 结构与协议注册

### struct icmp

| 字段 | 作用 |
|------|------|
| `icmp_type` | 报文类型（echo、unreachable、redirect、timestamp 等） |
| `icmp_code` | 类型内的进一步细分（如不可达的原因码） |
| `icmp_cksum` | **覆盖整个 ICMP 报文**的校验和（与 IP 只保首部不同） |
| 联合视图 | 用宏访问 `icmp_id`、`icmp_seq`、`icmp_gwaddr`（重定向网关）、`icmp_pptr`（参数问题位移）、`icmp_mask`（地址掩码）、`icmp_data`（数据起点）、`icmp_otime`/`icmp_rtime`/`icmp_ttime`（时间戳） |
| 内嵌原首部 | 差错报文里携带出错数据报的 IP 首部 + 前 64 位数据 |

**为什么用宏访问联合**：不同类型报文复用同一块内存的不同位置；`icmp_id` / `icmp_seq` 这类宏让代码可读，不必记联合成员名。

### ICMP 的 protosw

ICMP 在 `inetsw[]` 里注册自己的 `protosw` 项，协议号 `IPPROTO_ICMP`，`pr_input` 指向 `icmp_input`。因此它和 UDP/TCP 一样，都是经 `ipintr` 的 `ip_protox[]` 分用上来的"传输层客户"。

| 事实 | 含义 |
|------|------|
| 用 SOCK_RAW 类型注册 | ping 等工具通过原始插口收发 ICMP |
| `icmp_input` 作为输入入口 | 所有 ICMP 包先过 `in_cksum` 校验，再按类型分派 |

---

<a id="ch11-input"></a>

## 2. 输入总入口：icmp_input

`icmp_input(m, hlen)` 分三步：**校验 → 分类型处理 → 上交或应答**。

| 步骤 | 动作 | 失败 |
|------|------|------|
| 校验 | 整个 ICMP 报文 `in_cksum` 必须为 0 | 丢弃（无 ICMP 差错嵌套） |
| 长度 | 至少有基本首部；差错报文要含足够的内嵌原首部 | 丢弃 |
| 分派 | 按 `icmp_type` 走不同分支 | 未知类型忽略 |

| 类型族 | 处理路径 |
|--------|----------|
| 差错（不可达/超时/源抑制/参数问题） | 转换成 `PRC_xxx` 码，经 `pr_ctlinput` 通知对应运输协议 |
| 重定向 | 校验来源合法性后，**更新路由表** |
| 请求（echo/时间戳/掩码/路由器请求） | 构造应答，交 `icmp_reflect` |
| 应答（echo reply 等） | 经 `pr_ctlinput` 交给等待的进程（如 ping） |

**防 ICMP 嵌套**：ICMP 差错报文**不会为另一个 ICMP 差错报文生成差错**——否则两个坏包互相触发差错会形成风暴。

---

<a id="ch11-error"></a>

## 3. 差错处理：icmp_error

`icmp_error(m, type, code, dest, mtu)` 是**输出侧**构造差错报文的核心函数，被 IP 层多处调用。

| 调用方 | 触发 | type / code |
|--------|------|-------------|
| `ipintr` 验证失败的部分场景 | 目的不可达 / 协议不可达 | `ICMP_UNREACH` + 对应 code |
| `ip_forward` | TTL 归零 | `ICMP_TIMXCEED`（code=in transit） |
| `ip_forward` | DF 置位且超 MTU | `ICMP_UNREACH` / `PRC_UNREACH_NEEDFRAG`（携带 MTU）→ **PMTUD** |
| `ip_reass` / `ip_slowtimo` | 重装超时 | `ICMP_TIMXCEED`（code=reassembly） |
| `ip_dooptions` | 选项参数错误 | `ICMP_PARAMPROB` |

| 构造动作 | 说明 |
|----------|------|
| 取原数据报前 64 位 | IP 首部 + 前 8 字节载荷，作为差错载荷 |
| 填 `icmp_type` / `icmp_code` | 由调用方指定 |
| 写下一跳 MTU | 需分片场景写入 `mtu` 参数 |
| 算 `icmp_cksum` | 覆盖整个 ICMP 报文 |
| 发送 | 交 `ip_output` |

**HFT 关联**：PMTUD 完全依赖这条路径。若防火墙屏蔽 ICMP 不可达（需分片），发送方永远不知道该缩小包 → 持续分片 → 持续丢包放大 → 延迟失控。

---

<a id="ch11-request"></a>

## 4. 请求处理：四种查询

| 类型 | 请求 / 应答常量 | 行为 |
|------|----------------|------|
| 回显询问 | `ICMP_ECHO` / `ICMP_ECHOREPLY` | 原样回显数据（ping），改类型为 reply，交换源目的 |
| 时间戳询问 | `ICMP_TSTAMP` / `ICMP_TSTAMPREPLY` | 填写 `icmp_otime`（到达时间）、`icmp_rtime`（发送时间）、`icmp_ttime`（原时间戳） |
| 地址掩码询问 | `ICMP_MASKREQ` / `ICMP_MASKREPLY` | 应答外出接口的 `icmp_mask`（网络掩码） |
| 信息询问 | `ICMP_IREQ` / `ICMP_IREQREPLY` | 历史遗留，现代很少用 |
| 路由器发现 | `ICMP_ROUTERADVERT` / `ICMP_ROUTERSOLICIT` | 主机发请求、路由器通告默认路由 |

所有"请求 → 应答"共用 `icmp_reflect` 完成：**交换源/目的地址、逆转源路由（`ip_srcroute`）、重算校验和、交 `icmp_send`**。

---

<a id="ch11-redirect"></a>

## 5. 重定向与回答处理

### 重定向（ICMP_REDIRECT）

| 约束 | 原因 |
|------|------|
| 只接受来自**当前直连路由器**的重定向 | 防止伪造重定向劫持流量 |
| 只接受网关在直连网络上的重定向 | 避免绕过真实路径 |
| 通过选路接口更新路由（`rtalloc` / `rtrequest`） | 新增或修正主机路由 |

`icmp_code` 区分 `PRC_REDIRECT_NET`（网络重定向）与 `PRC_REDIRECT_HOST`（主机重定向）。

### 回答处理

echo reply / timestamp reply 等到达时，经 `pr_ctlinput` 唤醒等待中的原始插口进程——`ping` 就是这么拿到 RTT 的。

---

<a id="ch11-output"></a>

## 6. 输出三兄弟：icmp_reflect / icmp_send / icmp_sysctl

| 函数 | 角色 |
|------|------|
| `icmp_reflect(m)` | 把收到的请求变成应答：交换地址、调 `ip_srcroute` 逆转源路由、重算校验和 |
| `icmp_send(m, opt)` | 真正发送：加 IP 首部（`IPPROTO_ICMP`），交 `ip_output`，`opt` 携带源路由选项 |
| `icmp_sysctl` | 管理 ICMP 相关全局 MIB 变量（`net.inet.icmp` 树） |

**调用链**：`icmp_input` →（请求分支）→ `icmp_reflect` → `icmp_send` → `ip_output` → 接口输出。

---

<a id="ch11-hft"></a>

## HFT 关联：ICMP 不是"无关流量"

| 场景 | 影响 |
|------|------|
| PMTUD | 屏蔽 ICMP 不可达（需分片）会让路径 MTU 无法收敛，分片持续存在 |
| 重定向 | 伪造/误配重定向可把行情流量引到非最优路径，增加跳数与抖动 |
| 差错速率 | 大量错误配置会触发 ICMP 差错风暴，占用 `splnet` 软中断时间 |
| 诊断价值 | `icmp_error` 的 type/code 是定位"为什么丢包"的第一手证据 |
| 校验和 | ICMP 校验和覆盖**整个报文**，`icmp_send` / `icmp_error` 都要算 |

**实践建议**：HFT 主机应允许必要的 ICMP（尤其不可达需分片、超时），同时对重定向保持严格校验；排障时先看 ICMP 类型再怀疑应用。

---

## 本章考点汇总

| 考点 | 内容 |
|------|------|
| 校验和范围 | ICMP 覆盖**整个报文**，IP 只保首部 |
| 注册方式 | `inetsw[]` 中 `protosw` 的 `pr_input = icmp_input` |
| 输入分派 | 差错→`PRC_xxx`/`pr_ctlinput`；请求→`icmp_reflect`；重定向→改路由 |
| 差错构造 | `icmp_error` 携带原数据报前 64 位；不嵌套 ICMP 差错 |
| PMTUD | `ICMP_UNREACH` + 需分片码 + 下一跳 MTU |
| 请求类型 | echo、timestamp、address mask、router discovery |
| 输出链 | `icmp_reflect` → `icmp_send` → `ip_output` |

### 易混淆陷阱

1. `icmp_cksum` 覆盖**整个 ICMP 报文**，不是只保首部（和 `ip_sum` 不同）。
2. ICMP 差错报文**不再为 ICMP 报文生成差错**，否则会无限循环。
3. `icmp_error` 是**发送**差错，`icmp_input` 是**接收并分派**差错——方向别搞反。
4. 重定向必须来自直连路由器且网关在直连网络上，否则应忽略而非照单更新路由。

---

## 延伸阅读

- 节级：[11.5 icmp_input](11.4~11.6-ICMP的protosw-输入处理-差错处理.md#115-输入处理icmp_input-函数) · [11.7 请求处理](11.7~11.9-请求处理-重定向处理-应答处理.md#117-请求处理request-handling) · [11.11 icmp_error](11.10~11.12-输出处理-icmp_error函数-icmp_reflect.md#1111-icmp_error-函数)
- 上一章：[ch10 分片重装](../chapter10-ip-fragment-reassembly/study.md) · 下一章：[ch12 IP 多播](../chapter12-ip-multicast/study.md)
- PMTUD 关联：[10.3 分片](../chapter10-ip-fragment-reassembly/10.1~10.3-引言-代码介绍-分片.md#103-分片fragmentation)
- Linux 对照：`icmp_rcv` / `icmp_send` / `icmp_reply`（[12-kernel-networking](../../12-kernel-networking/)）
- 一页速览：[QUICKREF 第 11 章](../QUICKREF.md)
