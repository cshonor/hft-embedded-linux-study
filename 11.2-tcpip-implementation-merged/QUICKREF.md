# 31 章一页速览 · 核心函数 + HFT 关联（4.4BSD-Lite / Net/3）

> 配合 [OUTLINE.md](./OUTLINE.md) · 结构对照见 [VERSIONS.md](./VERSIONS.md)

| 章 | 主题 | 核心结构 / 函数 | 为什么 HFT 要看 |
|----|------|----------------|----------------|
| 1 | 概述 | `mbuf`、`ipintr`、中断级 `splnet` | 端到端收发全景；中断上下文概念 |
| 2 | mbuf | `mbuf` 128B / 簇 2KB、`m_get`、`m_pullup`、`M_EXT` | **零拷贝原型**；首部连续性决定拉取开销 |
| 3 | 接口层 | `ifnet`、`ifaddr`、`if_attach` | 网卡抽象；多队列/多 IP 的源头 |
| 4 | 以太网 | `ether_input`、`ether_output` | L2 分用点；时间戳打点位置 |
| 5 | SLIP/环回 | `slinput`、`loif` | 环回路径短，理解最小协议栈 |
| 6 | IP 编址 | `sockaddr_in`、`in_ifaddr`、`in_control` | 地址与接口绑定 |
| 7 | 域和协议 | `domain`、`protosw`、`ip_init` | 协议分用注册；内核可扩展点 |
| 8 | IP | `ipintr`、`ip_forward`、`ip_output`、`in_cksum` | **收发热路径**；校验和与首部处理开销 |
| 9 | IP 选项 | `ip_dooptions` | 选项 = 慢路径，HFT 应避 |
| 10 | 分片重组 | `ip_reass`、`ip_slowtimo` | **分片 = 延迟 + 丢包放大**，必避 |
| 11 | ICMP | `icmp_input`、`icmp_error` | 差错路径；PMTUD 依赖 |
| 12 | IP 多播 | `in_multi`、`ether_multi`、`ip_setmoptions` | **交易所行情组播**核心 |
| 13 | IGMP | `igmp_joingroup`、`igmp_input` | 组播成员维护 |
| 14 | 多播选路 | `mrouted`、虚拟接口 | 组播跨网段 |
| 15 | 插口层 | `socket`、`sosetopt` | 系统调用 → 协议层的边界 |
| 16 | 插口 I/O | `soreceive`、`sosend` | 用户缓冲区 ↔ mbuf 拷贝点；**延迟来源** |
| 17 | 插口选项 | `sosetopt`、`sogetopt` | `TCP_NODELAY` 等下沉路径 |
| 18 | Radix 路由 | radix tree、`rn_lookup` | **LPM 查找**；路由缓存思想 |
| 19 | 选路请求 | `rtrequest`、`RTM_ADD` | 路由表维护 |
| 20 | 选路插口 | `route`/`routed` 接口 | 用户态路由守护进程 |
| 21 | ARP | `arpresolve`、`llinfo_arp` | 邻居解析；首包延迟 |
| 22 | 协议控制块 | `inpcb`、`tcpcb`、`pcblookup` | 连接查找热路径 |
| 23 | UDP | `udp_input`、`udp_output` | **行情主流封装**；最薄传输层 |
| 24 | TCP | `tcpcb`、状态机 | 订单 TCP 的状态容器 |
| 25 | TCP 定时器 | `tcp_fasttimo`/`slowtimo`、`t_timer` | **RTO/保活/延迟 ACK 抖动源** |
| 26 | TCP 输出 | `tcp_output`、`tcp_template` | 发送路径；Nagle/窗口/时间戳 |
| 27 | TCP 函数 | `tcp_close`、`tcp_mss`、`tcp_reass` | 连接收尾与 MSS |
| 28 | TCP 输入 | `tcp_input`、首部预测、慢路径 | **收包热路径**；预测命中率影响延迟 |
| 29 | TCP 输入（续） | FIN/ACK/RST、RTT 采样 | 状态迁移；RTT 样本质量 |
| 30 | TCP 用户需求 | `tcp_usrreq`、`PRU_xxx` | 插口层到 TCP 的控制面 |
| 31 | BPF | BPF 过滤器、`bpf_tap`、缓冲 | **抓包/过滤源头**，接 `11.5` 与 eBPF |

## 五条必记

1. **mbuf = BSD 的 sk_buff**：128 字节小 mbuf + 2KB 簇，首部要连续 → `m_pullup`。
2. **`ipintr` 是输入总闸**：软中断级 `splnet` 上跑，决定后续所有协议输入。
3. **`splnet` 中断级**：BSD 用中断级屏蔽做同步；Linux 后来用 softirq/NAPI + 锁。
4. **TCP 慢路径**：首部预测（header prediction）命中就走快路径，未命中进 `tcp_input` 全解析。
5. **BPF 是 tcpdump 的后端**：过滤在内核做，减少拷贝到用户态——和 eBPF/XDP 一脉相承。

## HFT 精读顺序

`2 → 8 → 22 → 23 → 25 → 26 → 28 → 29 → 31` （内存 → IP → 连接查找 → UDP → 定时器 → 输出 → 输入 → BPF）
组播另线：`12 → 13 → 14`。路由另线：`18 → 19 → 20 → 21`。
