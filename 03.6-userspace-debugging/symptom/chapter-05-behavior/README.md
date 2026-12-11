# Ch5 行为类：系统调用与库调用追踪

> 🔴 精读 · 程序「卡住」或「调了不该调的」怎么办

**这一章解决什么症状**：进程卡住不动、打开的文件不对、绑定的端口不对、热路径里有多余的系统调用——「程序到底让内核和库做了什么」这一类行为问题。行为类问题不需要改代码、不需要符号，strace/ltrace 直接看「运行全程的调用流」。

本章四个工具：strace（5.1–5.2）追踪**系统调用**，ltrace（5.3）追踪**库函数调用**，attach（5.4）追踪**已经在跑的进程**。

---

## 📖 对应主书章节

> 主书《高效 C/C++ 调试》（严琦、卢宪廷 · 清华社 2024）。章节号/页码逐字核自[官方目录](https://www.tup.tsinghua.edu.cn/booksCenter/bookcatalog?id=10204101)；全局 18 章映射见 [BOOK-MAP](../../BOOK-MAP.md)。

| 书章 | 书里给什么 | 本模块怎么接 |
|------|------------|--------------|
| **Ch12.1** strace · p247 | `12.1.1` 常用功能、`12.1.2` 常用附加选项（约 2 页） | [5.1 strace 入门](notes/01-strace-basics.md)、[5.2 strace 实战分析](notes/02-strace-practical-analysis.md)（`-c` 统计 / `-f` 子进程 / `-p` attach） |
| **Ch12.2** 实战故事 7：僵尸进程 · p248 | 遇到难题 → 揭示 bug 的真相 | 5.2 的 `-f` 子进程追踪；配合 [03 TLPI Ch26 监控子进程](../../../03-linux-userspace-api/chapter-26-monitoring-child-processes/README.md) |
| **Ch6.3.5 / 6.3.7** 拦截 / 预先加载代理函数 · p158 | 进程映射表里的拦截与 `LD_PRELOAD` 代理 | [5.3 ltrace 库调用追踪](notes/03-ltrace-library-calls.md)（PLT/GOT 拦截原理） |

> **读法**：书 strace 只有约 2 页，**Ch5 五篇是它的系统化展开**；书没有 ltrace、没有 attach 运行中进程的专节。

> **本模块额外补的**：[5.4 attach 运行中进程](notes/04-attach-running-process.md)（gdb `-p` / `ptrace` 权限 / fork 跟随）；`5.0′` 零起点三段式读法（卡住行识别）；3 份可跑 demo（`write` 三种缓冲模式、`open`/`read` 的 errno 与返回值、`read` 三种返回语义）—— 在容器里跑不了 strace，但**输出的语义可以实测**。

---

## 小节索引

| 小节 | 笔记文件 |
|------|----------|
| 🟢 5.0′ 第一次 strace 实战（零起点：三段式读法 + 卡住行识别） | [00-first-strace-trace.md](notes/00-first-strace-trace.md) |
| 5.1 strace 入门（基本用法 / 输出格式 / 参数与 errno 解读） | `notes/01-strace-basics.md` |
| 5.2 strace 实战分析（-c 统计 / -f 子进程 / -p attach / 阻塞与多余 syscall 定位） | `notes/02-strace-practical-analysis.md` |
| 5.3 ltrace 库调用追踪（与 strace 对比 / malloc-free 追踪） | `notes/03-ltrace-library-calls.md` |
| 5.4 attach 运行中进程（gdb -p / ptrace 权限 / fork 跟随） | `notes/04-attach-running-process.md` |

---

## 可跑的 demo（`code/`）

> ⚠️ **strace / ltrace 在本仓库的验证环境跑不了**（容器不给 `ptrace`），笔记里的 strace 输出是**手册格式示意**。但**输出的语义可以实测** —— 下面三份 demo 把 strace 的每一行翻译成程序自己能打印的事实（Compiler Explorer · gcc 13.3.0 实测）：

| 文件 | 演示什么 |
|------|----------|
| `code/c5_1_write_buffering.c` | **write 什么时候发生**：`nobuf`/`line`/`buf` 三种缓冲模式各跑一次，结尾 SIGFPE。`buf` 模式下 **stdout 完全为空** —— 缓冲区还没刷到内核进程就死了 |
| `code/c5_2_syscall_map.c` | **把 C 语句翻译成 strace 行**：自己打印每次 syscall 的返回值与 errno（`open`→fd 3、不存在→`-1 ENOENT(2)`、关闭的 fd→`-1 EBADF(9)`） |
| `code/c5_3_read_semantics.c` | **read 的三种返回值**：16 字节小缓冲逐轮读 stdin，打印 `=16 / =7（部分读）/ =0（EOF）` |

编译、运行与期望退出码见 [`code/README.md`](code/README.md)。

---

## HFT 关联

- **定位卡死**：行情/下单进程卡住，`strace -p` 看它停在 `recv`（等数据）还是 `futex`（等锁），一步区分「网络问题」和「死锁」；
- **发现多余 syscall**：热路径里本可避免的 `gettimeofday`/`read`/系统调用是延迟杀手，`strace -c` 一眼暴露；
- **审计调用链**：追踪 socket 建连、`send`/`recv` 时序，还原下单链路是否按预期走；
- **别把缓冲当没输出**：`printf` 后进程被信号杀死时输出会丢（见 `code/c5_1_write_buffering.c`），生产日志要关注刷盘时机，别让「最后几行日志」永远查不到。
