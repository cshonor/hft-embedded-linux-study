# 第 2 章 堆数据结构（书 p29–42）

> 📖 主书《高效 C/C++ 调试》· 严琦（Michael Yan）、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717
> **章导航**：← [第 1 章](../01-debug-symbols/README.md) · [book/ 索引](../README.md) · [第 3 章](../03-memory-corruption/README.md) →
> **读/跳**：🟡 选读 · 了解机制与工具边界即可，遇到对应症状再回来细看。 · 对应按症状层：[symptom/chapter-03-memory](../../symptom/chapter-03-memory/)
> **本章规模**：3 个二级小节 → 3 篇笔记；3 个三级小节收进所属篇内 `###`。

---

## 这一章要解决什么

初学者容易以为 `malloc(32)` 是「向内核要 32 字节」。其实不是：**内核只按页（通常 4 KiB）给进程批地**，中间那层「把一大块地切成小块、回收、复用」的活，是用户态的**内存管理器**（glibc 的 ptmalloc、或 TCMalloc 等）在干。

既然要管，就得记账：每一块分配给你的内存前面，都藏着一小段**元数据**（这块多大、上一块多大、是不是空闲、属于哪个 arena）。这段元数据叫 **chunk header / 堆元数据**。

> 生活类比：内核是「批发土地的政府」，内存管理器是「把地划成摊位并编号的菜市场管理员」，`malloc` 返回的是「摊位门口的地址」，而管理员在摊位后面贴了张卡片写着「本摊位 32 字节、上一摊 48 字节、已租出」。你写越界写到隔壁摊位，最先被撕坏的往往是这张卡片。

首见术语：

| 术语 | 一句话 |
|------|--------|
| ptmalloc | glibc 默认的堆分配器，pthread 时代支持多 arena |
| arena | 一个独立的堆管理区，多线程各自用不同 arena 减少锁竞争 |
| chunk | 分配器管理的基本单位 = 元数据头 + 用户可用区 |
| bin | 空闲 chunk 按大小分桶存放的链表/数组，加速复用 |
| 堆元数据 | chunk 头里记录尺寸 / 标志的字段，越界写最常破坏它 |

---

这一章先把内存管理器（ptmalloc / TCMalloc）的堆块布局讲清楚，再讲怎么利用堆元数据反查。它本身不直接抓 bug，但 Ch3 / Ch10 / Ch14 全靠它打底。

## 官方小节清单（逐字核自清华社目录）

| 小节 | 官方标题 | 页 | 用大白话说是什么 | 笔记 |
|------|----------|-----|------------------|------|
| 2.1 | 理解内存管理器 | 30 | 先搞清「谁在管堆」 | [2.1 篇](./2.1-理解内存管理器.md) |
| 2.2 | 利用堆元数据 | 39 | **本章核心**：内存损坏后，怎么靠读元数据反推发生了什么 | [2.2 篇](./2.2-利用堆元数据.md) |
| 2.3 | 本章小结 | 42 | —— | [2.3 篇](./2.3-本章小结.md) |
| 2.1.1 | ptmalloc | 31 | glibc 的实现：arena、chunk、bin 怎么组织 | ↳ 并入 [2.1 篇](./2.1-理解内存管理器.md) |
| 2.1.2 | TCMalloc | 34 | 另一种分配器（线程缓存），思路差异 | ↳ 并入 [2.1 篇](./2.1-理解内存管理器.md) |
| 2.1.3 | 多个堆 | 38 | 为什么一个进程里可能有好几个堆 | ↳ 并入 [2.1 篇](./2.1-理解内存管理器.md) |

> **本层规范**：一个官方二级小节 = 一篇独立笔记；三级小节（`X.Y.Z`）不单开文件，作为所属篇内 `###`；本章「小结 / 实战故事」也照常单开一篇。
> **诚实边界**：小节号与页码来自官方目录，笔记内容是「这一节在解决什么问题」的导读，**不是原书正文复述**；书里的案例、命令输出、截图请看纸书。

## 自查清单（读完本章能回答什么）

1. malloc(32) 实际拿到的块为什么比 32 大？
2. arena / chunk / bin 各管什么事？
3. 为什么 RSS 降不下来未必是内存泄漏？
4. 堆元数据被写坏时为什么现场常常已经灭失？

## 和 `symptom/` 已有笔记怎么对上

| 想深入 | 去哪篇 |
|--------|--------|
| 用 valgrind memcheck 精确定位越界 / UAF / 泄漏 | [3.1 valgrind memcheck](../../symptom/chapter-03-memory/notes/01-valgrind-memcheck.md) |
| 用 ASan 抓越界（redzone 机制）与报告四段式 | [3.2 AddressSanitizer](../../symptom/chapter-03-memory/notes/02-addresssanitizer.md)、[3.0′ 第一次读 ASan 报告](../../symptom/chapter-03-memory/notes/00-first-asan-report.md) |
| 自己实现一个 malloc，从零理解元数据怎么摆 | [01-c-language 自实现 malloc](../../../01-c-language/)（顶层 README L0） |
| 堆 vs 栈损坏的差异实战 | [2.6 深入内存分析](../../symptom/chapter-02-crash/notes/06-analyze-corrupted-memory.md) |

---

## 书里没讲、本模块补了什么

| 缺口 | 补位 |
|------|------|
| **valgrind memcheck** | 书 Ch10 讲 `MALLOC_CHECK_` / ASan / AccuTrak，未系统讲 valgrind；[3.1](../../symptom/chapter-03-memory/notes/01-valgrind-memcheck.md) + `c3_1_mem_bugs.c` 实测 |
| **ASan 的 redzone / shadow memory 模型** | 书 `10.2` 只给用法；[3.0′](../../symptom/chapter-03-memory/notes/00-first-asan-report.md) 逐行拆报告四段式 |
| **`-O1` 会把 UAF 优化掉** | [Ch3 内存 README](../../symptom/chapter-03-memory/) 实测：case 3 在 `-O1` 下 exit 0、零报告，说明「没报错」不等于「没 bug」 |
| 零起点入口 | 书预设「有 C/C++ 基础」；[3.0′](../../symptom/chapter-03-memory/notes/00-first-asan-report.md) 从退出码 0 的越界讲起 |

---

## HFT / 嵌入式关联（章级）

- **低延迟交易系统常不用默认 ptmalloc**：改用内存池 / 定长对象池 / jemalloc / TCMalloc，减少锁竞争与分配抖动。书 `2.1.2 TCMalloc`、`2.1.3 多个堆`正好解释这类选型的动机。
- **堆元数据被写坏在 7×24 长跑进程里是致命伤**：不一定当场崩，可能在几小时后的某次 `free` 里爆 `malloc(): corrupted top size`，现场早已灭失。所以 HFT 侧更依赖「盘前 ASan/UBSan/TSan 全跑一遍」，见 [Ch18](../18-avoid-debugging/README.md)。
- **嵌入式裸机没有 glibc 堆**：`_sbrk` / 自定义堆或干脆静态分配，书里的 ptmalloc 结构不适用；但「元数据被越界写坏」这个机制完全一样。

---

## 本章可运行实验（本轮未实跑，需在 Linux / Pi 5 上验证）

`heap_probe.c`（观察「越界写不立刻崩」，以及分配器实际给的尺寸）：

```c
#include <stdio.h>
#include <stdlib.h>
#include <malloc.h>
int main(void) {
    char *p = malloc(32);
    if (!p) return 1;
    printf("usable=%zu\n", malloc_usable_size(p));
    p[32] = 'X';
    printf("wrote past 32, still alive\n");
    free(p);
    printf("freed ok\n");
    return 0;
}
```

```bash
gcc -g -O0 -o heap_probe heap_probe.c
./heap_probe
gcc -g -O0 -fsanitize=address -o heap_probe_asan heap_probe.c
./heap_probe_asan
```

| 预期现象 | 说明 |
|----------|------|
| 非 ASan 版：越界写后仍打印 `freed ok`（或 `free()` 时报错，取决于布局） | 破坏的是相邻 chunk 元数据，症状延迟出现 |
| `malloc_usable_size` ≥ 32 | 分配器按对齐 / 最小 chunk 给的实际可用尺寸 |
| ASan 版：`heap-buffer-overflow` 并给出写的位置与分配栈 | redzone 把「延迟发作」变成「当场抓住」 |

**验证路径**：Linux / Pi 5；Mac 本机无 gcc/gdb，本轮未实跑。
**翻车点**：直接读 `p[-8]` 之类去偷看 chunk 头属于**未定义行为且依赖 glibc 版本**，不要用这种方式学元数据；用 `malloc_usable_size` 和 ASan 报告才是稳定口径。

---

> 各小节篇里的「代码自测」是**概念自测题**；上面这份可运行 C 实验是**章级共享**的，避免同一份代码在每篇里重复。

## 衔接

下一章 [Ch3 内存损坏](../03-memory-corruption/README.md) 把「堆长什么样」推进到「堆怎么被写坏、怎么查」。本章是原理铺垫，若你更想先会抓 bug，直接去 Ch3 并配合 [3.0′ ASan 报告解剖课](../../symptom/chapter-03-memory/notes/00-first-asan-report.md) 也完全可行。

---

## 章级 Q&amp;A

<details>
<summary>本章剩余 Q&amp;A（未归入具体小节）</summary>

**Q1：这一章标「选读」，是不是不重要？**
不是不重要，是**顺序上可以后补**。它讲的是「为什么」，Ch3 讲的是「是什么 + 怎么抓」。新手第一遍先能抓到 bug 更有成就感，第二遍带着「ASan 的 redzone 到底插在哪」回来读这一章，理解会深得多。

**Q2：我用的是 C 不是 C++，还要看堆结构吗？**
要。`malloc` / `free` 是 C 的主场，ptmalloc 就是 glibc 的 C 分配器。书 Ch4 的 C++ 对象布局才是可以跳的那章。

**Q3：`free` 之后为什么有时还能读到原值？**
因为分配器只是把这块 chunk 标记为空闲并挂进 bin，通常不会立刻把内容清零。读到旧值纯属巧合，下次分配就被覆盖——这正是 UAF 难查的原因。

</details>

- [book/ 全书索引与两遍法](../README.md) · [两层导航与双向映射](../../BOOK-MAP.md) · [按症状查](../../symptom/)
