# 附录 C：RFC 1122 的有关内容

> 《TCP/IP 详解 卷2：实现》· 4.4BSD-Lite (Net/3)

## 本附录的作用

原书附录 C 摘录 RFC 1122（*Requirements for Internet Hosts — Communication Layers*, 1989）中与实现相关的要求，说明 Net/3 如何满足（或偏离）这些要求。RFC 1122 是"主机必须怎么做"的规范性文档，是卷一协议描述的标准化版本。

## 核心要求速查

| 主题 | RFC 1122 要求 | 本书对应章 |
|------|---------------|-----------|
| IP 层 | 必须实现 IP、ICMP；主机不转发（除非配置为路由器） | [ch08 IP](../chapter08-ip-protocol/study.md)、[ch11 ICMP](../chapter11-icmp/study.md) |
|  checksum | IP/ICMP/UDP/TCP 校验和必须实现（UDP 可选但有条件） | [ch08 in_cksum](../chapter08-ip-protocol/study.md)、[ch23 UDP](../chapter23-udp/study.md) |
| 分片 | 必须能重组；DF 与 PMTUD 行为 | [ch10 分片重组](../chapter10-ip-fragment-reassembly/study.md) |
| ICMP | 必须支持 echo、destination unreachable、redirect 处理 | [ch11 ICMP](../chapter11-icmp/study.md) |
| ARP | 必须实现地址解析与缓存 | [ch21 ARP](../chapter21-arp/study.md) |
| TCP | 必须实现重传、拥塞控制、慢启动；RTO 计算 | [ch25 定时器](../chapter25-tcp-timers/study.md)、[ch26 输出](../chapter26-tcp-output/study.md) |
| TCP 选项 | RFC 1122 时代早于 RFC 1323（窗口缩放/时间戳） | [ch26 时间戳](../chapter26-tcp-output/study.md) |
| 多播 | 主机层 Initially optional | [ch12 多播](../chapter12-ip-multicast/study.md) |

## 为什么 HFT 要知道 RFC 1122

- 它定义了"合规主机"的**最低行为集**——理解哪些是协议强制、哪些是实现选择。
- 比如 **UDP 校验和**：RFC 1122 说默认必须开（后来 RFC 2460 对 IPv6 强制），这解释了为什么实现里不能简单省掉。
- **Nagle 算法**与**延迟 ACK** 的交互，是 TCP 延迟问题的经典来源——规范允许，工程上按场景关掉（`TCP_NODELAY`）。

## 阅读建议

RFC 1122 原文很长，作为**查阅文档**而非通读。遇到某实现行为不清楚"为什么必须这样"时，回到对应 RFC 章节找规范性描述。在线版见 IETF RFC 编辑器（RFC 1122）。

## 衔接

- 上一附录：[appendix-B 源代码获取](../appendix-B-source/appendix-B.md)
- 下一节：[结束语](../afterword/afterword.md)
- 协议侧基础：[卷一 QUICKREF](../../11-tcpip-protocols/QUICKREF.md)
