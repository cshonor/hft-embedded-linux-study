# 第 32 章：Raw IP —— 原始 IP（原始套接字）

> 按书节速记：[32.1 引言](32.1-introduction.md) · [32.2 代码介绍](32.2-code-introduction.md) · [32.3 raw IP protosw](32.3-raw-ip-protosw.md) · [32.4 rip_init](32.4-rip-init.md) · [32.5 rip_input](32.5-rip-input.md) · [32.6 rip_output](32.6-rip-output.md) · [32.7 rip_usrreq](32.7-rip-usrreq.md) · [32.8 rip_ctloutput](32.8-rip-ctloutput.md) · [32.9 小结](32.9-summary.md) · [QUICKREF §32](../QUICKREF.md)

> 《TCP/IP 详解》卷2（Wright & Stevens, 1995）· 4.4BSD-Lite / Net/3 实现笔记
> 源码：`netinet/raw_ip.c`、`netinet/in_pcb.h`

## 本章讲什么

**raw IP（SOCK_RAW + IPPROTO_RAW）是"直达 IP 层"的通道**：应用绕过 TCP/UDP 直接收发 IP 包——ping、traceroute、OSPF、自定义协议都靠它。raw IP 是内核网络栈的"逃生舱"：TCP/UDP/ICMP 之外的东西，都从这里进出。

关键认识：
- 收：`rip_input` 按（协议、本机、对端）把包分发给**所有**匹配的 raw socket（各自拿副本）。
- 发：`rip_output` 填 IP 首部，或 `IP_HDRINCL` 让应用自己造。
- 结构：`rawinpcb` 链（用 **inpcb** 不是简化的 rawcb——要按四元组匹配监听者）。
- 权限：要 root（能伪造任意协议包）。

---

## 和邻章的关系

| 章 | 关系 |
|----|------|
| ch7（域和协议） | raw IP 在 inetsw 里注册（SOCK_RAW） |
| ch11（ICMP） | ICMP 复用 rip_*（rip_output/rip_usrreq）——raw IP 是"母体" |
| ch20（选路插口） | 选路用 rawcb，raw IP 用 inpcb——别混 |
| ch22（PCB） | rip_input 的分发靠 inpcb 匹配 |

---

## 编号说明

本章按官方 32.1–32.9 编号（本章是官方第 32 章，此前仓里缺，本次补齐）。
