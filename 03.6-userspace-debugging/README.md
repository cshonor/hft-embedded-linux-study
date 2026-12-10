# 用户态调试（Userspace Debugging）

> 📖 **主书：《高效 C/C++ 调试》**（严琦、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717 · 定价 99 元 · 正文 18 章 + 附录 A/B/C，目录止于 p309）
> **双轴学习：** 本模块按「**症状**」组织 7 章（上手主干），主书按「**底层机制 + 工具**」组织 18 章（原理纵深）；两根轴怎么对上，见 👉 **[BOOK-MAP · 主书章节地图](./BOOK-MAP.md)**（18 章双向映射 / 11 个实战故事归位 / 书里没覆盖的工具清单）。
> **读/跳：** 主书 🔴 精读 10 章 · 🟡 选读 4 章 · ⚪ 跳读 4 章 · 附录全跳，逐章理由见 BOOK-MAP。

> **定位：** 用户态**正确性调试** — 用户态代码崩了、错了、内存泄漏了、卡死了，怎么定位根因、怎么修
> **形态：** **主书 + 官方手册双轨** —《高效 C/C++ 调试》作原理纵深与实战案例主干，gdb / strace / valgrind / sanitizer / perf 官方手册作命令权威，辅以方法论经典
> **组织：** **问题类型驱动**（先分类问题，再选工具）— 与 [05.6 内核调试](../05.6-kernel-debugging/) 同为「章导读 + notes/ + code/」的文件约定；主书章节作为第二根轴贯穿每章 README
> **目标平台：** x86_64（本地，主战场）+ AArch64（树莓派 5，通过 gdbserver 远程调试）

> **前置：**
> - [03-linux-userspace-api](../03-linux-userspace-api/)（TLPI，被调试的对象——用户态 syscall 代码）
> - [03.5-unix-network-api](../03.5-unix-network-api/)（UNP，网络程序的调试对象）
> - [01-c-language](../01-c-language/)（C / 指针，内存 bug 的根源）

> **后续：**
> - [04-cpp](../04-cpp/)（C++，调试多态 / 模板 / STL 代码时回来查）
> - [06.6.5-systems-performance](../06.6.5-systems-performance/)（性能分析，从"改对"转向"改快"）
> - [06.7-bpf-observability](../06.7-bpf-observability/)（eBPF 动态追踪，从"调试"转向"可观测"）

---

## 🟢 新手从这里开始（不用按章节序硬啃）

没用过 gcc / 没敲过 gdb？按这个顺序走，每一步都是零起点笔记：

1. **[1.0 学前 30 分钟](./chapter-01-methodology/notes/00-gcc-first-steps.md)** —— gcc 逐词解剖 / 退出码 / gdb 与 strace 的第一条命令（🟢 没用过 gcc 从这开始）
2. **[2.0′ 新手解剖课](./chapter-02-crash/notes/00a-first-segfault.md)** —— 第一次段错误：从退出码 139 一路追到根因（🟢 逐行注释）
3. 回到 Ch1 从 [1.1 问题分类学](./chapter-01-methodology/notes/01-problem-taxonomy.md) 进入正式章节

已有基础的老手可以跳过这两节，直接从症状速查表反查章节。

---

## 为什么「按问题类型」组织

调试工具本质是**滤镜**，每个工具只能观测某一类问题（strace 只看 syscall、valgrind 只看内存、TSan 只看竞态）。所以正确的学习顺序不是「背工具清单」，而是「**先分类问题 → 再选工具**」。

本模块 7 章：**Ch1 方法论（怎么分诊）→ Ch2–Ch6 五大问题类型（每类配工具）→ Ch7 实战（综合）**。每章开头都先写一句「**这一章解决什么症状**」，让你从症状反查工具。

### 主书是第二根轴，不是要重排目录

《高效 C/C++ 调试》按**底层机制 + 工具**组织（调试符号 → 堆 → 内存损坏 → 进程镜像 → 多线程 → 更多工具），本模块按**症状**组织。两根轴互补：**出问题时按症状轴选工具，想搞懂「为什么」时按主书轴补原理**。

所以**物理结构保留 7 章不变**（全仓 30+ 处笔记链接指向具体 `chapter-0X-*/notes/*.md`，`code/` 下 7 套可跑实验都按章绑定，推倒重排会大规模断链），改为把主书贯穿进去：每章 README 标注「对应主书章节」，[BOOK-MAP](./BOOK-MAP.md) 给出 18 章 ↔ 7 章双向映射、11 个实战故事归位、书里没覆盖而本模块补了什么。书里 C++ 对象布局 / 协程 / 容器三章对纯 C 嵌入式主线标跳读，也是不照书重排的原因之一。

## 症状 → 章节速查

| 症状 | 问题类型 | 去哪章 |
|------|----------|--------|
| 段错误 / SIGABRT / 崩了 | 崩溃 | [Ch2 崩溃类](./chapter-02-crash/) |
| 内存持续涨 / 偶发崩 / 值莫名变 | 内存 | [Ch3 内存类](./chapter-03-memory/) |
| 结果时对时错 / 偶发死锁 | 并发 | [Ch4 并发类](./chapter-04-concurrency/) |
| 卡住 / 调了不该调的 | 行为 | [Ch5 行为类](./chapter-05-behavior/) |
| 太慢 / CPU 高 / 延迟毛刺 | 性能 | [Ch6 性能类](./chapter-06-performance/) |
| 不知道是哪类 | —— | [Ch1 方法论](./chapter-01-methodology/) |

---

## ⚠️ 与 05.6 内核调试 / 06.6.5 性能 / 06.7 可观测的边界

| 维度 | 本模块 (03.6) | 内核调试 (05.6) | 性能之巅 (06.6.5) | BPF 可观测 (06.7) |
|------|---------------|-----------------|-----------------|-------------------|
| **核心问题** | 用户态代码为什么**坏了** | 内核代码为什么**坏了** | 系统为什么**慢了** | 系统**正在做什么** |
| **问题类型** | crash / 段错误 / 泄漏 / 死锁 / 逻辑错 | crash / Oops / 内核内存泄漏 / 锁死 | 延迟 / 吞吐 / CPU 与 IO 瓶颈 | 事件级追踪 / 热点定位 |
| **视角** | 应用开发者（写业务 → 出 bug → 定位修复） | 内核开发者（写模块 → 出 bug → 定位修复） | 性能工程师 / SRE | 平台工程师 / SRE |
| **工具** | gdb / strace / valgrind / ASan / TSan / perf | printk / kprobes / ftrace / kgdb / KASAN | perf / top / sar / Ftrace | bpftrace / BCC / libbpf |
| **侵入性** | 低 — 无需重编译内核；gdb attach / 插桩 | 高 — 需重编译内核启用调试选项 | 低 — 现有接口 | 极低 — 运行时注入 |
| **时机** | 开发阶段（写完代码调试） | 开发阶段（写内核模块时） | 性能调优阶段 | 生产环境持续观测 |

### 四者关系一句话

> **03.6** 教你"用户态代码坏了怎么修"（correctness，userspace）；
> **05.6** 教你"内核代码坏了怎么修"（correctness，kernel）；
> **06.6.5** 教你"系统慢了怎么找"（performance）；
> **06.7** 教你"系统在干什么怎么看"（observability）。
>
> 完整链路：先保证正确性（03.6 + 05.6）→ 再优化性能（06.6.5）→ 最后持续观测（06.7）。

---

## 🔁 用户态 ↔ 内核态调试工具对称表（按问题类型）

内核态有一套成熟的调试工具（05.6），用户态按**问题类型**一一对应：

| 问题类型 | 用户态工具 (03.6) | 内核态工具 (05.6) |
|----------|-------------------|-------------------|
| 崩溃 | **coredump + gdb** | **Oops 日志解读** |
| 内存越界 / 泄漏 / UAF | **valgrind / ASan** | **KASAN / kmemleak / SLUB debug** |
| 数据竞争 / 死锁 | **TSan / helgrind / gdb 多线程** | **KCSAN / LOCKDEP** |
| 行为（调了什么 / 卡在哪） | **strace / ltrace** | **printk / ftrace** |
| 源码级单步 / 断点 | **gdb** | **kgdb** |
| CPU 热点 / cache miss | **perf** | **perf**（同一工具，内核侧视角） |
| 动态探针 | **uprobe / USDT（bpftrace）** | **kprobe / kretprobe** |

---

## 目录结构

```
03.6-userspace-debugging/
├── README.md                  ← 本文件（模块导读）
├── BOOK-MAP.md                ← 主书《高效 C/C++ 调试》18 章 ↔ 7 章双向映射
└── chapter-XX-english-slug/
    ├── README.md              ← 章导读（标题、小节索引、对应主书章节、HFT 关联）
    ├── notes/                 ← 按主题拆分的笔记
    └── code/                  ← 可跑的 demo（真实输出与踩坑记录）
```

与 [05.6-kernel-debugging](../05.6-kernel-debugging/) · [03-linux-userspace-api](../03-linux-userspace-api/) 同一套约定。

---

## 全书章节（7 章 · 问题类型驱动）

| 章 | 标题 | 问题类型 | 对应主书章节 | 读/跳 | 目录 |
|----|------|----------|--------------|-------|------|
| 1 | 排错方法论与工具选型 | （元层） | 书 Ch8 / Ch18 / Ch1 | 🔴 精读 | [chapter-01-methodology](./chapter-01-methodology/) |
| 2 | 崩溃类：段错误与栈破坏 | crash | 书 Ch1 / Ch5 / Ch6 / Ch11 | 🔴 精读 | [chapter-02-crash](./chapter-02-crash/) |
| 3 | 内存类：越界 / 泄漏 / UAF | memory | 书 Ch2 / Ch3 / Ch10 / Ch14 | 🔴 精读 | [chapter-03-memory](./chapter-03-memory/) |
| 4 | 并发类：数据竞争与死锁 | concurrency | 书 Ch7 / Ch8.4 | 🔴 精读 | [chapter-04-concurrency](./chapter-04-concurrency/) |
| 5 | 行为类：系统调用与库调用追踪 | behavior | 书 Ch12.1 / Ch12.2 | 🔴 精读 | [chapter-05-behavior](./chapter-05-behavior/) |
| 6 | 性能类：热点采样（深交 06.6.5） | performance | 书 Ch12.3 / Ch12.4 | 选读 | [chapter-06-performance](./chapter-06-performance/) |
| 7 | 实战：下单程序全流程调试 | （综合） | 全书 11 个实战故事 + Ch18 | 🔴 精读 | [chapter-07-case-study](./chapter-07-case-study/) |

> 📖 上表「对应主书章节」是**第二根轴**：出问题时按症状查本模块 7 章，想搞懂「为什么」时按主书章节补原理。完整逐章映射（含页码、读/跳、书里没覆盖的工具）见 [BOOK-MAP](./BOOK-MAP.md)。

> 🟢 **零起点入口**（没用过 gcc / gdb 先按这条链读）：
> [1.0 学前 30 分钟](./chapter-01-methodology/notes/00-gcc-first-steps.md) →
> [2.0′ 第一次段错误解剖](./chapter-02-crash/notes/00a-first-segfault.md) →
> [3.0′ 第一次读 ASan 报告](./chapter-03-memory/notes/00-first-asan-report.md) →
> [4.0′ 第一次数据竞争](./chapter-04-concurrency/notes/00-first-tsan-race.md) →
> [5.0′ 第一次 strace 实战](./chapter-05-behavior/notes/00-first-strace-trace.md) →
> [6.0′ 第一次看热点](./chapter-06-performance/notes/00-first-perf.md) →
> [7.0′ 第一次全流程实战](./chapter-07-case-study/notes/00-first-full-debug.md)。
> 七篇全部「真实输出逐行注释 + 5 道自测」，读完再进各章正文。

---

## HFT 关联

| 场景 | 问题类型 | 相关章节 | 说明 |
|------|----------|----------|------|
| 交易进程段错误崩溃 | 崩溃 | Ch2 (coredump) | 线上崩溃后加载 core，`bt` 定位崩溃栈帧，反汇编定位精确指令 |
| 长跑进程 OOM / 内存越界 | 内存 | Ch3 (valgrind / ASan) | 7×24 运行慢泄漏是致命伤；ASan 抓越界、valgrind 抓泄漏 |
| 多线程竞态导致错单 | 并发 | Ch4 (TSan / gdb 多线程) | `thread apply all bt` 看全线程现场；TSan 开发期抓数据竞争 |
| 系统调用阻塞 / 多余 syscall | 行为 | Ch5 (strace) | strace 看 `read`/`recv` 阻塞点、有没有本可避免的 syscall |
| 行情处理 CPU 热点 | 性能 | Ch6 (perf) | perf 采样定位热点函数，火焰图看调用链（深入交 06.6.5） |
| 嵌入式板端远程调试 | —— | Ch1–2 (gdbserver) | 树莓派 5 上 gdbserver + 本地 gdb 远程 attach |

---

## 📚 参考书目

> **三层结构**：主书（原理纵深 + 实战案例）→ 官方手册（命令权威）→ 辅读（方法论 / 底层原理 / 现代工具缺口）。
> ⚠️ 旧版这里主推过一本《Advanced Linux Debugging》并标 ⭐ —— 经精确书名 + ISBN + 作者 + 出版社核查**无任何可核验的出版记录**（搜到的全是《Linux Kernel Debugging》Billimoria、Valgrind 官方手册印刷版、《Linux Debugging and Performance Tuning》Steve Best 等别的书），属查无此书，**已下架**。本轮按可核验的出版信息重建书目。

### 主书：《高效 C/C++ 调试》

| 项 | 信息 |
|----|------|
| 作者 | 严琦（Michael Yan）、卢宪廷 |
| 出版 | 清华大学出版社，2024-01（印次 1-5，2025-06 印刷） |
| ISBN / 定价 | 9787302649717 / 99 元 |
| 篇幅 | 正文 18 章 + 附录 A/B/C，目录止于 p309 |
| 覆盖 | 调试符号与 DWARF / 堆元数据 / 内存损坏 / 优化后二进制 / 进程镜像与 core 格式 / 多线程 / rr 逆向调试 / GDB Python / ASan / Core Analyzer / strace / Perf / eBPF / 崩溃上报 / 内存泄漏 / 协程 / 远程调试 / 容器 / 防错 |
| 配套 | [清华社官方目录页](https://www.tup.tsinghua.edu.cn/booksCenter/bookcatalog?id=10204101) · [图书详情页（作者/ISBN）](https://www.tup.tsinghua.edu.cn/booksCenter/book_10204101.html) · [在线中译稿](https://github.com/zhangf911/effective-debugging-zh) · [配套源码仓](https://github.com/Celthi/effective_c_cpp) |

> ⚠️ **两个易踩的坑**：
> 1. **书名撞车**：主书原英文书稿名 *Effective Debugging*（Michael Yan），与 Diomidis Spinellis 的《Effective Debugging: 66 Specific Ways to Debug Software and Systems》是**两本完全不同的书**，别买错。
> 2. **在线译本 ≠ 纸书**：GitHub 上那份是英文书稿的中译，纸书另由卢宪廷增补了「Google Address Sanitizer、逆向调试、第 9 章、第 12–18 章」（见[作者自述](https://zhuanlan.zhihu.com/p/675726977)）。在线版可免费读，但**章节号与纸书不完全一致**，本模块所有映射一律以纸书官方目录为准。

**为什么选它当主书**：这次查到的候选里，**唯一覆盖现代工具**（ASan / rr / eBPF / perf / strace / Core Analyzer / GDB Python 扩展）的一本；中文原创、有免费在线版；而且与 03.6 的 7 章几乎逐章对得上：

| 03.6 章 | 主书章节 | 书给什么 / 本模块补什么 |
|---------|----------|-------------------------|
| Ch1 方法论 | 书 **8 / 18 / 1** | 书给重现错误、分治法、防错、调试器内部结构；模块补症状→工具决策树、零起点 `1.0`、5 个可跑 demo |
| Ch2 崩溃 | 书 **1 / 5 / 6 / 11** | 书给 DWARF、优化后二进制、core 文件格式、Core Analyzer；模块补 `-g0..-g3` 官方四级口径、`core_pattern` 配置、Debug vs Release |
| Ch3 内存 | 书 **2 / 3 / 10 / 14** | 书给堆元数据、内存损坏分类、ASan、泄漏；模块补 **valgrind / UBSan**、三工具选型速记表、`-O1` 把 UAF 优化掉的实测 |
| Ch4 并发 | 书 **7 / 8.4** | 书给竞争条件、死锁、rr；模块补 **TSan / Helgrind**、确定性 AB-BA 死锁 demo |
| Ch5 行为 | 书 **12.1 / 12.2** | 书给 strace 常用功能 + 僵尸进程故事（约 2 页）；模块补 ltrace / attach / `-c` `-f` 系统化五篇 |
| Ch6 性能 | 书 **12.3 / 12.4** | 书给 Perf / eBPF 各几页；模块补火焰图、自写采样器实测 87.8% 热点表、访存顺序 11.2× 差距 |
| Ch7 实战 | 全书 **11 个实战故事 + 18** | 书给 11 个真实案例；模块给「一个下单程序九种跑法」的完整闭环 |

> **诚实边界**：偏 C++（第 4 章对象布局、第 15 章协程、第 17 章容器对纯 C 嵌入式冗余）；**不专门讲 TSan / UBSan / valgrind**；前 6 章 DWARF / 堆元数据 / 汇编门槛偏高，新手别从第 1 章硬啃，从「实战故事」切入。逐章读/跳见 [BOOK-MAP](./BOOK-MAP.md)。

### 命令权威（必配，免费）

| 资料 | 定位 |
|------|------|
| [《Debugging with GDB》GNU 官方手册](https://sourceware.org/gdb/current/onlinedocs/gdb.html/) | 命令行为的最终标准；含 *C Preprocessor Macros* 章，正对本模块 [2.1 的 `-g3` 宏实验](./chapter-02-crash/notes/01-gdb-intro-build.md) |
| LLVM ASan / UBSan / TSan / libFuzzer 官方文档 | 书没覆盖的现代工具；旗标与报告格式以官方为准 |
| valgrind / strace / perf / rr 官方手册 | 各自命令权威；本模块 Ch3/Ch4/Ch5/Ch6 是它们的「怎么读输出」 |
| [01.7 速查表 ③](../01.7-platform-toolchain/06-cheatsheet/6.1-速查表.md) | VS ↔ lldb ↔ gdb 命令一行一个对照 |

### 方法论与底层原理（辅读）

| 书目 | 定位 | 备注 |
|------|------|------|
| Spinellis《Effective Debugging: 66 Specific Ways...》 | 8 章 66 条：Unix 工具 / 调试器 / 静态分析 / 运行时 / 多线程，最利于新手建立**分诊思维** | 与主书不同书，见上方辨误 |
| Matloff & Salzman《The Art of Debugging with GDB, DDD, and Eclipse》（中译《软件调试的艺术》） | 有「When a Program Crashes」专章，新手第一本 gdb 实操 | 2008 年，DDD / Eclipse 已过时，只取 gdb 部分 |
| 张银奎《软件调试》 | CPU 异常、断点机制的底层原理 | ⚠️ **版本歧义**：第 1 版（2008，约 1006 页）以 Windows / WinDBG 为主线；第 2 版卷 1《硬件基础》（人邮 2018）才讲 CPU / ARM 异常与断点。旧版 README 只写「第 1 卷」有歧义，本模块只取原理部分 |
| 《Writing Solid Code》 | 从编码角度避免 bug 的排错思维 | 偏 C、年代老、无 ASan，思维至今有效 |
| 《C++ Concurrency in Action》 | 死锁 / 数据竞争的排查（质量极高） | 调试 C++ 多线程时回来查，非调试专著 |
| 《High-Performance C++》 / 《Optimized C++》 | 定位内存破坏、崩溃、未定义行为 | 真书，非调试专著 |
| 《C/C++ 代码调试的艺术》 | 中文实操 | ⚠️ 本轮**未核到出版信息**，暂列待核，不作为推荐依据 |

> **现实提醒（保留旧版判断）**：没有一本「全能的现代 C/C++ 调试大部头」——ASan / UBSan / TSan / libFuzzer 都是 2010 年后的工具，纸书覆盖有限，资料主要在 LLVM 官方文档。主书已是 2024 年中文圈最现代的一本，**仍要配官方手册**，缺口清单见 [BOOK-MAP 第四节](./BOOK-MAP.md)。

### 学习路径组合（按主书重排）

1. **零起点**：本模块 7 篇 `0.x′` 新手解剖课（第一次段错误 → ASan 报告 → 数据竞争 → strace → perf → 全流程），**不依赖书**，先能跑起来；
2. **主书**：按 [BOOK-MAP](./BOOK-MAP.md) 🔴 精读 10 章（`1/3/5/6/7/8/10/12/14/18`）、🟡 选读 4 章、⚪ 跳读 C++ / 协程 / 容器 4 章；**从 11 个「实战故事」切入**，别从 Ch1 的 DWARF 硬啃；
3. **命令权威**：GDB 官方手册随时查；`-g` 等级与宏实验直接看 [2.1](./chapter-02-crash/notes/01-gdb-intro-build.md)；
4. **现代工具**：ASan / UBSan / TSan / valgrind 以 LLVM / 官方手册 + 本模块 Ch3 / Ch4 为准（这正是主书的缺口）；
5. **方法论补位**：Spinellis 66 条碎片时间读，配合本模块 [Ch1 方法论](./chapter-01-methodology/)；
6. **底层原理**：张银奎《软件调试》第 2 版卷 1 选读，理解 CPU 异常与断点机制（对应 [1.5 全链路](./chapter-01-methodology/notes/05-build-to-debug-pipeline.md) 的 `int3` / `ptrace`）。

> 完整链路不变：**先保证正确性（03.6 + 05.6）→ 再优化性能（06.6.5）→ 最后持续观测（06.7）**。
