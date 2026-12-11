# 用户态调试（Userspace Debugging）

> 📖 **主书：《高效 C/C++ 调试》**（严琦、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717 · 定价 99 元 · 正文 18 章 + 附录 A/B/C，目录止于 p309）
> **本模块分成两个文件夹，两根轴都真写笔记、都保留：**
> - **[`book/`](./book/)** —— 按主书官方目录 **1–18 章**写的 18 章 / 84 篇逐小节笔记，**新手系统性从头学**走这条；
> - **[`symptom/`](./symptom/)** —— 按**症状 / 问题类型**组织的 7 章、37 篇深度笔记 + 7 套 `code/` 实验，**程序出问题时反查工具**走这条。
> 两层怎么对上（18 章 ↔ 7 章双向映射 / 11 个实战故事归位 / 书里没覆盖的工具清单）见 👉 **[BOOK-MAP](./BOOK-MAP.md)**。
> **读/跳：** 主书 🔴 精读 10 章 · 🟡 选读 4 章 · ⚪ 跳读 4 章 · 附录全跳，逐章理由见 [`book/README.md`](./book/README.md) 与 BOOK-MAP。

> **定位：** 用户态**正确性调试** — 用户态代码崩了、错了、内存泄漏了、卡死了，怎么定位根因、怎么修
> **形态：** **主书 + 官方手册双轨** —《高效 C/C++ 调试》作原理纵深与实战案例主干，gdb / strace / valgrind / sanitizer / perf 官方手册作命令权威，辅以方法论经典
> **组织：** **两层并行** — `book/` 按书章节、`symptom/` 按问题类型（先分类问题，再选工具）；与 [05.6 内核调试](../05.6-kernel-debugging/) 同为「章导读 + notes/ + code/」的文件约定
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

## 🟢 新手先选一条路

| 你现在的状态 | 去哪 | 第一步 |
|--------------|------|--------|
| **想系统学调试、手里有这本书** | **[`book/`](./book/)** | [book/README 两遍法](./book/README.md) → [Ch1 调试符号和调试器](./book/01-debug-symbols/README.md) |
| **没用过 gcc / 没敲过 gdb** | **[`symptom/`](./symptom/)** | [1.0 学前 30 分钟](./symptom/chapter-01-methodology/notes/00-gcc-first-steps.md) → [2.0′ 第一次段错误](./symptom/chapter-02-crash/notes/00a-first-segfault.md) |
| **程序现在就崩了 / 慢了 / 卡了** | **[`symptom/`](./symptom/)** | 下面这张「症状 → 章节速查」 |
| **想搞懂「gdb 为什么能看行号」** | **[`book/`](./book/)** | [Ch1](./book/01-debug-symbols/README.md) / [Ch6 进程镜像](./book/06-process-image/README.md) |

> 两条路不冲突：`book/` 讲「为什么、这一章在讲什么」，`symptom/` 讲「现在该怎么办、输出长什么样」。**每读完 book/ 一章，去 symptom/ 对应笔记跑一遍 demo** 是本模块最推荐的节奏。

---

## 为什么分成两个文件夹

调试工具本质是**滤镜**，每个工具只能观测某一类问题（strace 只看 syscall、valgrind 只看内存、TSan 只看竞态）。所以出 bug 时正确的动作是「**先分类问题 → 再选工具**」，这正是 `symptom/` 7 章的组织方式：**Ch1 方法论（怎么分诊）→ Ch2–Ch6 五大问题类型（每类配工具）→ Ch7 实战（综合）**。

但**新手系统学**时，按症状跳着读会缺地基：不知道 DWARF 是什么、core 里存了什么、堆块长什么样，工具输出就永远只能死记。所以另起 `book/`，按主书官方目录 1–18 章逐小节写笔记，把「底层机制 → 工具」这条线补齐。

### 为什么真的拆成两个文件夹，而不是只做一张映射表

上一版只在模块里放了一份 `BOOK-MAP.md` 映射表、7 章物理目录不动。那样**拿着书找不到对应笔记**：书 Ch14「内存泄漏」在映射表里只是 7 章表的一格，没有独立可读的一篇。现在改成：

| | 上一版（只做映射） | 现在（真实物理拆分） |
|---|---|---|
| 按书 1–18 章 | 无独立笔记，只有 `BOOK-MAP.md` 一行映射 | **`book/` 18 章 / 84 篇逐小节笔记**，每章含官方小节表 + 章导航，每个二级小节一篇（新手铺垫 / 知识点 / 坑点 / 自测） |
| 按症状 7 章 | 模块根 7 章 | **整体 `git mv` 进 `symptom/`**，37 篇笔记与 7 套 `code/` 实验原样保留、逻辑零改动 |
| 导航 | 一张双向映射表 | `BOOK-MAP.md` 升级为**两层导航 + 双向映射 + 实战故事归位 + 缺口清单** |

> 拆分用 `git mv` 保留重命名历史；全仓 30+ 处指向 `chapter-0X-*/notes/*.md` 的链接已批量改为 `symptom/chapter-0X-*` 并逐条校验，**实验源码零改动**。

### 症状 → 章节速查

| 症状 | 问题类型 | 去哪章 |
|------|----------|--------|
| 段错误 / SIGABRT / 崩了 | 崩溃 | [Ch2 崩溃类](./symptom/chapter-02-crash/) |
| 内存持续涨 / 偶发崩 / 值莫名变 | 内存 | [Ch3 内存类](./symptom/chapter-03-memory/) |
| 结果时对时错 / 偶发死锁 | 并发 | [Ch4 并发类](./symptom/chapter-04-concurrency/) |
| 卡住 / 调了不该调的 | 行为 | [Ch5 行为类](./symptom/chapter-05-behavior/) |
| 太慢 / CPU 高 / 延迟毛刺 | 性能 | [Ch6 性能类](./symptom/chapter-06-performance/) |
| 不知道是哪类 | —— | [Ch1 方法论](./symptom/chapter-01-methodology/) |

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
├── README.md                  ← 本文件（模块总导读）
├── BOOK-MAP.md                ← 两层导航：书 18 章 ↔ symptom 7 章 + 实战故事归位 + 缺口清单
├── book/                      ← 【按书读】主书 1–18 章，一章一目录 + 逐小节笔记（新手系统主线）
│   ├── README.md              ← 全书索引 + 拆分规范 + 进度表 + 两遍法 + 配套书目
│   ├── 01-debug-symbols/   ← 一章一目录，内含 README.md + 各 X.Y 小节笔记
│   ├── ...（共 18 个章目录）
│   └── 18-avoid-debugging/
└── symptom/                   ← 【按症状查】7 章问题类型速查 + 可跑 demo
    ├── README.md              ← 症状速查表 / 7 章索引 / 七篇 0.x′ 零起点链
    └── chapter-XX-*/
        ├── README.md          ← 章导读（症状、小节索引、对应主书章节、HFT 关联）
        ├── notes/             ← 按主题拆分的深度笔记
        └── code/              ← 可跑 demo（真实输出与踩坑记录）
```

与 [05.6-kernel-debugging](../05.6-kernel-debugging/) · [03-linux-userspace-api](../03-linux-userspace-api/) 同一套约定。

---

## 全书章节（symptom/ · 7 章 · 问题类型驱动）

| 章 | 标题 | 问题类型 | 对应主书章节 | 读/跳 | 目录 |
|----|------|----------|--------------|-------|------|
| 1 | 排错方法论与工具选型 | （元层） | 书 Ch8 / Ch18 / Ch1 | 🔴 精读 | [chapter-01-methodology](./symptom/chapter-01-methodology/) |
| 2 | 崩溃类：段错误与栈破坏 | crash | 书 Ch1 / Ch5 / Ch6 / Ch11 | 🔴 精读 | [chapter-02-crash](./symptom/chapter-02-crash/) |
| 3 | 内存类：越界 / 泄漏 / UAF | memory | 书 Ch2 / Ch3 / Ch10 / Ch14 | 🔴 精读 | [chapter-03-memory](./symptom/chapter-03-memory/) |
| 4 | 并发类：数据竞争与死锁 | concurrency | 书 Ch7 / Ch8.4 | 🔴 精读 | [chapter-04-concurrency](./symptom/chapter-04-concurrency/) |
| 5 | 行为类：系统调用与库调用追踪 | behavior | 书 Ch12.1 / Ch12.2 | 🔴 精读 | [chapter-05-behavior](./symptom/chapter-05-behavior/) |
| 6 | 性能类：热点采样（深交 06.6.5） | performance | 书 Ch12.3 / Ch12.4 | 选读 | [chapter-06-performance](./symptom/chapter-06-performance/) |
| 7 | 实战：下单程序全流程调试 | （综合） | 全书 11 个实战故事 + Ch18 | 🔴 精读 | [chapter-07-case-study](./symptom/chapter-07-case-study/) |

> 📖 上表「对应主书章节」现在有**两处落点**：`book/` 里那一章的逐小节笔记（讲原理），以及 `symptom/` 这一章的深度笔记（讲实战）。完整 18 章 ↔ 7 章双向映射见 [BOOK-MAP](./BOOK-MAP.md)；18 章 / 84 篇逐小节笔记见 [`book/README.md`](./book/README.md)。

---

## HFT 关联

| 场景 | 问题类型 | 相关章节 | 说明 |
|------|----------|----------|------|
| 交易进程段错误崩溃 | 崩溃 | Ch2 (coredump) | 线上崩溃后加载 core，`bt` 定位崩溃栈帧，反汇编定位精确指令 |
| 长跑进程 OOM / 内存越界 | 内存 | Ch3 (valgrind / ASan) | 7×24 运行慢泄漏是致命伤；ASan 抓越界、valgrind 抓泄漏 |
| 多线程竞态导致错单 | 并发 | Ch4 (TSan / gdb 多线程) | `thread apply all bt` 看全线程现场；TSan 开发期抓数据竞争 |
| 系统调用阻塞 / 多余 syscall | 行为 | Ch5 (strace) | strace 看 `read`/`recv` 阻塞点、有没有本可避免的 syscall |
| 行情处理 CPU 热点 | 性能 | Ch6 (perf) | perf 采样定位热点函数，火焰图看调用链（深入交 06.6.5） |
| 嵌入式板端远程调试 | —— | 书 Ch16 / Ch1–2 | 树莓派 5 上 gdbserver + 本地 gdb 远程 attach，见 [book/Ch16](./book/16-remote-debugging/README.md) |
| 盘前防线（别等出事再调） | 全部 | [书 Ch18](./book/18-avoid-debugging/README.md) | 编译告警清零 + ASan/UBSan/TSan 回放 + 监控告警 |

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

> **诚实边界**：偏 C++（第 4 章对象布局、第 15 章协程、第 17 章容器对纯 C 嵌入式冗余，`book/` 里标 ⚪ 跳读）；**不专门讲 TSan / UBSan / valgrind**；前 6 章 DWARF / 堆元数据 / 汇编门槛偏高，新手别从第 1 章硬啃 —— 走 [`book/README.md` 两遍法](./book/README.md)，先读各篇「先用人话说一遍」。逐章读/跳见 [BOOK-MAP](./BOOK-MAP.md)。

### 命令权威（必配，免费）

| 资料 | 定位 |
|------|------|
| [《Debugging with GDB》GNU 官方手册](https://sourceware.org/gdb/current/onlinedocs/gdb.html/) | 命令行为的最终标准；含 *C Preprocessor Macros* 章，正对本模块 [2.1 的 `-g3` 宏实验](./symptom/chapter-02-crash/notes/01-gdb-intro-build.md) |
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

### 学习路径组合

1. **系统主线（新手）**：按 [`book/README.md` 两遍法](./book/README.md) 读 Ch1→Ch18，🔴 精读 10 章（`1/3/5/6/7/8/10/12/14/18`）、🟡 选读 4 章、⚪ 跳读 C++ / 崩溃上报 / 协程 / 容器 4 章；每章配「先用人话说一遍」，别在 DWARF 上卡住。
2. **动手穿插**：每读完 book/ 一章，去 [`symptom/`](./symptom/) 对应笔记跑一遍 demo；零起点先走七篇 `0.x′` 解剖课。
3. **出问题反查**：用上面的「症状 → 章节速查」直接进 `symptom/`，不回头翻书。
4. **命令权威**：GDB 官方手册随时查；`-g` 等级与宏实验直接看 [2.1](./symptom/chapter-02-crash/notes/01-gdb-intro-build.md)。
5. **现代工具**：ASan / UBSan / TSan / valgrind 以 LLVM / 官方手册 + `symptom/` Ch3 / Ch4 为准（这正是主书的缺口，见 BOOK-MAP 第四节）。
6. **方法论与底层**：Spinellis 66 条碎片时间读，配合 [Ch1 方法论](./symptom/chapter-01-methodology/)；张银奎《软件调试》第 2 版卷 1 选读，理解 CPU 异常与断点机制（对应 [1.5 全链路](./symptom/chapter-01-methodology/notes/05-build-to-debug-pipeline.md) 的 `int3` / `ptrace`）。

> 完整链路不变：**先保证正确性（03.6 + 05.6）→ 再优化性能（06.6.5）→ 最后持续观测（06.7）**。
