# 按症状查（symptom/ · 7 章速查与可跑 demo）

> **这一层是「按症状查」**：程序崩了 / 内存涨了 / 时对时错 / 卡住 / 太慢，直接反查该上哪个工具。
> **另一层是「按书读」**：[`../book/`](../book/) 按《高效 C/C++ 调试》官方目录 1–18 章逐小节写笔记，是新手系统主线。两层怎么对上见 [BOOK-MAP](../BOOK-MAP.md)。
> **规模**：7 章 · 37 篇深度笔记 · 7 套 `code/` 实验（18 个 C demo + 4 份真实输出 txt），每章都有 `0.x′` 零起点解剖课。

---

## 先说清楚两个文件夹的分工

| | [`book/`](../book/)（按书读） | `symptom/`（本层，按症状查） |
|---|---|---|
| 组织方式 | 书 1–18 章，官方目录顺序 | 症状 / 问题类型，7 章 |
| 什么时候用 | **新手系统性从头学**，或拿着书找笔记 | 出问题了，反查该上哪个工具 |
| 内容形态 | 逐章导读 + 概念解释 + 与深度笔记的链接 + 代码自测 | 逐工具实战 + 真实输出逐行注释 + 可跑 demo |
| 依赖 | 不要求先会 gdb；每篇都有「先用人话说一遍」 | 7 篇 `0.x′` 零起点，其余默认会编译运行 |

> **为什么两层都留**：书按「底层机制 + 工具」组织，适合系统学；但真正出 bug 时人脑是按「症状」想的（崩了 / 内存涨 / 卡住），不是按「DWARF 格式」想的。`book/` 讲「为什么」，`symptom/` 讲「现在怎么办」，谁也不删。

---

## 症状 → 章节速查

| 症状 | 问题类型 | 去哪章 |
|------|----------|--------|
| 段错误 / SIGABRT / 崩了 | 崩溃 | [Ch2 崩溃类](./chapter-02-crash/) |
| 内存持续涨 / 偶发崩 / 值莫名变 | 内存 | [Ch3 内存类](./chapter-03-memory/) |
| 结果时对时错 / 偶发死锁 | 并发 | [Ch4 并发类](./chapter-04-concurrency/) |
| 卡住 / 调了不该调的 | 行为 | [Ch5 行为类](./chapter-05-behavior/) |
| 太慢 / CPU 高 / 延迟毛刺 | 性能 | [Ch6 性能类](./chapter-06-performance/) |
| 把前六章串起来综合练 | 综合 | [Ch7 实战](./chapter-07-case-study/) |
| 不知道是哪类 | —— | [Ch1 方法论](./chapter-01-methodology/) |

---

## 7 章索引

| 章 | 标题 | 症状 | 笔记 | C demo | 对应主书章节 | 目录 |
|----|------|------|------|--------|--------------|------|
| 1 | [排错方法论与工具选型](./chapter-01-methodology/) | 不知道是哪类 | 6 | 5 | 书 8 / 18 / 1 / 16.1 | 🔴 精读 |
| 2 | [崩溃类：段错误与栈破坏](./chapter-02-crash/) | crash | 9 | 2 | 书 1 / 5 / 6 / 11 / 13 | 🔴 精读 |
| 3 | [内存类：越界 / 泄漏 / UAF](./chapter-03-memory/) | memory | 4 | 3 | 书 2 / 3 / 10 / 14 | 🔴 精读 |
| 4 | [并发类：数据竞争与死锁](./chapter-04-concurrency/) | concurrency | 4 | 2 | 书 7 / 8.4 | 🔴 精读 |
| 5 | [行为类：系统调用与库调用追踪](./chapter-05-behavior/) | behavior | 5 | 3 | 书 12.1 / 12.2 | 🔴 精读 |
| 6 | [性能类：热点采样](./chapter-06-performance/) | performance | 3 | 2 | 书 12.3 / 12.4 | 选读（深交 06.6.5） |
| 7 | [实战：下单程序全流程调试](./chapter-07-case-study/) | 综合 | 6 | 1 | 全书 11 个实战故事 + 18 | 🔴 精读 |

> 上表「对应主书章节」是**按书读那一层的坐标**：想搞懂「gdb 为什么能看行号」「core 里存了什么」，去 [`../book/`](../book/) 对应章；完整 18 章 ↔ 7 章双向映射见 [BOOK-MAP](../BOOK-MAP.md)。

---

## 🟢 零起点：七篇 `0.x′` 解剖课

没用过 gcc / 没敲过 gdb，按这条链走，每篇都是「真实输出逐行注释 + 5 道自测」，读完再进各章正文：

1. [1.0 学前 30 分钟](./chapter-01-methodology/notes/00-gcc-first-steps.md) —— gcc 逐词解剖 / 退出码 / gdb 与 strace 第一条命令
2. [2.0′ 第一次段错误](./chapter-02-crash/notes/00a-first-segfault.md) —— 从退出码 139 追到根因
3. [3.0′ 第一次读 ASan 报告](./chapter-03-memory/notes/00-first-asan-report.md)
4. [4.0′ 第一次数据竞争](./chapter-04-concurrency/notes/00-first-tsan-race.md)
5. [5.0′ 第一次 strace 实战](./chapter-05-behavior/notes/00-first-strace-trace.md)
6. [6.0′ 第一次看热点](./chapter-06-performance/notes/00-first-perf.md)
7. [7.0′ 第一次全流程实战](./chapter-07-case-study/notes/00-first-full-debug.md)

---

## 目录结构

```
symptom/
├── README.md                  ← 本文件（按症状查的索引）
└── chapter-XX-english-slug/
    ├── README.md              ← 章导读（症状、小节索引、对应主书章节、HFT 关联）
    ├── notes/                 ← 按主题拆分的深度笔记（含 0.x′ 零起点篇）
    └── code/                  ← 可跑 demo（真实输出与踩坑记录）
```

与 [模块总导读](../README.md) 里 [05.6 内核调试](../../05.6-kernel-debugging/) · [03-linux-userspace-api](../../03-linux-userspace-api/) 的「章导读 + notes/ + code/」是同一套文件约定。

---

## 怎么用这两层（推荐路径）

1. **新手系统学**：从 [`../book/README.md` 两遍法](../book/README.md) 开始，Ch1 → Ch18 顺序读；每读完一章，回到本层对应笔记**跑一遍 demo**。书讲「是什么」，demo 讲「长什么样」。
2. **出问题了**：直接用上面的「症状 → 章节速查」进本层，别从 `book/` 第 1 章开始翻。
3. **想搞懂原理**：本层某篇里遇到「为什么」，按章 README 的「对应主书章节」跳到 [`../book/`](../book/) 那一章。
4. **命令细节**：gdb / ASan / UBSan / TSan / valgrind / strace / perf 的旗标与报告格式，一律以[官方手册](../README.md#命令权威必配免费)为准，书与本层都只教思路与读法。

---

## 相关链接

- [按书读：`book/` 18 章逐小节笔记](../book/) · [模块总导读](../README.md) · [BOOK-MAP 两层导航与双向映射](../BOOK-MAP.md)
- [05.6 内核调试（对照模块，按书 12 章排）](../../05.6-kernel-debugging/README.md) · [06.6.5 性能之巅](../../06.6.5-systems-performance/) · [06.7 BPF 可观测](../../06.7-bpf-observability/)
