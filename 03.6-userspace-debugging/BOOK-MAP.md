# BOOK-MAP · 《高效 C/C++ 调试》↔ 03.6 章节映射

> 本模块的主书是 **《高效 C/C++ 调试》**（严琦、卢宪廷，清华大学出版社 2024-01，ISBN 9787302649717，定价 99 元，正文 18 章 + 附录 A/B/C，目录止于 p309）。
> 这份文件解决一个问题：**书是按「底层机制 + 工具」组织，模块是按「症状」组织，两根轴怎么对上。**
> 章节号、标题、页码逐字核自[清华大学出版社官方目录页](https://www.tup.tsinghua.edu.cn/booksCenter/bookcatalog?id=10204101)；书目信息核自[官方图书详情页](https://www.tup.tsinghua.edu.cn/booksCenter/book_10204101.html)。

---

## 先用人话说一遍：为什么要这份映射

书和这个文件夹**不是同一根轴**，所以不能「照书重排目录」：

| | 《高效 C/C++ 调试》 | 03.6 用户态调试 |
|---|---|---|
| **组织方式** | 按**底层机制 / 工具**：调试符号 → 堆 → 内存损坏 → 进程镜像 → 多线程 → 更多工具 | 按**症状 / 问题类型**：崩了 → 内存涨 → 时对时错 → 卡住 → 太慢 |
| **切入方式** | 「DWARF 是什么、堆元数据怎么读、优化后的汇编怎么看」 | 「程序崩了/慢了/卡了，我该上哪个工具」 |
| **读者预设** | 有 C/C++ 基础、想搞懂调试器与内存管理器原理 | 允许零基础（7 篇 `0.x′` 新手解剖课） |
| **主线语言** | C/C++ 并重，含 C++ 对象布局 / 协程 / 容器三章 | 以 C 为主，服务嵌入式 Linux / HFT |

> **结论**：书的 18 章是本模块的「原理纵深」，7 章是本模块的「上手主干」。两者互补，谁也替代不了谁。
> 所以本模块**保留 7 章物理目录不动**，把书作为第二根轴贯穿进去：每章 README 标注对应书章，本文件给出双向映射。
> 全仓有 30+ 处笔记链接指向 `chapter-0X-*/notes/*.md`，推倒重排会全部断链，也会丢掉 `code/` 下 7 套可跑实验。

---

## 一、书的 18 章 → 本模块哪几章（正向：拿着书找笔记）

| 书章 | 标题（官方） | 页 | 本模块落点 | 读/跳 | 说明 |
|------|--------------|-----|------------|-------|------|
| 1 | 调试符号和调试器 | 1 | **Ch2** `2.1` / `2.2`，**Ch1** `1.5` | 🔴 精读 | DWARF、`-g`、调试器内部结构（符号/目标管理模块）、「断点不工作」。本模块 `2.1` 补了官方 `-g0..-g3` 四级口径与 `-g3` 宏实验，`1.5` 补了 `int3`/`ptrace` 全链路 |
| 2 | 堆数据结构 | 29 | **Ch3** `3.1` / `3.2`，**Ch1** 顶层索引 L0 | 🟡 选读 | ptmalloc / TCMalloc / 堆元数据。书讲「堆块长什么样」，本模块讲「怎么用 valgrind / ASan 抓越界」；底层补 [01-c-language 自实现 malloc](../01-c-language/) |
| 3 | 内存损坏 | 43 | **Ch3** 全章，Ch2 `2.6` | 🔴 精读 | 溢出/下溢、UAF、未初始化读、堆与栈损坏对比、实战故事 2/3。书讲原理与调查路径，本模块补 UBSan 与 `-O1` 把 UAF 优化掉的实测 |
| 4 | C++ 对象布局 | 69 | **无直接对应**（服务 [04-cpp](../04-cpp/)） | ⚪ 跳读 | 对齐/大小端/C++ 对象布局/搜索引用树 + 实战故事 4。纯 C 嵌入式主线用不上，标「后续 C++ 时回来查」 |
| 5 | 优化后的二进制 | 102 | **Ch2** `2.7`，Ch2 `2.3`，Ch6 `6.1` | 🔴 精读 | 调试版 vs 发行版、汇编、函数调用习惯、分析优化后代码。**正对本模块 2.7「Debug 过、Release 崩」** |
| 6 | 进程镜像 | 142 | **Ch2** `2.4`/`2.5`/`2.6`，[4.4 ELF 与 DWARF](../01.7-platform-toolchain/04-linux-gnu/4.4-ELF与DWARF.md) | 🔴 精读 | ELF 格式、运行期加载、进程映射表、`6.3.10 核心转储文件格式` / `6.3.11 分析工具`。本模块补 `ulimit -c` / `core_pattern` / `systemd-coredump` 配置与「调试段不占固件 Flash」辨误 |
| 7 | 调试多线程程序 | 171 | **Ch4** 全章，Ch7 `7.3` | 🔴 精读 | 竞争条件、是不是竞态、死锁 + 实战故事 5。书用 gdb 手工调，本模块补 **TSan / Helgrind** 与 rr 可逆调试 |
| 8 | 更多调试方法 | 180 | **Ch1** 全章，Ch4 `4.2` | 🔴 精读 | 重现错误（归因/收集环境/重建）、分治法、保留调试历史、`8.4 逆向调试 rr`。**本模块 Ch1 方法论几乎整章对应这一章** |
| 9 | 拓展调试器能力 | 193 | **Ch2** `2.0`（能力边界），无实操 | 🟡 选读 | GDB Python 美化打印器 / 自定义命令。本模块目前没写 GDB 脚本实战，标「进阶待补」 |
| 10 | 内存调试工具 | 207 | **Ch3** `3.2`，Ch7 `7.4` | 🔴 精读 | `MALLOC_CHECK_`、**Google Address Sanitizer**、AccuTrak + 实战故事 6。本模块 `3.2` 是 ASan 报告四段式逐行读 |
| 11 | Core Analyzer | 236 | **Ch2** `2.6`（`x` 看内存 / 内存模式分析） | 🟡 选读 | 水平/垂直搜索、堆遍历、内存模式分析。工具是作者自研 Core Analyzer，本模块用 gdb `x/` 达成同类目的，标「工具不同、思路相通」 |
| 12 | 更多调试工具 | 247 | **Ch5** 全章，Ch6 全章 | 🔴 精读 | `12.1 strace` + 实战故事 7 僵尸进程、`12.3 Perf`、`12.4 eBPF` + 实战故事 8/9。**本模块 Ch5（strace/ltrace/attach）与 Ch6（perf/火焰图）是这两节的展开** |
| 13 | 崩溃发送机制 | 265 | **Ch2** `2.4`（本地 core），无远端上报 | ⚪ 跳读 | 客户端 / 远程报告收集服务器 / 终端集成器。属 crash-reporting 工程，非本地调试主线 |
| 14 | 内存泄漏 | 269 | **Ch3** `3.1`，Ch7 `7.4` | 🔴 精读 | 为什么 RAII 是基石、分析、调试泄漏。本模块补 valgrind memcheck 与 LSan 的实测输出 |
| 15 | 协程 | 276 | **无对应**（服务 [04-cpp](../04-cpp/)） | ⚪ 跳读 | C++20 协程、切分点、协程之诺。与 03.6 的 C 主线无关 |
| 16 | 远程调试 | 284 | **Ch1** `1.0`，Ch2 活体调试，模块 README「目标平台」 | 🟡 选读 | `16.1 GDB 远程调试` 正对**树莓派 5 AArch64 + gdbserver**；`16.2 Visual Studio 远程调试` 跳过。实机命令见 [4.3 实测 gdb](../01.7-platform-toolchain/04-linux-gnu/4.3-实测gdb.md) |
| 17 | 容器世界 | 288 | **无对应**（服务 06.7 可观测） | ⚪ 跳读 | K8s 容器调试 + 实战故事 10/11（CrashLoopBackOff / liveness failure）。嵌入式 / HFT 主线暂不涉 |
| 18 | 尽量不要调试程序 | 295 | **Ch1** `1.1`/`1.3`/`1.4`，Ch3 全章「盘前防线」 | 🔴 精读 | 借编译器提前发现错误、写简短实验代码、日志与监控、最佳编码实践。**正是本模块 ASan/UBSan/TSan「盘前跑一遍」的思想源头** |
| 附录 A | 调试混合语言 | 299 | 无 | ⚪ | 备查 |
| 附录 B | 在 Windows/x86 环境下进行程序调试 | 301 | [3.3 实测 lldb](../01.7-platform-toolchain/03-macos-xcode/3.3-实测lldb.md)（跨平台对照，非同一环境） | ⚪ | PE / Minidump，与 Linux ELF/core 对照看 |
| 附录 C | 一个简单的 C++ coroutine 程序 | 309 | 无 | ⚪ | 配套第 15 章 |

**统计**：🔴 精读 **10 章**（`1/3/5/6/7/8/10/12/14/18`）· 🟡 选读 **4 章**（`2/9/11/16`）· ⚪ 跳读 **4 章**（`4/13/15/17`）· 附录 A/B/C 全跳。合计 10 + 4 + 4 = 18 章。

---

## 二、本模块 7 章 → 书里哪几章（反向：拿着症状找书）

| 03.6 章 | 症状 | 对应书章 | 书里给什么 / 本模块补什么 |
|---------|------|----------|---------------------------|
| [Ch1 方法论](./chapter-01-methodology/) | 不知道是哪类问题 | **8**（重现/分治/规则）、**18**（不要调试）、1（调试器结构）、16.1（远程） | 书给「怎么重建环境、怎么分治、怎么少写 bug」；本模块补**症状→工具决策树** `1.2`、零起点 `1.0`、5 个可跑 demo |
| [Ch2 崩溃](./chapter-02-crash/) | 段错误 / SIGABRT / 栈破坏 | **1, 5, 6, 11, 13** | 书给 DWARF / 优化二进制 / core 文件格式 / Core Analyzer；本模块补 `-g0..-g3` 官方四级、`core_pattern` 配置、Debug vs Release、`2.0′` 新手解剖课 |
| [Ch3 内存](./chapter-03-memory/) | 越界 / 泄漏 / UAF | **2, 3, 10, 14**（+4 的 UAF） | 书给堆元数据 / 内存损坏分类 / ASan / 泄漏；本模块补 **valgrind memcheck、UBSan、三工具选型速记表**、`3.0′` 第一次读 ASan 报告 |
| [Ch4 并发](./chapter-04-concurrency/) | 时对时错 / 偶发死锁 | **7, 8.4** | 书给竞争条件 / 死锁 / rr；本模块补 **TSan / Helgrind**、确定性 AB-BA 死锁 demo、看门狗自证 |
| [Ch5 行为](./chapter-05-behavior/) | 卡住 / 调了不该调的 | **12.1, 12.2** | 书给 strace 常用功能 + 僵尸进程故事；本模块补 **ltrace（PLT/GOT）、attach 运行中进程、strace -c/-f** 系统化 |
| [Ch6 性能](./chapter-06-performance/) | 太慢 / CPU 高 | **12.3, 12.4** | 书给 Perf / eBPF 各几页；本模块补**火焰图、自写采样器实测 87.8% 热点表、访存顺序 11.2× 差距**；深入交 [06.6.5](../06.6.5-systems-performance/) |
| [Ch7 实战](./chapter-07-case-study/) | 综合 | **全部 11 个实战故事** + 18 | 书给 11 个真实案例；本模块给**一个下单程序九种跑法**的完整闭环（崩溃/竞态/泄漏/卡死四类雷） |

---

## 三、书里 11 个「实战故事」→ 去哪篇笔记对照

书的实战故事分散在各章，本模块把它们按症状归位：

| # | 实战故事（书） | 书章·页 | 本模块对照 |
|---|----------------|---------|------------|
| 1 | 数据类型的不一致 | 1 · 14 | [2.1 gdb 入门与调试信息](./chapter-02-crash/notes/01-gdb-intro-build.md)（`-g` / DWARF 类型信息）、[1.5 全链路](./chapter-01-methodology/notes/05-build-to-debug-pipeline.md) |
| 2 | 神秘的字节序转换 | 3 · 55 | [3.1 valgrind](./chapter-03-memory/notes/01-valgrind-memcheck.md)、[3.2 ASan](./chapter-03-memory/notes/02-addresssanitizer.md) |
| 3 | 覆写栈变量 | 3 · 65 | [2.6 深入内存分析](./chapter-02-crash/notes/06-analyze-corrupted-memory.md)、[code/c2_1_crash_types.c](./chapter-02-crash/code/c2_1_crash_types.c)（写穿栈数组） |
| 4 | 访问已经释放的数据 | 4 · 94 | [3.2 ASan](./chapter-03-memory/notes/02-addresssanitizer.md)（UAF）、[code/c3_1_mem_bugs.c](./chapter-03-memory/code/c3_1_mem_bugs.c) |
| 5 | 记录重要区域 | 7 · 175 | [4.3 TSan](./chapter-04-concurrency/notes/03-threadsanitizer.md)、[4.2 rr](./chapter-04-concurrency/notes/02-rr-reversible-debugging.md) |
| 6 | 内存管理器的崩溃问题 | 10 · 228 | [3.0′ 第一次读 ASan 报告](./chapter-03-memory/notes/00-first-asan-report.md) |
| 7 | 僵尸进程 | 12 · 248 | [5.2 strace 实战分析](./chapter-05-behavior/notes/02-strace-practical-analysis.md)（`-f` 子进程）、[03 TLPI Ch26 监控子进程](../03-linux-userspace-api/chapter-26-monitoring-child-processes/README.md) |
| 8 | 链接问题 | 12 · 255 | [5.3 ltrace](./chapter-05-behavior/notes/03-ltrace-library-calls.md)、[03 TLPI 2.9 共享库](../03-linux-userspace-api/chapter-02-basic-concepts/notes/2.9-shared-libraries.md) |
| 9 | 临时变量的生命周期 | 12 · 261 | [3.2 ASan](./chapter-03-memory/notes/02-addresssanitizer.md)（栈上 UAF / 返回局部变量地址） |
| 10 | CrashLoopBackOff | 17 · 292 | ⚪ 容器调试，本模块不覆盖（需要时转 06.7 可观测） |
| 11 | liveness failure | 17 · 292 | ⚪ 同上 |

---

## 四、书里没有、本模块补了什么（选这本书也要配官方手册的原因）

书 2024 年出版，已经是中文圈最现代的一本，但工具覆盖仍有边界。**README 里那句「没有一本全能的现代 C/C++ 调试大部头」依然成立**：

| 缺口 | 书里的现状 | 本模块 / 官方资料补位 |
|------|------------|----------------------|
| **valgrind memcheck** | 第 10 章讲 `MALLOC_CHECK_` / ASan / AccuTrak，未系统讲 valgrind | [3.1 valgrind memcheck](./chapter-03-memory/notes/01-valgrind-memcheck.md) + `code/c3_1_mem_bugs.c` 实测 |
| **UBSan** | 未设专章 | [3.3 UBSan](./chapter-03-memory/notes/03-undefinedbehaviorsanitizer.md) + 四种 UB 实测（`1<<40` 得 256） |
| **TSan / Helgrind** | 第 7 章用 gdb 手工调竞态，未讲 ThreadSanitizer | [4.3 TSan](./chapter-04-concurrency/notes/03-threadsanitizer.md) + 裸自增丢 50% 更新实测 |
| **`-g0..-g3` 四级** | 第 1 章讲 DWARF 格式，不讲编译选项等级 | [2.1](./chapter-02-crash/notes/01-gdb-intro-build.md) 引 GCC 官方逐字口径 + `-g3` 宏实验 |
| **strace / ltrace 系统化** | 12.1 约 2 页 | Ch5 五篇（入门 / 实战 / ltrace / attach）+ 三份可跑 demo |
| **perf / 火焰图** | 12.3 约 1 页 | Ch6 三篇 + 进程内自写采样器（folded 折叠栈格式） |
| **零起点入口** | 预设「有 C/C++ 编程基础」 | 7 篇 `0.x′` 新手解剖课（第一次段错误 / ASan 报告 / 数据竞争 / strace / perf / 全流程） |
| **命令权威口径** | 书教思路，不列全命令 | [《Debugging with GDB》官方手册](https://sourceware.org/gdb/current/onlinedocs/gdb.html/) + [6.1 速查表](../01.7-platform-toolchain/06-cheatsheet/6.1-速查表.md) |
| **HFT / 嵌入式 / Pi 5** | 通用 Linux 服务端视角 | 每章「HFT 关联」、目标平台 AArch64 树莓派 5 + gdbserver、[4.3 实测 gdb](../01.7-platform-toolchain/04-linux-gnu/4.3-实测gdb.md) |

---

## 五、怎么用这两根轴（学习路径）

**别从第 1 章硬啃**。书前 6 章是 DWARF / 堆元数据 / 汇编 / 进程镜像，门槛偏高；从「实战故事」切入更符合本模块的定位：

1. **先立症状轴（本模块）**：[1.0 学前 30 分钟](./chapter-01-methodology/notes/00-gcc-first-steps.md) → [2.0′ 第一次段错误](./chapter-02-crash/notes/00a-first-segfault.md) → 按 [症状速查表](./README.md#症状--章节速查) 走完 Ch2–Ch6 的 `0.x′` 七篇。
2. **再补原理轴（主书）**：带着「gdb 为什么能看行号」「core 里到底存了什么」回去读书 **Ch1 → Ch6 → Ch3 → Ch10**，此时 DWARF / 堆元数据 / core 格式不再是天书。
3. **方法论收口**：书 **Ch8 + Ch18** 配本模块 [Ch1](./chapter-01-methodology/)（分诊、最小复现、假设验证）与「盘前 ASan/UBSan/TSan」。
4. **现代工具仍看官方**：ASan / UBSan / TSan / libFuzzer 的旗标与报告格式以 [LLVM 官方文档](https://clang.llvm.org/docs/AddressSanitizer.html) 为准，书不覆盖。
5. **跳读清单**：书 Ch4（C++ 对象布局）、Ch13（崩溃上报）、Ch15（协程）、Ch17（容器）与附录 A/B/C，对纯 C 嵌入式 / HFT 主线跳过或留待 [04-cpp](../04-cpp/) / [06.7](../06.7-bpf-observability/)。

---

## 六、已知教材坑（诚实边界）

- **书名易混**：本书原英文书稿是 *Effective Debugging*（Michael Yan），**与 Diomidis Spinellis 的《Effective Debugging: 66 Specific Ways to Debug Software and Systems》是两本完全不同的书**。本模块把 Spinellis 那本列为「方法论补位」，别买错。
- **在线译本 ≠ 纸书**：GitHub [`zhangf911/effective-debugging-zh`](https://github.com/zhangf911/effective-debugging-zh) 是**英文书稿的中译**（含到原书稿的章节），而纸书由卢宪廷增补了「Google Address Sanitizer、逆向调试、第 9 章、第 12–18 章」等内容（见[作者自述](https://zhuanlan.zhihu.com/p/675726977)）。在线版可免费读，但**章节号与纸书不完全一致**，本文件的映射一律以纸书官方目录为准。
- **偏 C++**：第 4 章对象布局、第 15 章协程、第 17 章容器三章对纯 C / 嵌入式读者是冗余。
- **不教 TSan / UBSan / valgrind**：这是选它当主书仍需配官方手册的根本原因，见第四节。
- **配套源码**：[`Celthi/effective_c_cpp`](https://github.com/Celthi/effective_c_cpp) 是书的配套源码仓；本模块 `code/` 是**独立编写的可跑 demo**（带真实输出与踩坑记录），两者不是一回事。

---

<details>
<summary>Q&amp;A：关于「为什么不按书重排目录」</summary>

**Q1:** 既然定了主书，为什么不把 7 章拆成书的 18 章？

> 三个硬原因：① 书按**机制**组织、模块按**症状**组织，是正交的两根轴，硬套会丢掉「症状→工具」这个最实用的入口；② 全仓 30+ 处笔记链接指向 `chapter-0X-*/notes/*.md`，重排会大规模断链；③ 7 套 `code/` 实验与各章一一绑定，重排等于重写。本文件与每章 README 的「对应主书章节」就是重排的**无损替代**。

**Q2:** 那 `05.6-kernel-debugging` 为什么就是按书 12 章排的？

> 因为那本《Linux Kernel Debugging》（Kaiwan N. Billimoria, Packt 2022）本身就是「按调试技术分章」的工具书，和模块的组织天然同构；而且它从建模块起就挂了主书。03.6 是先有「按问题类型」的成熟结构、后补主书，两者历史不同。README 里「与 05.6 结构范式完全对称」指的是**都是问题/技术分类 + 章导读 + notes/ + code/** 这套文件约定，不是章节编号一一对应。

**Q3:** 我只有这本书，够不够学完 03.6？

> 不够，也不必只靠它。书负责「原理纵深 + 11 个真实案例」，本模块负责「零起点 + 症状分诊 + 现代工具 + 可跑 demo + HFT/嵌入式关联」，官方手册负责「命令权威」。三者是拼图关系，见 README「参考书目」的三层结构。

**Q4:** 书里第 16 章远程调试，正好对上我的树莓派 5，为什么标选读不标精读？

> 书 `16.1 GDB 远程调试` 只有 2 页（p285–286），给的是概念流程；真机上 `gdbserver` 启动、端口、架构(sysroot)、`target remote` 的坑要看 [4.3 实测 gdb](../01.7-platform-toolchain/04-linux-gnu/4.3-实测gdb.md) 与 [05.6 KGDB 连接](../05.6-kernel-debugging/chapter-11-kgdb/)（内核侧）。书作引子即可。

</details>

---

## 相关链接

- [03.6 模块导读](./README.md) —— 症状速查、7 章索引、完整参考书目
- [05.6 内核调试（对照模块，按书 12 章排）](../05.6-kernel-debugging/README.md)
- [《高效 C/C++ 调试》清华大学出版社官方目录](https://www.tup.tsinghua.edu.cn/booksCenter/bookcatalog?id=10204101)
- [《高效 C/C++ 调试》图书详情（作者 / ISBN / 出版日期）](https://www.tup.tsinghua.edu.cn/booksCenter/book_10204101.html)
- [Debugging with GDB（GNU 官方手册）](https://sourceware.org/gdb/current/onlinedocs/gdb.html/)
