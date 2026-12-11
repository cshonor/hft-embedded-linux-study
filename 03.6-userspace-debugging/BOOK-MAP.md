# BOOK-MAP · 两层导航（book/ 18 章 ↔ symptom/ 7 章）

> 本模块的主书是 **《高效 C/C++ 调试》**（严琦、卢宪廷，清华大学出版社 2024-01，ISBN 9787302649717，定价 99 元，正文 18 章 + 附录 A/B/C，目录止于 p309）。
> 章节号、标题、页码逐字核自[清华大学出版社官方目录页](https://www.tup.tsinghua.edu.cn/booksCenter/bookcatalog?id=10204101)；书目信息核自[官方图书详情页](https://www.tup.tsinghua.edu.cn/booksCenter/book_10204101.html)。
> **这份文件现在的作用**：`03.6` 已物理拆成 [`book/`](./book/)（按书 1–18 章的 18 章 / 84 篇逐小节笔记）与 [`symptom/`](./symptom/)（按症状的 7 章实战）两层。本文件给出**两层怎么选、18 章 ↔ 7 章双向映射、11 个实战故事归位、书里没覆盖而本模块补了什么**。

---

## 一、两个文件夹怎么分工、怎么选

书和「出 bug 时的思路」**不是同一根轴**，所以两层都留、都真写笔记：

| | [`book/`（按书读）](./book/) | [`symptom/`（按症状查）](./symptom/) |
|---|---|---|
| **组织方式** | 主书官方目录 **1–18 章**，顺序 | **症状 / 问题类型**：崩了 → 内存涨 → 时对时错 → 卡住 → 太慢 |
| **切入方式** | 「DWARF 是什么、堆元数据怎么读、优化后的汇编怎么看」 | 「程序崩了/慢了/卡了，我该上哪个工具」 |
| **规模** | **18 个章目录 / 84 篇逐小节笔记**（每章一篇章导航，每个官方二级小节一篇：新手铺垫 / 知识点 / 坑点 / 自测） | 7 章 37 篇深度笔记 + 7 套 `code/` 实验（18 个 C demo） |
| **读者预设** | 允许零基础：每篇有「先用人话说一遍」 | 7 篇 `0.x′` 零起点解剖课，其余默认会编译运行 |
| **什么时候用** | **新手系统性从头学**、拿着书找笔记、想搞懂「为什么」 | **程序出问题了**、想看真实输出、想跑 demo |

> **为什么不是只做一张映射表**：上一版只有映射、7 章目录不动，拿着书 Ch14「内存泄漏」找不到一篇独立可读的笔记。现在 `book/` 真按 1–18 章写，`symptom/` 用 `git mv` 整体搬进子目录、笔记与实验逻辑零改动，本文件从「映射表」升级为**两层导航**。

---

## 二、书的 18 章 → 两层落点（正向：拿着书找笔记）

| 书章 | 标题（官方） | 页 | `book/` 章导航 | `symptom/` 落点 | 读/跳 | 说明 |
|------|--------------|-----|------------------|-----------------|-------|------|
| 1 | 调试符号和调试器 | 1 | [ch01](./book/01-debug-symbols/README.md) | Ch2 `2.1`/`2.2`、Ch1 `1.5` | 🔴 精读 | DWARF、`-g`、调试器内部结构、「断点不工作」。`2.1` 补官方 `-g0..-g3` 四级口径与 `-g3` 宏实验 |
| 2 | 堆数据结构 | 29 | [ch02](./book/02-heap-structures/README.md) | Ch3 `3.1`/`3.2` | 🟡 选读 | ptmalloc / TCMalloc / 多个堆 / 堆元数据；底层补 [01-c-language 自实现 malloc](../01-c-language/) |
| 3 | 内存损坏 | 43 | [ch03](./book/03-memory-corruption/README.md) | Ch3 全章、Ch2 `2.6` | 🔴 精读 | 溢出/下溢、UAF、未初始化读、堆与栈损坏对比、实战故事 2/3 |
| 4 | C++ 对象布局 | 69 | [ch04](./book/04-object-layout/README.md) | 无（服务 [04-cpp](../04-cpp/)） | ⚪ 跳读 | 对齐/大小端/C++ 对象布局/搜索引用树 + 故事 4；纯 C 主线跳过 |
| 5 | 优化后的二进制 | 102 | [ch05](./book/05-optimized-binary/README.md) | Ch2 `2.3`/`2.7`、Ch6 `6.1` | 🔴 精读 | 调试版 vs 发行版、汇编、调用约定、`<optimized out>`；正对 2.7「Debug 过、Release 崩」 |
| 6 | 进程镜像 | 142 | [ch06](./book/06-process-image/README.md) | Ch2 `2.4`–`2.6`、Ch5 `5.3` | 🔴 精读 | ELF、加载器、`/proc/<pid>/maps`、PLT/GOT、`6.3.10` core 格式；补 `core_pattern` 与「调试段不占固件 Flash」 |
| 7 | 调试多线程程序 | 171 | [ch07](./book/07-multithreaded-debugging/README.md) | Ch4 全章 | 🔴 精读 | 竞争条件、死锁 + 故事 5；本模块补 TSan / Helgrind / rr |
| 8 | 更多调试方法 | 180 | [ch08](./book/08-more-debugging-methods/README.md) | Ch1 全章、Ch4 `4.2` | 🔴 精读 | 重现错误、分治法、保留调试历史、`8.4 rr`；本模块 Ch1 几乎整章对应 |
| 9 | 拓展调试器能力 | 193 | [ch09](./book/09-extending-gdb/README.md) | Ch2 `2.0`（能力边界） | 🟡 选读 | GDB Python 美化打印器 / 自定义命令 / `.gdbinit` |
| 10 | 内存调试工具 | 207 | [ch10](./book/10-memory-debug-tools/README.md) | Ch3 `3.2`、Ch7 `7.4` | 🔴 精读 | `MALLOC_CHECK_`、ASan、AccuTrak + 故事 6 |
| 11 | Core Analyzer | 236 | [ch11](./book/11-core-analyzer/README.md) | Ch2 `2.6`（gdb `x/` 同类思路） | 🟡 选读 | 水平/垂直搜索、内存模式分析、堆遍历；用 gdb 替代作者自研工具 |
| 12 | 更多调试工具 | 247 | [ch12](./book/12-more-debug-tools/README.md) | Ch5 全章、Ch6 全章 | 🔴 精读 | strace / Perf / eBPF + 故事 7/8/9；本模块 Ch5 / Ch6 是这两节的展开 |
| 13 | 崩溃发送机制 | 265 | [ch13](./book/13-crash-reporting/README.md) | Ch2 `2.4`（本地 core） | ⚪ 跳读 | 客户端 / 收集服务器 / 终端集成器；接口点是 `core_pattern` 管道 |
| 14 | 内存泄漏 | 269 | [ch14](./book/14-memory-leaks/README.md) | Ch3 `3.1`、Ch7 `7.4` | 🔴 精读 | RAII、分析、调试泄漏；补 LSan 与 valgrind 四类 lost |
| 15 | 协程 | 276 | [ch15](./book/15-coroutines/README.md) | 无（服务 [04-cpp](../04-cpp/)） | ⚪ 跳读 | C++20 协程、切分点、`promise_type`；纯 C 用状态机替代 |
| 16 | 远程调试 | 284 | [ch16](./book/16-remote-debugging/README.md) | Ch1 `1.0`、Pi 5 + gdbserver | 🟡 选读 | `16.1 GDB 远程调试` 正对树莓派 5 AArch64；`16.2 VS` 跳过 |
| 17 | 容器世界 | 288 | [ch17](./book/17-containers/README.md) | 无（转 [06.7](../06.7-bpf-observability/)） | ⚪ 跳读 | 容器隔离 + 故事 10/11；解释「容器里 strace 跑不了」的根因 |
| 18 | 尽量不要调试程序 | 295 | [ch18](./book/18-avoid-debugging/README.md) | Ch1 `1.1`/`1.3`/`1.4`、Ch3 盘前防线 | 🔴 精读 | 编译器提前发现、简短实验代码、日志与监控、编码实践；全书收官 |
| 附录 A | 调试混合语言 | 299 | —— | 无 | ⚪ | 备查 |
| 附录 B | 在 Windows/x86 环境下进行程序调试 | 301 | —— | [3.3 实测 lldb](../01.7-platform-toolchain/03-macos-xcode/3.3-实测lldb.md)（跨平台对照） | ⚪ | PE / Minidump，与 Linux ELF/core 对照 |
| 附录 C | 一个简单的 C++ coroutine 程序 | 309 | —— | 无 | ⚪ | 配套第 15 章 |

**统计**：🔴 精读 **10 章**（`1/3/5/6/7/8/10/12/14/18`）· 🟡 选读 **4 章**（`2/9/11/16`）· ⚪ 跳读 **4 章**（`4/13/15/17`）· 附录 A/B/C 全跳。合计 18 章。

---

## 三、书里 11 个「实战故事」→ 去哪篇笔记对照

书的实战故事分散在各章，`symptom/` 把它们按症状归位：

| # | 实战故事（书） | 书章·页 | 本模块对照 |
|---|----------------|---------|------------|
| 1 | 数据类型的不一致 | 1 · 14 | [2.1 gdb 入门与调试信息](./symptom/chapter-02-crash/notes/01-gdb-intro-build.md)（`-g` / DWARF 类型信息）、[1.5 全链路](./symptom/chapter-01-methodology/notes/05-build-to-debug-pipeline.md) |
| 2 | 神秘的字节序转换 | 3 · 55 | [3.1 valgrind](./symptom/chapter-03-memory/notes/01-valgrind-memcheck.md)、[3.2 ASan](./symptom/chapter-03-memory/notes/02-addresssanitizer.md) |
| 3 | 覆写栈变量 | 3 · 65 | [2.6 深入内存分析](./symptom/chapter-02-crash/notes/06-analyze-corrupted-memory.md)、[code/c2_1_crash_types.c](./symptom/chapter-02-crash/code/c2_1_crash_types.c)（写穿栈数组） |
| 4 | 访问已经释放的数据 | 4 · 94 | [3.2 ASan](./symptom/chapter-03-memory/notes/02-addresssanitizer.md)（UAF）、[code/c3_1_mem_bugs.c](./symptom/chapter-03-memory/code/c3_1_mem_bugs.c) |
| 5 | 记录重要区域 | 7 · 175 | [4.3 TSan](./symptom/chapter-04-concurrency/notes/03-threadsanitizer.md)、[4.2 rr](./symptom/chapter-04-concurrency/notes/02-rr-reversible-debugging.md) |
| 6 | 内存管理器的崩溃问题 | 10 · 228 | [3.0′ 第一次读 ASan 报告](./symptom/chapter-03-memory/notes/00-first-asan-report.md) |
| 7 | 僵尸进程 | 12 · 248 | [5.2 strace 实战分析](./symptom/chapter-05-behavior/notes/02-strace-practical-analysis.md)（`-f` 子进程）、[03 TLPI Ch26 监控子进程](../03-linux-userspace-api/chapter-26-monitoring-child-processes/README.md) |
| 8 | 链接问题 | 12 · 255 | [5.3 ltrace](./symptom/chapter-05-behavior/notes/03-ltrace-library-calls.md)、[03 TLPI 2.9 共享库](../03-linux-userspace-api/chapter-02-basic-concepts/notes/2.9-shared-libraries.md) |
| 9 | 临时变量的生命周期 | 12 · 261 | [3.2 ASan](./symptom/chapter-03-memory/notes/02-addresssanitizer.md)（栈上 UAF / 返回局部变量地址） |
| 10 | CrashLoopBackOff | 17 · 292 | ⚪ 容器调试，`symptom/` 不覆盖；原理见 [book/Ch17](./book/17-containers/README.md)，需要时转 [06.7](../06.7-bpf-observability/) |
| 11 | liveness failure | 17 · 292 | ⚪ 同上 |

---

## 四、书里没有、本模块补了什么（选这本书也要配官方手册的原因）

书 2024 年出版，已经是中文圈最现代的一本，但工具覆盖仍有边界。**README 里那句「没有一本全能的现代 C/C++ 调试大部头」依然成立**：

| 缺口 | 书里的现状 | 本模块 / 官方资料补位 |
|------|------------|----------------------|
| **valgrind memcheck** | 第 10 章讲 `MALLOC_CHECK_` / ASan / AccuTrak，未系统讲 valgrind | [3.1 valgrind memcheck](./symptom/chapter-03-memory/notes/01-valgrind-memcheck.md) + `code/c3_1_mem_bugs.c` 实测 |
| **UBSan** | 未设专章 | [3.3 UBSan](./symptom/chapter-03-memory/notes/03-undefinedbehaviorsanitizer.md) + 四种 UB 实测（`1<<40` 得 256） |
| **TSan / Helgrind** | 第 7 章用 gdb 手工调竞态，未讲 ThreadSanitizer | [4.3 TSan](./symptom/chapter-04-concurrency/notes/03-threadsanitizer.md) + 裸自增丢 50% 更新实测 |
| **`-g0..-g3` 四级** | 第 1 章讲 DWARF 格式，不讲编译选项等级 | [2.1](./symptom/chapter-02-crash/notes/01-gdb-intro-build.md) 引 GCC 官方逐字口径 + `-g3` 宏实验 |
| **strace / ltrace 系统化** | 12.1 约 2 页 | Ch5 五篇（入门 / 实战 / ltrace / attach）+ 三份可跑 demo |
| **perf / 火焰图** | 12.3 约 1 页 | Ch6 三篇 + 进程内自写采样器（folded 折叠栈格式） |
| **零起点入口** | 预设「有 C/C++ 编程基础」 | `symptom/` 7 篇 `0.x′` 新手解剖课 + `book/` 每篇「先用人话说一遍」 |
| **按书逐章的可读笔记** | 纸书本身是正文，笔记层原本为空 | **[`book/` 18 章 / 84 篇逐小节笔记](./book/README.md)**：官方小节表 + 概念解释 + 与深度笔记链接 + 代码自测 |
| **命令权威口径** | 书教思路，不列全命令 | [《Debugging with GDB》官方手册](https://sourceware.org/gdb/current/onlinedocs/gdb.html/) + [6.1 速查表](../01.7-platform-toolchain/06-cheatsheet/6.1-速查表.md) |
| **HFT / 嵌入式 / Pi 5** | 通用 Linux 服务端视角 | 每章「HFT / 嵌入式关联」、AArch64 树莓派 5 + gdbserver、[4.3 实测 gdb](../01.7-platform-toolchain/04-linux-gnu/4.3-实测gdb.md) |

---

## 五、`symptom/` 7 章 → 书里哪几章（反向：拿着症状找书）

| 03.6 章 | 症状 | 对应书章 / `book/` 笔记 | 书给什么 / 本模块补什么 |
|---------|------|------------------------|---------------------------|
| [Ch1 方法论](./symptom/chapter-01-methodology/) | 不知道是哪类问题 | [8](./book/08-more-debugging-methods/README.md) / [18](./book/18-avoid-debugging/README.md) / [1](./book/01-debug-symbols/README.md) / [16.1](./book/16-remote-debugging/16.1-GDB远程调试.md) | 书给「怎么重建环境、怎么分治、怎么少写 bug」；本模块补症状→工具决策树 `1.2`、零起点 `1.0`、5 个可跑 demo |
| [Ch2 崩溃](./symptom/chapter-02-crash/) | 段错误 / SIGABRT / 栈破坏 | [1](./book/01-debug-symbols/README.md), [5](./book/05-optimized-binary/README.md), [6](./book/06-process-image/README.md), [11](./book/11-core-analyzer/README.md), [13](./book/13-crash-reporting/README.md) | 书给 DWARF / 优化二进制 / core 格式 / Core Analyzer；本模块补 `-g0..-g3` 官方四级、`core_pattern` 配置、Debug vs Release |
| [Ch3 内存](./symptom/chapter-03-memory/) | 越界 / 泄漏 / UAF | [2](./book/02-heap-structures/README.md), [3](./book/03-memory-corruption/README.md), [10](./book/10-memory-debug-tools/README.md), [14](./book/14-memory-leaks/README.md) | 书给堆元数据 / 内存损坏分类 / ASan / 泄漏；本模块补 valgrind memcheck、UBSan、LSan、三工具选型速记表 |
| [Ch4 并发](./symptom/chapter-04-concurrency/) | 时对时错 / 偶发死锁 | [7](./book/07-multithreaded-debugging/README.md), [8.4](./book/08-more-debugging-methods/8.4-逆向调试.md) | 书给竞争条件 / 死锁 / rr；本模块补 TSan / Helgrind、确定性 AB-BA 死锁 demo |
| [Ch5 行为](./symptom/chapter-05-behavior/) | 卡住 / 调了不该调的 | [12.1 / 12.2](./book/12-more-debug-tools/12.1-strace.md) | 书给 strace 常用功能 + 僵尸进程故事；本模块补 ltrace（PLT/GOT）、attach、strace `-c`/`-f` 系统化 |
| [Ch6 性能](./symptom/chapter-06-performance/) | 太慢 / CPU 高 | [12.3 / 12.4](./book/12-more-debug-tools/12.3-Perf.md) | 书给 Perf / eBPF 各几页；本模块补火焰图、自写采样器实测 87.8% 热点表、访存顺序 11.2× 差距；深入交 [06.6.5](../06.6.5-systems-performance/) |
| [Ch7 实战](./symptom/chapter-07-case-study/) | 综合 | 全书 11 个实战故事 + [18](./book/18-avoid-debugging/README.md) | 书给 11 个真实案例；本模块给「一个下单程序九种跑法」的完整闭环 |

---

## 六、怎么用这两层（学习路径）

**新手别从 `book/` 第 1 章硬啃 DWARF**，也别指望只靠 `symptom/` 建立体系。推荐节奏：

1. **选入口**：系统学 → [`book/README.md` 两遍法](./book/README.md)；零起点 / 程序正出问题 → [`symptom/` 症状速查](./symptom/README.md)。
2. **第一遍（顺序，建立地图）**：book/ Ch1 → Ch2 → Ch3 → 跳 Ch4 → Ch5 → Ch6 → Ch7 → Ch8 → Ch9 → Ch10 → Ch11 → Ch12 → 跳 Ch13 → Ch14 → 跳 Ch15 → Ch16 → 跳 Ch17 → Ch18。每篇先读「先用人话说一遍」与「书里这一章讲什么」，看不懂的代码自测先跳过。
3. **动手穿插**：每读完一章，去 `symptom/` 对应笔记跑一遍 demo。书讲「是什么」，demo 讲「长什么样」。
4. **出问题反查**：段错误 / 内存涨 / 卡死时用 `symptom/` 速查表，别回头从 Ch1 翻起；想搞懂「为什么」再按章 README 的「对应主书章节」跳回 `book/`。
5. **第二遍（带着症状回查原理）**：真遇到问题时重读 Ch1（gdb 为什么能看行号）、Ch6（core 里存了什么）、Ch3（内存损坏分类），原理就不再是天书。
6. **方法论收口**：[Ch8](./book/08-more-debugging-methods/README.md) + [Ch18](./book/18-avoid-debugging/README.md) 配 `symptom/` [Ch1 方法论](./symptom/chapter-01-methodology/)；ASan/UBSan/TSan 这些书没讲的工具，仍以 LLVM 官方文档 + `symptom/` Ch3 / Ch4 为准。
7. **跳读清单**：book/ Ch4 / Ch13 / Ch15 / Ch17 与附录 A/B/C，对纯 C 嵌入式 / HFT 主线跳过或留待 [04-cpp](../04-cpp/) / [06.7](../06.7-bpf-observability/)。

---

## 七、已知教材坑（诚实边界）

- **书名易混**：本书原英文书稿是 *Effective Debugging*（Michael Yan），**与 Diomidis Spinellis 的《Effective Debugging: 66 Specific Ways to Debug Software and Systems》是两本完全不同的书**。本模块把 Spinellis 那本列为「方法论补位」，别买错。
- **在线译本 ≠ 纸书**：GitHub [`zhangf911/effective-debugging-zh`](https://github.com/zhangf911/effective-debugging-zh) 是**英文书稿的中译**，而纸书由卢宪廷增补了「Google Address Sanitizer、逆向调试、第 9 章、第 12–18 章」等内容（见[作者自述](https://zhuanlan.zhihu.com/p/675726977)）。在线版可免费读，但**章节号与纸书不完全一致**，`book/` 与本文件的映射一律以纸书官方目录为准。
- **偏 C++**：第 4 章对象布局、第 15 章协程、第 17 章容器三章对纯 C / 嵌入式读者是冗余，`book/` 里仍按小节写了笔记但标 ⚪ 跳读，并给出去向。
- **不教 TSan / UBSan / valgrind**：这是选它当主书仍需配官方手册的根本原因，见第四节。
- **配套源码**：[`Celthi/effective_c_cpp`](https://github.com/Celthi/effective_c_cpp) 是书的配套源码仓；`symptom/*/code/` 是**独立编写的可跑 demo**（带真实输出与踩坑记录），两者不是一回事；`book/` 各篇的「代码自测」按 API 语义编写并标注**本轮未实跑**，不冒充真机实测数据。
- **已下架书目**：《Advanced Linux Debugging》经精确书名 + ISBN + 作者 + 出版社核查**查无此书**，旧版曾误标 ⭐，见 [模块 README 参考书目](./README.md#参考书目)。

---

<details>
<summary>Q&amp;A：关于这次的两层拆分</summary>

**Q1:** 上一版有 `BOOK-MAP.md` 映射表，为什么还要真的拆成 `book/` 和 `symptom/` 两个文件夹？

> 映射表解决的是「书第几章对应我哪篇笔记」，但**拿着书找不到一篇独立可读的笔记**：新手想系统读《高效 C/C++ 调试》，翻到 Ch14 只能看到映射表里的一格。现在 `book/` 真按官方 1–18 章、逐小节写 84 篇，`symptom/` 把原来写得不错的 7 章整体搬进子目录保留，两根轴都有实体内容。本文件从「映射表」升级成两层导航。

**Q2:** 拆了之后，原来 7 章的笔记和实验还在吗？链接会不会全断？

> 都在。用 `git mv` 整体移动，保留 Git 重命名历史；37 篇笔记与 7 套 `code/` 实验**原样保留、实验逻辑零改动**。全仓 30+ 处指向 `chapter-0X-*/notes/*.md` 的链接已批量改为 `symptom/chapter-0X-*` 并逐条校验。

**Q3:** `book/` 那 84 篇是书的替代品吗？还要不要买书？

> 不是替代品。`book/` 是**按官方目录的小节结构写的「逐章导读 + 概念笔记」**，讲「这一章在讲什么、为什么重要、和我已有笔记怎么接」，并补书里没有的现代工具与嵌入式口径；书里的具体案例、命令输出、截图仍要看纸书。各篇「代码自测」按 API 语义编写、明确标注**未实跑**，不冒充实测数据。

**Q4:** 那 `05.6-kernel-debugging` 为什么就是按书 12 章排的，没有拆两层？

> 因为《Linux Kernel Debugging》（Kaiwan N. Billimoria, Packt 2022）本身就是「按调试技术分章」的工具书，和模块的组织天然同构，而且从建模块起就挂了主书。03.6 是**先有按问题类型的成熟 7 章、后补主书**，历史不同，所以这次用「两层并行」而不是推倒重排。两个模块共享的是「章导读 + notes/ + code/」这套文件约定。

**Q5:** 书里第 16 章远程调试，正好对上我的树莓派 5，为什么标选读不标精读？

> 书 `16.1 GDB 远程调试` 只有 2 页（p285–286），给的是概念流程；真机上 `gdbserver` 启动、端口、架构 (`gdb-multiarch`)、`sysroot`、`target remote` 的坑要看 [book/Ch16](./book/16-remote-debugging/README.md)、[4.3 实测 gdb](../01.7-platform-toolchain/04-linux-gnu/4.3-实测gdb.md) 与 [05.6 KGDB 连接](../05.6-kernel-debugging/chapter-11-kgdb/)（内核侧）。书作引子即可。

**Q6:** 我只有这本书，够不够学完 03.6？

> 不够，也不必只靠它。书负责「原理纵深 + 11 个真实案例」，`book/` 负责「把书读成可导航的笔记」，`symptom/` 负责「零起点 + 症状分诊 + 现代工具 + 可跑 demo + HFT/嵌入式关联」，官方手册负责「命令权威」。四者是拼图关系，见 [模块 README 参考书目](./README.md#参考书目) 的三层结构。

</details>

---

## 相关链接

- [按书读：`book/` 18 章索引与两遍法](./book/README.md) · [按症状查：`symptom/` 7 章索引](./symptom/README.md) · [03.6 模块导读](./README.md)
- [05.6 内核调试（对照模块，按书 12 章排）](../05.6-kernel-debugging/README.md)
- [《高效 C/C++ 调试》清华大学出版社官方目录](https://www.tup.tsinghua.edu.cn/booksCenter/bookcatalog?id=10204101)
- [《高效 C/C++ 调试》图书详情（作者 / ISBN / 出版日期）](https://www.tup.tsinghua.edu.cn/booksCenter/book_10204101.html)
- [Debugging with GDB（GNU 官方手册）](https://sourceware.org/gdb/current/onlinedocs/gdb.html/)
