# TCP/IP Illustrated, Vol.2 — The Implementation

> **《TCP/IP 详解 卷2：实现》** · Gary R. Wright & W. Richard Stevens · 1995 · **31 章 + 3 附录**
> 源码基线：**4.4BSD-Lite（Net/3）** · 约 15,000 行 C 代码 / 500 幅图
> 中文版：机械工业出版社（陆雪莹、蒋慧译，2004；2019 重印）

## 这本书在仓库里的位置

| 层 | 模块 | 回答的问题 |
|----|------|-----------|
| **协议是什么** | [11-tcpip-protocols](../11-tcpip-protocols/)（卷一） | 线上字节长什么样、协议怎么交互 |
| **协议怎么实现** | **本模块（卷二）** | BSD 内核里**哪个函数、哪个结构、哪条路径** |
| Linux 内核实现 | [12-kernel-networking](../12-kernel-networking/)（Rosen） | 同一件事在 Linux 里怎么做 |
| 用户态怎么调 | [03.5-unix-network-api](../03.5-unix-network-api/)（UNP） | Socket API 语义 |
| 用户态怎么旁路 | [13-dpdk](../13-dpdk/) · [12.5-modern-networking](../12.5-modern-networking/) | 绕过内核如何拿包 |

卷二 = **「从卷一的协议图，走到真实内核代码」的桥**。HFT 关注点：零拷贝的原型（mbuf 簇）、协议首部的内存布局（决定 cache line）、TCP 定时器与输入路径（决定延迟抖动）、BPF（抓包与过滤的源头）。

## 目录

- [OUTLINE.md](./OUTLINE.md) — 31 章目录与文件夹映射
- [QUICKREF.md](./QUICKREF.md) — 每章核心函数 + HFT 关联一页速览
- [VERSIONS.md](./VERSIONS.md) — 版本辨析 + 4.4BSD → Linux 结构对照
- 各章 `chapterNN-*/study.md` — 章级精读；平铺 `N.M-*.md` — 节级笔记

## 三条主线（建议精读顺序）

1. **内存与收发骨架**：`ch1 → ch2 mbuf → ch3 接口层 → ch8 IP 输入/输出`
2. **传输层热路径**：`ch22 PCB → ch23 UDP → ch24 TCP → ch25 定时器 → ch26 输出 → ch28/29 输入 → ch30 用户需求`
3. **HFT 相关专题**：`ch10 分片重组 → ch12 多播 → ch18 Radix 路由 → ch31 BPF`

## 阅读前提

需要卷一基础（IP/TCP/UDP 首部、握手、窗口、ICMP）。仓库内先读 [卷一 QUICKREF](../11-tcpip-protocols/QUICKREF.md)。

> 说明：本模块是**学习笔记**，用自述方式复述实现机制与关键函数，不复制原书代码与图。函数名/结构名按 4.4BSD-Lite（Net/3）原样保留，便于对照源码。
