# 第 17 章：插口选项 —— 参数如何下沉到协议层

> 按书节速记：[17.1 引言](17.1~17.3-引言-代码介绍-setsockopt系统调用.md#171-引言) · [17.2 代码介绍](17.1~17.3-引言-代码介绍-setsockopt系统调用.md#172-代码介绍) · [17.3 setsockopt](17.1~17.3-引言-代码介绍-setsockopt系统调用.md#173-setsockopt-系统调用) · [17.4 getsockopt](17.4~17.8-getsockopt系统调用-fcntl与ioctl-getsockname-getpeername-小结.md#174-getsockopt-系统调用) · [17.5 fcntl/ioctl](17.4~17.8-getsockopt系统调用-fcntl与ioctl-getsockname-getpeername-小结.md#175-fcntl-与-ioctl) · [17.6 getsockname](17.4~17.8-getsockopt系统调用-fcntl与ioctl-getsockname-getpeername-小结.md#176-getsockname) · [17.7 getpeername](17.4~17.8-getsockopt系统调用-fcntl与ioctl-getsockname-getpeername-小结.md#177-getpeername) · [17.8 小结](17.4~17.8-getsockopt系统调用-fcntl与ioctl-getsockname-getpeername-小结.md#178-小结) · [QUICKREF §17](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`kern/uipc_socket.c`、`netinet/ip_output.c`（`ip_ctloutput`）、`netinet/tcp_output.c`（`tcp_ctloutput`）、`sys/protosw.h`

## 本节核心目标

搞懂 `setsockopt/getsockopt` 的**完整下沉路径**：用户参数先进内核 mbuf，再由 `sosetopt/sogetopt` 分流——`SOL_SOCKET` 级留在插口层自己处理，其他级别通过 `pr_ctloutput` 交给协议层（`PRCO_SETOPT`/`PRCO_GETOPT`）。`TCP_NODELAY`、`SO_RCVBUF` 这些 HFT 高频选项，就是靠这条路改到 tcpcb / sockbuf 上的。

---

<a id="ch17-path"></a>

## 1. 统一的下沉通道：pr_ctloutput

插口层和协议层之间有**两条**入口，不要混：

| 入口 | 请求类型 | 用途 | 例子 |
|------|----------|------|------|
| `pr_usrreq` | `PRU_xxx` | 控制面动作 | `PRU_ATTACH`/`PRU_BIND`/`PRU_CONNECT`/`PRU_SEND` |
| `pr_ctloutput` | `PRCO_SETOPT` / `PRCO_GETOPT` | **参数读写** | `TCP_NODELAY`/`IP_TTL`/`IP_MULTICAST_TTL` |

```text
setsockopt(fd, level, optname, val, len)
   │
   ├─ 用户 val 拷进内核 mbuf（sockargs / copyin）
   ├─ struct sockopt：sopt_dir/sopt_level/sopt_name/sopt_val/sopt_valsize
   └─ sosetopt(so, sopt)
        ├─ level == SOL_SOCKET → 插口层自己处理（改 so_options / sockbuf）
        └─ 其他 level → (*pr->pr_ctloutput)(so, sopt)
                          ├─ IPPROTO_TCP → tcp_ctloutput  → tcpcb.t_flags
                          ├─ IPPROTO_IP  → ip_ctloutput   → inpcb.inp_ip / inp_options
                          └─ IPPROTO_UDP → udp_ctloutput  → udp 专有项
```

**关键点**：`sosetopt` 自己不认识 `TCP_NODELAY`。它只认 `SOL_SOCKET` 那一组 `SO_*`；其他任何 level 一律转发。协议层收到时 `sopt_dir` 告诉它是 SET 还是 GET。

### 新手易懂版

**生活类比**：插口层是**前台**，协议层是**各业务部门**。

- 你说"改一下我的套餐"（`setsockopt`），前台先拿张**内部表格（mbuf）**抄下你的要求；
- 如果改的是**通用服务条款**（`SOL_SOCKET`，比如"给我个大号储物柜"=`SO_RCVBUF`），前台自己就能办；
- 如果改的是**专线业务细节**（`IPPROTO_TCP`，比如"别攒包，来一个发一个"=`TCP_NODELAY`），前台按铃转给**TCP 部门**，并把表格原样递过去；
- 表格上写着方向：SETTING（`PRCO_SETOPT`）还是 QUERY（`PRCO_GETOPT`）。

---

<a id="ch17-socket-level"></a>

## 2. SOL_SOCKET：插口层自己处理的选项

| 选项 | 落点 | 作用 |
|------|------|------|
| `SO_SNDBUF` / `SO_RCVBUF` | `sbreserve(&so->so_snd/so_rcv, size, p)` → `sb_hiwat` | 改缓冲高水位，直接影响 ch16 的阻塞与延迟 |
| `SO_SNDLOWAT` / `SO_RCVLOWAT` | `sb_lowat` | 改唤醒阈值，影响小包延迟 |
| `SO_SNDTIMEO` / `SO_RCVTIMEO` | `sb_timeo` | 给 `sbwait` 加超时，防止永久睡 |
| `SO_REUSEADDR` | `so_options` 置位 | `in_pcbbind` 检查它，决定端口能否复用（ch22） |
| `SO_KEEPALIVE` | `so_options` 置位 | TCP 保活 |
| `SO_BROADCAST` | `so_options` 置位 | 允许发广播 |
| `SO_LINGER` | `struct linger` 存 `so_linger` | 决定 close 时是否等待数据发完 |
| `SO_OOBINLINE` | `so_options` 置位 | 带外数据放正常接收流 |
| `SO_DEBUG` / `SO_DONTROUTE` | `so_options` | 调试标记 / 绕过选路 |

**HFT 高频三件套**：`SO_RCVBUF`（吸收行情突发）、`SO_SNDBUF`（避免订单突发被阻塞）、`TCP_NODELAY`（见下）。三者都必须**在 connect 之前设置**才对第一条连接生效——`sbreserve` 在 `PRU_ATTACH` 时按协议默认值初始化。

---

<a id="ch17-protocol-level"></a>

## 3. 协议层选项：PRCO_SETOPT / PRCO_GETOPT

| level | 处理函数 | 落到哪里 | 典型选项 |
|-------|----------|----------|----------|
| `IPPROTO_TCP` | `tcp_ctloutput` | `tcpcb.t_flags` / `t_keepinit` 等 | `TCP_NODELAY`、`TCP_MAXSEG`、`TCP_KEEPALIVE` |
| `IPPROTO_IP` | `ip_ctloutput` | `inpcb.inp_ip`（TOS/TTL）、`inp_options`、`inp_moptions` | `IP_TOS`、`IP_TTL`、`IP_OPTIONS`、`IP_MULTICAST_*` |
| `IPPROTO_UDP` | `udp_ctloutput` | UDP 专有项 | 大多委托给 `ip_ctloutput` |

`struct sockopt` 的关键字段：

| 字段 | 作用 |
|------|------|
| `sopt_dir` | `PRCO_SETOPT` 或 `PRCO_GETOPT` |
| `sopt_level` | `SOL_SOCKET` / `IPPROTO_TCP` / `IPPROTO_IP` … |
| `sopt_name` | 具体选项名（`TCP_NODELAY` 等） |
| `sopt_val` / `sopt_valsize` | 内核侧的值缓冲与长度 |

**GET 的回流**：`sogetopt` 处理完 `SOL_SOCKET` 或 `pr_ctloutput(PRCO_GETOPT)` 后，把结果放进内核 mbuf，系统调用最后 `copyout` 回用户缓冲区，并可能修正返回长度。

---

<a id="ch17-nodelay"></a>

## 4. TCP_NODELAY 全路径（HFT 必背）

```text
setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one))
 → copyin / sockargs              （用户值 → 内核）
 → sosetopt(so, sopt)             （level != SOL_SOCKET → 转发）
 → tcp_ctloutput(so, sopt)        （PRCO_SETOPT 分支）
 → 校验 sopt_valsize == sizeof(int)，取 int 值
 → tp->t_flags |= TF_NODELAY      （或清除）
 → 后续每次 tcp_output：若 TF_NODELAY 置位，跳过 Nagle 判定
 → 小段立即发出，不再等 ACK/凑 MSS
```

**为什么 HFT 必须开**：Nagle 算法会"有未确认的小段就先攒着"，在请求-响应交替的订单路径上，攒包会凭空多一个 RTT 的等待。设 `TCP_NODELAY` 后小订单立即上路，代价是线上小包变多——对低延迟链路是划算的。

**常见翻车**：
- 在 `connect` **之后**才设——虽然生效，但首包可能已经按 Nagle 发出去了；
- 把 level 写成 `SOL_SOCKET`——`sosetopt` 不认识，返回 `ENOPROTOOPT`；
- socket 类型不是 TCP（UDP 没有 `tcpcb`），`tcp_ctloutput` 拿不到 `tp`，无效。

---

<a id="ch17-hft"></a>

## 5. HFT 关联

| 关注点 | 实现层事实 | 建议 |
|--------|-----------|------|
| `TCP_NODELAY` | 改 `tcpcb.t_flags` 的 `TF_NODELAY`，每次 `tcp_output` 检查 | 连接建立前设置；与 `TCP_QUICKACK` 区分（后者不在 Net/3） |
| `SO_RCVBUF` | 改 `so_rcv.sb_hiwat`，决定突发吸收能力 | 太小 → 丢包/阻塞；太大 → 尾部延迟堆积，按带宽时延积估算 |
| `SO_RCVLOWAT` | 改 `so_rcv.sb_lowat` | 设 1 保证小包立即唤醒，配合批量读取摊薄系统调用 |
| 选项下沉开销 | 每次 setsockopt 都 copyin + 函数指针 + 协议层交换机 | **配置期操作**，绝不放进每笔订单热路径 |
| 多播行情 | `IP_MULTICAST_TTL`/`IP_MULTICAST_LOOP` 走 `ip_setmoptions` 存 `inp_moptions` | 见 ch12；接收侧 `IP_ADD_MEMBERSHIP` 同理 |

**一句话**：选项不改协议正确性，只改策略参数；把策略在**建连前一次性配好**，热路径上不要再碰 setsockopt。

---

<a id="ch17-exam"></a>

## 6. 本章考点汇总

| 考点 | 内容 |
|------|------|
| 两条入口 | `pr_usrreq` = 动作；`pr_ctloutput` = 选项（`PRCO_SETOPT`/`PRCO_GETOPT`） |
| `sosetopt/sogetopt` | `SOL_SOCKET` 自己处理，其余转发 `pr_ctloutput` |
| `struct sockopt` | `sopt_dir`/`sopt_level`/`sopt_name`/`sopt_val`/`sopt_valsize` |
| 缓冲选项 | `SO_SNDBUF`/`SO_RCVBUF` → `sbreserve` → `sb_hiwat` |
| `TCP_NODELAY` | `IPPROTO_TCP` → `tcp_ctloutput` → `tcpcb.t_flags` 的 `TF_NODELAY` |
| IP 选项 | `IP_TTL`/`IP_TOS` → `inpcb.inp_ip`；多播 → `inp_moptions` |
| 参数方向 | SET 从用户拷入内核；GET 从内核 `copyout` 回用户 |

### 易混淆陷阱

1. **`pr_usrreq` ≠ `pr_ctloutput`**：`setsockopt` 走后者；`bind/connect` 走前者。
2. **level 写错就 `ENOPROTOOPT`**：`TCP_NODELAY` 必须是 `IPPROTO_TCP`，不是 `SOL_SOCKET`。
3. **`SO_RCVBUF` 改的是 `sb_hiwat`，不是 `sb_lowat`**：前者是容量，后者是唤醒阈值，是两个独立选项。
4. **`sogetopt` 的 GET 方向**：`PRCO_GETOPT` 的结果先放内核 mbuf，最后由系统调用 `copyout`；不要在协议层直接写用户指针。

---

## 延伸阅读

- 节级：[17.3 setsockopt](17.1~17.3-引言-代码介绍-setsockopt系统调用.md#173-setsockopt-系统调用) · [17.4 getsockopt](17.4~17.8-getsockopt系统调用-fcntl与ioctl-getsockname-getpeername-小结.md#174-getsockopt-系统调用)
- 上一章：[ch16 插口 I/O](../chapter16-socket-io/study.md) —— `sb_hiwat`/`sb_lowat` 在那里决定阻塞
- 水位实战：[16.7 sosend](../chapter16-socket-io/16.7~16.9-sosend函数-readreadvrecvfromr-recvmsg.md#167-sosend-函数) · [16.11 soreceive](../chapter16-socket-io/16.10~16.14-recvit-soreceive函数-soreceive代码-select-小结.md#1611-soreceive-函数)
- 多播选项：[ch12 IP 多播](../chapter12-ip-multicast/study.md)
- 一页速览：[QUICKREF 第 17 章](../QUICKREF.md)
