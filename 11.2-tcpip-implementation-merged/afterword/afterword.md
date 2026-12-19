# 结束语

> 《TCP/IP 详解 卷2：实现》· 读完之后

## 本书留下的三件事

### 1. 协议图背后的工程选择

卷一告诉你"包长什么样、协议怎么握手"；卷二告诉你**"为什么代码这么写"**：

- mbuf 的 128 字节是内存与链长的折中；
- `m_pullup` 的拷贝是"读首部必须连续"的代价；
- 插口层的 sockbuf 是用户态与内核之间的缓冲边界；
- TCP 首部预测是"常见情况走快路"的经典优化。

这些选择今天仍在现代内核里回响。

### 2. BSD → Linux → 用户态旁路的演进线

```text
4.4BSD (Net/3)          Linux 内核              用户态旁路
mbuf          ──►       sk_buff / page_pool ──►  rte_mbuf / UMEM
ipintr/splnet ──►       softirq / NAPI     ──►  轮询队列（无中断）
socket/soreceive ──►    同构插口层          ──►  DPDK/AF_XDP 绕过
BPF           ──►       eBPF / XDP         ──►  内核内过滤 + 零拷贝
```

理解卷二，就理解了这条线的**起点**——后面所有"优化"都是在回答本书提出的老问题：怎么少拷贝、怎么少中断、怎么让热路径更快。

### 3. HFT 视角的落点

| 本书概念 | HFT 里的对应关注 |
|----------|------------------|
| mbuf 簇共享 | 零拷贝、cache line 对齐、NUMA |
| `splnet` 中断级 | 软中断/NAPI 的调度延迟与抖动 |
| TCP 定时器粒度 | 重传/保活导致的尾延迟 |
| 首部预测 | 快路径命中率决定 P99 |
| BPF 内核过滤 | 抓包不打断热路径、AF_XDP 前置知识 |

## 接下来读什么

1. **Linux 对照**：[12-kernel-networking](../../12-kernel-networking/)（Rosen）— 同一机制在 Linux 怎么实现。
2. **现代网络**：[12.5-modern-networking](../../12.5-modern-networking/) — XDP/eBPF/io_uring 怎么绕过这些老问题。
3. **用户态高速网络**：[13-dpdk](../../13-dpdk/) — 完全绕开内核协议栈。
4. **HFT 工程**：[14-hft-engineering](../../14-hft-engineering/) — 把网络延迟优化放进交易系统全局。
5. **抓包实战**：[11.5-wireshark-packet-analysis](../../11.5-wireshark-packet-analysis/) — 用 BPF 后裔 tcpdump 验证协议理解。

## 读完自检

- 能否画出"网卡 → `ether_input` → `ipintr` → `udp_input`/`tcp_input` → `soreceive` → 应用"的完整路径？
- 能否说清一次 `m_pullup` 为什么产生拷贝、哪些场景会触发？
- 能否解释 TCP 首部预测命中与未命中的延迟差别？
- 能否把 `mbuf`/`ifnet`/`inpcb`/`tcpcb` 一一映射到 Linux 的 `sk_buff`/`net_device`/`sock`/`tcp_sock`？

答不上来的，回 [QUICKREF.md](../QUICKREF.md) 定位章节，再精读对应 `study.md`。

---

- 返回：[README.md](../README.md) · [OUTLINE.md](../OUTLINE.md) · [QUICKREF.md](../QUICKREF.md)
