# 第 16 章 远程调试（书 p284–287）

> 📖 主书《高效 C/C++ 调试》· 严琦（Michael Yan）、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717
> **章导航**：← [第 15 章](../15-coroutines/README.md) · [book/ 索引](../README.md) · [第 17 章](../17-containers/README.md) →
> **读/跳**：🟡 选读 · 了解机制与工具边界即可，遇到对应症状再回来细看。 · 对应按症状层：[symptom/chapter-01-methodology](../../symptom/chapter-01-methodology/)
> **本章规模**：3 个二级小节 → 3 篇笔记；0 个三级小节收进所属篇内 `###`。

---

## 这一章要解决什么

本机调试是「人就在机器旁边」：gdb 直接 `ptrace` 那个进程，读寄存器、改内存、下断点。

**远程调试是「人在 Mac，程序跑在板子上」**：中间只拉一根网线。板子上跑一个很小的代理 `gdbserver`，它**不做符号解析**，只负责「收到命令 → 读写目标进程的内存/寄存器/单步 → 把结果发回去」。真正懂 ELF、懂 DWARF、知道 `main` 在哪一行的，还是你 Mac 上那个 gdb。

> 生活类比：gdb 是维修工程师（懂图纸），gdbserver 是现场学徒（只负责按指令拧螺丝、把读数报回来）。图纸不用寄到现场，工程师手里那份就行 —— 但**必须是同一版图纸**。

书只有 4 页，其中 `16.1 GDB 远程调试` 两页给的是概念流程，`16.2 Visual Studio 远程调试` 是 Windows 路线（本模块直接跳过）。真正上板会踩的坑，书里没写，见下面要点与代码自测。

---

🟡 选读但对本仓库最实用的一章：16.1 GDB 远程调试只有 2 页概念，真机上的架构匹配、sysroot、ptrace 权限坑要自己补。

## 官方小节清单（逐字核自清华社目录）

| 小节 | 官方标题 | 页 | 用大白话说是什么 | 笔记 |
|------|----------|-----|------------------|------|
| 16.1 | GDB远程调试 | 285 | gdbserver + `target remote` 的分工与流程 | [16.1 篇](./16.1-GDB远程调试.md) |
| 16.2 | Visual Studio远程调试 | 286 | Windows / VS 路线（本模块跳过） | [16.2 篇](./16.2-Visual-Studio远程调试.md) |
| 16.3 | 本章小结 | 287 | —— | [16.3 篇](./16.3-本章小结.md) |

> **本层规范**：一个官方二级小节 = 一篇独立笔记；三级小节（`X.Y.Z`）不单开文件，作为所属篇内 `###`；本章「小结 / 实战故事」也照常单开一篇。
> **诚实边界**：小节号与页码来自官方目录，笔记内容是「这一节在解决什么问题」的导读，**不是原书正文复述**；书里的案例、命令输出、截图请看纸书。

## 自查清单（读完本章能回答什么）

1. gdbserver 和 target remote 分别跑在哪一侧？
2. 为什么 aarch64 目标必须用 gdb-multiarch？
3. sysroot 解决什么问题？
4. 生产交易进程为什么禁止 attach？

## 和 `symptom/` 已有笔记怎么对上

| 想深入 | 去哪篇 |
|--------|--------|
| 编译 → 调试信息 → gdb 全链路（先补齐地基） | [1.5 从编译到调试全流程](../../symptom/chapter-01-methodology/notes/05-build-to-debug-pipeline.md) · [书 Ch1](../01-debug-symbols/README.md) |
| 零起点：先能编译运行再看调试器 | [1.0 学前 30 分钟](../../symptom/chapter-01-methodology/notes/00-gcc-first-steps.md) |
| `ptrace` / attach 权限与容器里为什么连不上 | [5.4 attach 运行中进程](../../symptom/chapter-05-behavior/notes/04-attach-running-process.md) |
| 断点的底层机制（`int3` / `ptrace`） | [书 Ch1 `1.4.6 断点不工作`](../01-debug-symbols/1.4-技巧和注意事项.md) |
| 调试信息与固件 / build-id | [4.4 ELF 与 DWARF](../../../01.7-platform-toolchain/04-linux-gnu/4.4-ELF与DWARF.md) |
| **Pi 5 / AArch64 上板实测命令** | [4.3 实测 gdb](../../../01.7-platform-toolchain/04-linux-gnu/4.3-实测gdb.md) |
| 内核侧远程调试（KGDB） | [05.6 Ch11 kgdb](../../../05.6-kernel-debugging/chapter-11-kgdb/) |
| 同机替代方案（ssh 到板上直接跑 gdb） | [2.1 gdb 入门与调试信息](../../symptom/chapter-02-crash/notes/01-gdb-intro-build.md) |

---

## 书里没讲、本模块补了什么

| 缺口 | 补位 |
|------|------|
| **`gdb-multiarch` / 架构匹配** | 书 `16.1` 只给流程；本模块点明 x86 gdb 连 aarch64 会寄存器解错 |
| **`sysroot` / `solib-search-path`** | 断不进 libc 的根因与配置，书未展开 |
| **Pi 5 真实平台参数** | hostname / IP / AArch64 / NOPASSWD sudo，见 [4.3 实测 gdb](../../../01.7-platform-toolchain/04-linux-gnu/4.3-实测gdb.md) |
| **`ptrace` 权限 / seccomp / Yama** | [5.4 attach 篇](../../symptom/chapter-05-behavior/notes/04-attach-running-process.md) 与 [Ch17](../17-containers/README.md) |
| **`continue` 语义、静态链接规避** | 上板实操经验，书 2 页装不下 |
| **与 KGDB 的边界** | [05.6 Ch11](../../../05.6-kernel-debugging/chapter-11-kgdb/) |

---

## HFT / 嵌入式关联（章级）

- **嵌入式板端**：Pi 5 有网络、有 NOPASSWD sudo，是本仓库 eBPF / 用户态调试的实战平台；`gdbserver` 是「板子不方便装整套 gdb + 源码」时的标准解法。注意 Pi 5 内核 `DEBUG_INFO_NONE=y` 缺 BTF 影响的是 **CO-RE / eBPF**，不影响用户态 gdbserver。
- **量产设备**：现场没网、没串口暴露，远程调试基本用不上，回到 [Ch13 崩溃发送机制](../13-crash-reporting/README.md) 的「寄回现场报告」。
- **HFT 生产进程**：**禁止**对交易主进程做 ptrace / attach —— 每次断点都会让线程停顿，风控与行情线程超时就是事故。远程调试只在回放 / 测试环境使用；生产靠 [Ch18 日志与监控](../18-avoid-debugging/README.md) 与旁路可观测（[06.7](../../../06.7-bpf-observability/)）。
- **交叉工具链口径**：本仓库在 Mac 上坚持 clang + ld.lld，不装 GNU 交叉工具链；`gdb-multiarch` 属调试器而非编译器，与那条约束不冲突。

---

## 本章可运行实验（本轮未实跑，需在 Linux / Pi 5 上验证）



> 各小节篇里的「代码自测」是**概念自测题**；上面这份可运行 C 实验是**章级共享**的，避免同一份代码在每篇里重复。

## 衔接

下一章 [Ch17 容器世界](../17-containers/README.md) 是 ⚪ 跳读，但和仓库里的评测 / Docker 主线意外相关；赶时间直接去 [Ch18 尽量不要调试程序](../18-avoid-debugging/README.md) 收官，那一章是全书的落点，也回扣本模块 Ch1 方法论。

---

## 章级 Q&amp;A

<details>
<summary>本章剩余 Q&amp;A（未归入具体小节）</summary>

**Q2：连上了，但断点打不进 `libc` / 共享库，怎么办？**
host 端 gdb 找不到目标板的库文件。用 `set sysroot` 指向 Pi 的 rootfs 副本，或 `set solib-search-path` 指到对应目录；`info sharedlibrary` 能看到哪些库成功加载了符号。想彻底绕开就 `-static` 静态链接。

**Q3：gdbserver 和 KGDB 有什么区别？**
gdbserver = **用户态**远程调试，走 TCP / RSP，调的是某个进程；KGDB = **内核态**调试，通常走串口（或以太网），调的是整个内核，需要两台机器 + 内核配置 `CONFIG_KGDB`。本模块 [05.6 Ch11 kgdb](../../../05.6-kernel-debugging/chapter-11-kgdb/) 讲后者，别混用。

</details>

- [book/ 全书索引与两遍法](../README.md) · [两层导航与双向映射](../../BOOK-MAP.md) · [按症状查](../../symptom/)
