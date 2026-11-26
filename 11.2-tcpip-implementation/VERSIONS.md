# 版本辨析与 BSD → Linux 结构对照

## 一、卷二版本：只有一本，别和卷一搞混

| 项 | 卷一（协议） | 卷二（实现，本模块） |
|----|--------------|---------------------|
| 英文 | TCP/IP Illustrated Vol.1 | TCP/IP Illustrated Vol.2: The Implementation |
| 作者 | Stevens（第 1 版 1994，30 章）/ Fall（第 2 版 2016，18 章） | **Wright & Stevens，1995，31 章** |
| 仓库模块 | `11-tcpip-protocols`（第 2 版 18 章） | `11.2-tcpip-implementation`（31 章） |
| 中文版 | 机工 2016（第 2 版） | 机工 2004 陆雪莹/蒋慧译，2019 重印；英文影印人邮 2010 |
| 源码基线 | 无（讲协议） | **4.4BSD-Lite = Net/3** |

**关键点**：卷二**没有"第 2 版"**，全书 31 章。它的姊妹篇是卷一**第 1 版**（1994，30 章）——卷二按第 1 版的章节顺序展开实现；仓库里 `11-tcpip-protocols` 收的是第 2 版（18 章），章节号对不上是正常的，按 [OUTLINE](./OUTLINE.md) 的对照表走。

## 二、4.4BSD-Lite（Net/3）是什么

- 伯克利代码 1982 年 4.1cBSD 起，1983 年 4.2BSD 首次大规模发布 TCP/IP + Socket。
- **4.4BSD-Lite（1994）**：去掉受 AT&T 许可限制代码的版本，Net/3 是其网络子系统代号。
- 影响：FreeBSD / NetBSD / OpenBSD / **macOS Darwin（XNU 的 BSD 半边）** / SunOS 4.x / SVR4 / AIX 3.2 的网络代码起点。
- 仓库价值：你在 macOS（a0000，Darwin）上 `socket`/`setsockopt` 的语义，源头就在本书描述的 BSD 插口层；现代 macOS 的 `mbuf` 后裔仍在 XNU 里。

## 三、BSD 结构 ↔ Linux 结构（HFT 速查）

| 卷二 4.4BSD | 作用 | Linux 对应 | 备注 |
|-------------|------|-----------|------|
| `mbuf` / `mbuf cluster` | 内核分组内存 | `sk_buff` / `skb_shared_info` / page_pool | BSD 用 128B mbuf + 2KB 簇；Linux 用 skb 线性区 + frag 页 |
| `ifnet` | 网络接口对象 | `net_device` | 收发函数指针：`if_output` ↔ `ndo_start_xmit` |
| `ifaddr` / `sockaddr` | 接口地址 | `in_device` / `sockaddr` | 通用地址抽象两侧同名 |
| `domain` / `protosw` | 协议族 / 协议开关表 | `net_proto_family` / `inet_protosw` | 都用于协议分用注册 |
| `ipintr` | IP 输入（软中断上下文） | `ip_rcv` / NAPI poll | BSD 用 `splnet` 中断级；Linux 用软中断 + NAPI |
| `ip_output` | IP 输出 | `ip_output` / `ip_finish_output` | 两侧函数名巧合同名 |
| `ip_reass` / `ip_slowtimo` | 分片重组 | `ip_frag_reasm` / `inet_frag` | 超时链表思路一致 |
| `inpcb` | Internet 协议控制块 | `struct sock` + `inet_sock` | 存本地/远端地址端口 |
| `tcpcb` | TCP 控制块 | `tcp_sock` | 序号/窗口/定时器状态 |
| `soreceive` / `sosend` | 插口层收发 | `sock_recvmsg` / `sock_sendmsg` | 用户态到协议的桥 |
| radix tree（路由） | 路由表 LPM | `fib_trie`（旧）/ `rhashtable`（新） | BSD radix 是经典 LPM 实现 |
| `arp` / `_llinfo` | ARP 缓存 | `neigh_table` / `neighbour` | 地址解析结果缓存 |
| BPF | 分组过滤 | `AF_PACKET` + classic BPF → eBPF | 抓包（`tcpdump`）同源 |

## 四、读法建议（HFT 视角）

1. **别逐行抠 15,000 行 C**：抓「数据结构 + 关键函数 + 调用路径」三件，其余查表。
2. **热路径优先**：`ch2 mbuf`、`ch8 IP`、`ch23–30 TCP`、`ch31 BPF` 精读；`ch5 SLIP`、`ch9 IP 选项` 可略读（现代 HFT 很少直接用）。
3. **和 Linux 对照读**：每读一个 BSD 函数，去 [12-kernel-networking](../12-kernel-networking/) 找 Linux 对应，理解「哪些是协议必然、哪些是实现的时代局限」。
4. **延迟视角**：BSD 的 `splnet` 中断级 ↔ Linux 的 softirq/NAPI，是理解「包处理在哪个上下文、会不会被抢占、抖动从哪来」的历史起点。
