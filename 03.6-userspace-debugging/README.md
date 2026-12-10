# 用户态调试（Userspace Debugging）

> **定位：** 用户态**正确性调试** — 用户态代码崩了、错了、内存泄漏了、卡死了，怎么定位根因、怎么修
> **形态：** 工具链实战模块（非单一书目）— 以 gdb / strace / valgrind / sanitizer / perf 官方手册为主干，辅以经典资料
> **组织：** **问题类型驱动**（先分类问题，再选工具）— 与 [05.6 内核调试](../05.6-kernel-debugging/) 的结构范式完全对称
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
└── chapter-XX-english-slug/
    ├── README.md              ← 章导读（标题、小节索引、HFT 关联）
    └── notes/                 ← 按主题拆分的笔记
```

与 [05.6-kernel-debugging](../05.6-kernel-debugging/) · [03-linux-userspace-api](../03-linux-userspace-api/) 同一套约定。

---

## 全书章节（7 章 · 问题类型驱动）

| 章 | 标题 | 问题类型 | 读/跳 | 目录 |
|----|------|----------|-------|------|
| 1 | 排错方法论与工具选型 | （元层） | 🔴 精读 | [chapter-01-methodology](./chapter-01-methodology/) |
| 2 | 崩溃类：段错误与栈破坏 | crash | 🔴 精读 | [chapter-02-crash](./chapter-02-crash/) |
| 3 | 内存类：越界 / 泄漏 / UAF | memory | 🔴 精读 | [chapter-03-memory](./chapter-03-memory/) |
| 4 | 并发类：数据竞争与死锁 | concurrency | 🔴 精读 | [chapter-04-concurrency](./chapter-04-concurrency/) |
| 5 | 行为类：系统调用与库调用追踪 | behavior | 🔴 精读 | [chapter-05-behavior](./chapter-05-behavior/) |
| 6 | 性能类：热点采样（深交 06.6.5） | performance | 选读 | [chapter-06-performance](./chapter-06-performance/) |
| 7 | 实战：下单程序全流程调试 | （综合） | 🔴 精读 | [chapter-07-case-study](./chapter-07-case-study/) |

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

## 📚 参考书目（辅读，非必读）

> 本模块是**工具链实战**模块，主干是 gdb / strace / valgrind / sanitizer / perf 的官方手册；以下书籍是「排错思路 + 底层原理」的辅读。
>
> ⚠️ **现实提醒**：没有一本「全能的现代 C/C++ 调试大部头」——ASan / UBSan / libFuzzer 都是 2010 年后的工具，几乎无纸质书完整覆盖，资料主要在 LLVM 官方文档、博客、论文。

### 外文原版（两类：①专门调试主题 ②高性能/系统编程书里的调试章节）

**① 专门调试主题：**

| 书目 | 范围 | 评价 |
|------|------|------|
| 《Debugging with GDB》（GNU 官方手册） | 纯用户态、Linux、C/C++；断点 / watchpoint / core dump / 多线程 / 多进程 / gdb 脚本 | 权威，一切 gdb 行为的标准；**免费网页版**；缺点是工具手册，不教分析诡异 bug（野指针、内存破坏） |
| 《Advanced Linux Debugging》⭐ | gdb / core dump / valgrind / 信号 / 栈破坏 / 段错误 / 多线程死锁；少量 ftrace | **最贴合本模块方向**（聚焦 Linux 用户态应用调试），适合嵌入式 Linux、系统 C/C++ |
| 《Writing Solid Code》（旧经典） | 从编码角度避免 bug + 调试思维 + 内存错误分析 | 偏 C、年代老、无 ASan，但排错思维至今有效 |

**② 高性能/系统编程书里的调试章节：**

| 书目 | 调试相关内容 |
|------|-------------|
| 《C++ Concurrency in Action》 | C++ 多线程死锁、数据竞争的调试与排查（质量极高，后续 C++ 多线程会用到） |
| 《High-Performance C++》 / 《Optimized C++》 | 定位内存破坏、崩溃、未定义行为，配合调试工具 |

### 中文补充

| 书目 | 定位 |
|------|------|
| 《C/C++ 代码调试的艺术》 | 国外 gdb 实践整理成中文实操，适合快速上手 |
| 张银奎《软件调试》（第 1 卷） | 底层原理：CPU 异常、断点机制 |

### 学习路径组合（建议）

1. **实操**：GDB 官方手册（网页免费），掌握 gdb 全套命令；
2. **排错思路**：《Advanced Linux Debugging》；
3. **现代工具**：ASan / UBSan 直接看 LLVM 官方文档（书本没有）；
4. **底层原理**：张银奎《软件调试》理解 CPU 异常、断点。
