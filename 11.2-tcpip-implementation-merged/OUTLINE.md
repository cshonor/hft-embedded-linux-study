# Outline · TCP/IP Illustrated Vol.2: The Implementation

> Wright & Stevens · 1995 · **4.4BSD-Lite (Net/3)** · 全书 **32 章 + 3 附录 + 结束语**

## 目录结构（与仓库文件夹对齐）

```
11.2-tcpip-implementation/
├── chapter01-overview/            … chapter32-raw-ip/   （各章 study.md + 平铺 N.M-*.md）
├── appendix-A-answers/            appendix-A.md
├── appendix-B-source/             appendix-B.md
├── appendix-C-rfc1122/            appendix-C.md
├── afterword/                     afterword.md
├── QUICKREF.md · OUTLINE.md · VERSIONS.md
```

## 官方 32 章目录

| 章 | 标题 | 主题 | 笔记 |
|----|------|------|------|
| 1 | 概述 | 网络实现全景、mbuf 输入输出、中断级别 | [ch01](chapter01-overview/study.md) |
| 2 | mbuf：存储器缓存 | 内核内存链、簇、引用计数、m_pullup | [ch02](chapter02-mbuf/study.md) |
| 3 | 接口层 | ifnet / ifaddr / sockaddr，初始化 | [ch03](chapter03-interface-layer/study.md) |
| 4 | 接口：以太网 | ether_input / ether_output、ioctl | [ch04](chapter04-ethernet-interface/study.md) |
| 5 | 接口：SLIP 和环回 | 线路规程、环回接口 | [ch05](chapter05-slip-loopback/study.md) |
| 6 | IP 编址 | sockaddr_in、in_ifaddr、地址指派 | [ch06](chapter06-ip-addressing/study.md) |
| 7 | 域和协议 | domain / protosw、分用、ip_init | [ch07](chapter07-domains-protocols/study.md) |
| 8 | IP：网际协议 | ipintr / ip_forward / ip_output / in_cksum | [ch08](chapter08-ip-protocol/study.md) |
| 9 | IP 选项处理 | ip_dooptions、记录路由、时间戳 | [ch09](chapter09-ip-options/study.md) |
| 10 | IP 的分片与重装 | ip_reass、ip_slowtimo | [ch10](chapter10-ip-fragment-reassembly/study.md) |
| 11 | ICMP | icmp_input / icmp_error / icmp_send | [ch11](chapter11-icmp/study.md) |
| 12 | IP 多播 | ether_multi、in_multi、igmp 选项 | [ch12](chapter12-ip-multicast/study.md) |
| 13 | IGMP | igmp_joingroup、成员查询/报告 | [ch13](chapter13-igmp/study.md) |
| 14 | IP 多播选路 | mrouted、虚拟接口、多播转发表 | [ch14](chapter14-multicast-routing/study.md) |
| 15 | 插口层 | socket 系统调用、插口层与协议层边界 | [ch15](chapter15-socket-layer/study.md) |
| 16 | 插口 I/O | soreceive / sosend、缓存与阻塞 | [ch16](chapter16-socket-io/study.md) |
| 17 | 插口选项 | setsockopt/getsockopt 下沉路径 | [ch17](chapter17-socket-options/study.md) |
| 18 | Radix 树路由表 | radix 查找、LPM、掩码编码 | [ch18](chapter18-radix-tree-routing/study.md) |
| 19 | 选路请求和选路消息 | rtrequest、RTM_xxx 消息 | [ch19](chapter19-routing-requests-messages/study.md) |
| 20 | 选路插口 | routed/route 守护进程接口 | [ch20](chapter20-routing-socket/study.md) |
| 21 | ARP | arpinput / arpresolve、_llinfo | [ch21](chapter21-arp/study.md) |
| 22 | 协议控制块 | inpcb / tcpcb，PCB 查找 | [ch22](chapter22-protocol-control-block/study.md) |
| 23 | UDP | udp_input / udp_output、校验和 | [ch23](chapter23-udp/study.md) |
| 24 | TCP：传输控制协议 | tcpcb 结构、状态机 | [ch24](chapter24-tcp/study.md) |
| 25 | TCP 定时器 | tcp_slowtimo / tcp_fasttimo、RTO | [ch25](chapter25-tcp-timers/study.md) |
| 26 | TCP 输出 | tcp_output、选项、窗口/时间戳 | [ch26](chapter26-tcp-output/study.md) |
| 27 | TCP 的函数 | tcp_close、tcp_mss、tcp_reass | [ch27](chapter27-tcp-functions/study.md) |
| 28 | TCP 的输入 | tcp_input、首部预测、慢路径 | [ch28](chapter28-tcp-input/study.md) |
| 29 | TCP 的输入（续） | FIN/ACK/RST 处理、RTT 采样 | [ch29](chapter29-tcp-input-cont/study.md) |
| 30 | TCP 的用户需求 | PRU_xxx 请求、tcp_usrreq | [ch30](chapter30-tcp-user-requests/study.md) |
| 31 | BPF：BSD 分组过滤程序 | BPF 过滤器、缓冲、tap | [ch31](chapter31-bpf/study.md) |
| 32 | Raw IP | rip_input/rip_output、IP_HDRINCL | [ch32](chapter32-raw-ip/study.md) |

## 附录与结束语

| 项 | 笔记 |
|----|------|
| 附录 A 部分习题的解答 | [appendix-A](appendix-A-answers/appendix-A.md) |
| 附录 B 源代码的获取 | [appendix-B](appendix-B-source/appendix-B.md) |
| 附录 C RFC 1122 的有关内容 | [appendix-C](appendix-C-rfc1122/appendix-C.md) |
| 结束语 | [afterword](afterword/afterword.md) |

## 与卷一 / 内核网络对照

| 卷二（BSD 实现） | 卷一（协议） | 12-kernel-networking（Linux） |
|------------------|--------------|-------------------------------|
| ch2 mbuf | — | sk_buff / page_pool |
| ch3–5 ifnet | ch3 链路层 | net_device |
| ch8 ipintr/ip_output | ch5 IP | ip_rcv / ip_output |
| ch10 ip_reass | ch5 分片 | ip_frag_reasm |
| ch18 radix 路由 | ch17 选路 | fib_trie / FIB |
| ch21 arp | ch4 ARP | neigh_table |
| ch23–30 TCP | ch12–17 TCP | tcp_v4_rcv / tcp_write_xmit |

**一页速览**：[QUICKREF.md](./QUICKREF.md) · 版本辨析：[VERSIONS.md](./VERSIONS.md)
