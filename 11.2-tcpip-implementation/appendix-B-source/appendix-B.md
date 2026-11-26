# 附录 B：源代码的获取

> 《TCP/IP 详解 卷2：实现》· 4.4BSD-Lite (Net/3)

## 原书附录讲什么

原书附录 B 说明如何获取书中分析的 4.4BSD-Lite（Net/3）网络源代码：通过 USENIX / Berkeley 的发行渠道，以及书末给出的获取方式。本仓库不复刻获取步骤，只记录**当前可用的源码入口**与**本地对照建议**。

## 现在去哪找 Net/3 源码

| 来源 | 说明 |
|------|------|
| FreeBSD 源码仓库 | `sys/net`、`sys/netinet` 保留了大量 Net/3 血统的文件与函数名 |
| NetBSD / OpenBSD 源码 | 更接近 4.4BSD-Lite 原貌，`sys/netinet` 可直接对照本书 |
| 4.4BSD-Lite 历史归档 | USENIX 与伯克利的历史发行（研究用途） |

**对照方法**：读本书某函数（如 `ipintr`、`tcp_input`）时，到上述源码的 `sys/netinet/` 下 grep 同名函数。NetBSD 的 `ip_input.c` 与本书 `ipintr` 一脉相承，命名差异小。

## 与仓库其他模块的源码对照

| 本书（BSD） | 仓库内 Linux 对照 |
|-------------|-------------------|
| `sys/netinet/ip_input.c` | [12-kernel-networking](../../12-kernel-networking/) 的 `ip_rcv` |
| `sys/netinet/tcp_input.c` | 同上 `tcp_v4_rcv` |
| `sys/netinet/udp_usrreq.c` | 同上 UDP 收包 |
| `sys/net/bpf.c` | [06.6-ebpf-foundation](../../06.6-ebpf-foundation/) |

## 本地实操（macOS / Pi 上可试）

```bash
# 在 Linux（Pi）内核源码里找同类函数，对照 BSD 原貌
grep -rn "ip_rcv\|tcp_v4_rcv" /usr/src/linux-source-*/net/ipv4/ 2>/dev/null | head

# macOS 上查看系统自带的 BSD 网络头文件（XNU 的 BSD 半边）
grep -rn "struct mbuf\|M_EXT" /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/net/ 2>/dev/null | head
```

> 说明：以上命令按常见安装路径写，**未在真机实跑**；路径随环境变化，找不到属正常。

## 衔接

- 上一附录：[appendix-A 习题解答](../appendix-A-answers/appendix-A.md)
- 下一附录：[appendix-C RFC 1122](../appendix-C-rfc1122/appendix-C.md)
- 版本对照：[VERSIONS.md](../VERSIONS.md)
