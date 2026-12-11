# 第 14 章 内存泄漏（书 p269–275）

> 📖 主书《高效 C/C++ 调试》· 严琦（Michael Yan）、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717
> **章导航**：← [第 13 章](../13-crash-reporting/README.md) · [book/ 索引](../README.md) · [第 15 章](../15-coroutines/README.md) →
> **读/跳**：🔴 精读 · 这一章是主线地基，建议按小节顺序读完并跑对应 demo。 · 对应按症状层：[symptom/chapter-03-memory](../../symptom/chapter-03-memory/)
> **本章规模**：4 个二级小节 → 4 篇笔记；0 个三级小节收进所属篇内 `###`。

---

## 这一章要解决什么

[Ch3 内存损坏](../03-memory-corruption/README.md) 讲的是「把别人的内存写坏了」，是**硬破坏**；这一章讲的是「自己申请了内存，用完没还」，是**慢性失血**。程序一开始好好的，跑几小时 / 几天后越来越胖，最后被 OOM 杀掉。

> 生活类比：漏水的水龙头。一次漏一滴看不出来，一晚上就一地水。难点不在「发现地上有水」，而在**分清哪些水是该漏的**。

先把最容易误判的一件事说清楚：**RSS / 内存占用一直涨 ≠ 一定是泄漏**。至少有三种「假泄漏」：

| 看起来像泄漏 | 其实是什么 | 怎么区分 |
|--------------|------------|----------|
| 缓存 / 对象池按峰值扩容后不缩 | 还持有指针，随时能释放 | 看有没有「分配点」持续单调增长 |
| `free()` 了但 RSS 不降 | glibc 把小块内存留在 arena 里不还给 OS | 看 valgrind 的 `still reachable` 与真实 RSS 曲线是否脱钩 |
| 内存碎片 | 总量够、但连续块不够，`malloc` 转去 `mmap` | 看 `mallinfo2` / `/proc/<pid>/smaps` |

所以书 `14.2 分析` 的核心动作是：**把「增长」拆成「按分配点（调用栈）聚合的增量」**，只有某个分配点的「分配数 − 释放数」单调上升，才是真泄漏。

---

Ch3 讲「把别人的内存写坏」（硬破坏），这一章讲「自己申请了没还」（慢性失血）。对应 symptom/Ch3 `3.1`、Ch7 `7.4` 的泄漏实战。

## 官方小节清单（逐字核自清华社目录）

| 小节 | 官方标题 | 页 | 用大白话说是什么 | 笔记 |
|------|----------|-----|------------------|------|
| 14.1 | 为什么RAII是基石 | 269 | 用对象生命周期自动管资源，从设计上不漏 | [14.1 篇](./14.1-为什么RAII是基石.md) |
| 14.2 | 分析 | 270 | 区分真假泄漏、定位增长来源 | [14.2 篇](./14.2-分析.md) |
| 14.3 | 调试内存泄漏 | 273 | 用工具查、按分配点聚合 | [14.3 篇](./14.3-调试内存泄漏.md) |
| 14.4 | 本章小结 | 275 | —— | [14.4 篇](./14.4-本章小结.md) |

> **本层规范**：一个官方二级小节 = 一篇独立笔记；三级小节（`X.Y.Z`）不单开文件，作为所属篇内 `###`；本章「小结 / 实战故事」也照常单开一篇。
> **诚实边界**：小节号与页码来自官方目录，笔记内容是「这一节在解决什么问题」的导读，**不是原书正文复述**；书里的案例、命令输出、截图请看纸书。

## 自查清单（读完本章能回答什么）

1. RAII 为什么能从设计上删掉一整类泄漏？
2. RSS 涨和真泄漏怎么区分？
3. valgrind 四类 lost 各是什么意思？
4. 为什么 goto cleanup / 单一出口值钱？

## 和 `symptom/` 已有笔记怎么对上

| 想深入 | 去哪篇 |
|--------|--------|
| valgrind memcheck 四类结论逐行读 | [3.1 valgrind memcheck](../../symptom/chapter-03-memory/notes/01-valgrind-memcheck.md) |
| `definitely lost` 报告怎么定位到源码行 | [3.0′ 第一次读 ASan 报告](../../symptom/chapter-03-memory/notes/00-first-asan-report.md) · [3.2 ASan](../../symptom/chapter-03-memory/notes/02-addresssanitizer.md) |
| 一个真实的多分支漏 `free` 案例 | [7.4 泄漏实战（valgrind 报告逐行读）](../../symptom/chapter-07-case-study/notes/04-leak-valgrind.md) |
| 从 core 里翻堆 / 看谁还持有指针 | [2.6 深入内存分析](../../symptom/chapter-02-crash/notes/06-analyze-corrupted-memory.md) · [书 Ch11 Core Analyzer](../11-core-analyzer/README.md) |
| 堆块本身长什么样（chunk / arena / bin） | [书 Ch2 堆数据结构](../02-heap-structures/README.md) · [01-c-language 自实现 malloc](../../../01-c-language/) |
| 最小复现 / 分治定位是哪次提交引入 | [1.3 最小复现](../../symptom/chapter-01-methodology/notes/03-minimal-reproducer.md) · [书 Ch8](../08-more-debugging-methods/README.md) `8.3.1` |

---

## 书里没讲、本模块补了什么

| 缺口 | 补位 |
|------|------|
| **LSan / `detect_leaks` 的 CI 用法** | 书 `14.3` 未提 LSan；本模块 Ch3 的 ASan 篇给出旗标与报告口径 |
| **valgrind 四类 `lost` 的中文逐行解释** | [3.1](../../symptom/chapter-03-memory/notes/01-valgrind-memcheck.md)，书只给概念 |
| **UBSan 不管泄漏、TSan 不管内存** | [3.3 UBSan](../../symptom/chapter-03-memory/notes/03-undefinedbehaviorsanitizer.md)、[4.3 TSan](../../symptom/chapter-04-concurrency/notes/03-threadsanitizer.md) 的三工具选型速记表 |
| **`free` 后 RSS 不降的 glibc arena 解释** | 书 `14.2` 未展开；本模块在 Ch2 堆数据结构里解释 ptmalloc 的 `M_MMAP_THRESHOLD` / arena 不归还 |
| **massif 堆剖析 / `smaps_rollup` 采样** | 书用自研思路，本模块给出 Linux 现成观测点 |
| **纯 C 的 RAII 替代写法** | `goto cleanup` + `__attribute__((cleanup))` + 所有权注释，书以 C++ 为主 |

---

## HFT / 嵌入式关联（章级）

- **嵌入式长跑设备最怕小泄漏**：一小时漏 4 KB，看着没事，跑三个月就是 8 MB+，在没有 swap 的板子上直接 OOM 重启。这类问题在本地跑 10 分钟测不出来，必须靠「按分配点聚合 + 加速压测」外推。
- **HFT 交易进程从设计上消除泄漏**：核心路径通常**禁止运行时 `malloc`**，改用预分配内存池 + 对象复用 + 定长 ring buffer。这样既消除泄漏，也消除分配延迟毛刺 —— 这正是 [Ch18](../18-avoid-debugging/README.md)「尽量不要调试」的思路：把整类 bug 从设计里删掉。
- **盘前防线**：ASan + LSan + UBSan 在回放环境跑一遍，是 [Ch3 盘前防线](../../symptom/chapter-03-memory/) 的标准动作；生产 Release 不带 sanitizer（开销与 `-DNDEBUG` 口径见 [书 Ch5](../05-optimized-binary/README.md)）。
- **OOM 与 cgroup**：容器 / cgroup 环境下「莫名被杀」未必是泄漏，先看 OOMKill 记录，见 [Ch17 容器世界](../17-containers/README.md)。

---

## 本章可运行实验（本轮未实跑，需在 Linux / Pi 5 上验证）

`leak_probe.c`：一个真泄漏 + 一个 `goto cleanup` 正确版对照。

```c
#include <stdio.h>
#include <stdlib.h>

static int leaky(int n) {
    char *buf = malloc(64);
    if (!buf) return 1;
    buf[0] = 'x';
    if (n > 0) return 0;
    free(buf);
    return 0;
}

static int clean(int n) {
    char *buf = malloc(64);
    int rc = 0;
    if (!buf) return 1;
    buf[0] = 'x';
    if (n > 0) { rc = 0; goto out; }
    rc = 0;
out:
    free(buf);
    return rc;
}

int main(void) {
    for (int i = 0; i < 100; i++) leaky(1);
    for (int i = 0; i < 100; i++) clean(1);
    printf("done\n");
    return 0;
}
```

```bash
gcc -g -O0 -o leak_probe leak_probe.c
valgrind --leak-check=full --show-leak-kinds=all ./leak_probe
gcc -g -O0 -fsanitize=address -o leak_asan leak_probe.c
ASAN_OPTIONS=detect_leaks=1 ./leak_asan
```

| 预期现象 | 说明 |
|----------|------|
| valgrind 报 `definitely lost: 6,400 bytes in 100 blocks` | `leaky()` 的 `n > 0` 分支提前 return 丢了 `buf`；100 × 64 = 6400 |
| `clean()` 那 100 次不产生 lost | 单一出口 `goto out` 保证每条路径都 `free` |
| LSan 报 `Direct leak of 64 byte(s) ...` 并给出 `leaky` 的分配栈 | 与 valgrind 结论一致，但快得多，适合 CI |
| `still reachable` / `still reachable` 为 0 或仅运行时库 | 用来区分「工具认为够得着」与真泄漏 |

**验证路径**：Linux / Pi 5（需 valgrind 或 clang/gcc 带 libasan）；Mac 上 valgrind 支持有限，推荐 `ASAN_OPTIONS=detect_leaks=1` 走 LSan。
**翻车点**：`-O2` 下编译器可能把未使用的 `buf` 整个优化掉，泄漏「消失」造成误判 —— 查泄漏务必 `-O0 -g`；另外 ASan 的 LSan 在某些容器里需要 `ASAN_OPTIONS=detect_leaks=1` 显式开，`ptrace`/`personality` 受限时会报 `LeakSanitizer has encountered a fatal error`。

---

> 各小节篇里的「代码自测」是**概念自测题**；上面这份可运行 C 实验是**章级共享**的，避免同一份代码在每篇里重复。

## 衔接

下一章 [Ch15 协程](../15-coroutines/README.md) 是 ⚪ 跳读（C++ 主线，服务 [04-cpp](../../../04-cpp/)）。继续实用主线请直接去 [Ch16 远程调试](../16-remote-debugging/README.md)（对上树莓派 5 + gdbserver），或跳到收官的 [Ch18 尽量不要调试程序](../18-avoid-debugging/README.md)。

---

## 章级 Q&amp;A

<details>
<summary>本章剩余 Q&amp;A（未归入具体小节）</summary>

**Q1：RSS 一直涨，是不是一定泄漏？**
不一定。先看是不是缓存/池按峰值扩容、`free` 后 glibc arena 没还给 OS、或者内存碎片。判据是「按分配调用栈聚合后，某条栈的 分配数 − 释放数 是否单调上升」，而不是看总量曲线。valgrind 的 `still reachable` 就是工具在提醒你「它还够得着，你自己判断」。

**Q2：`free()` 了为什么 RSS 不降？**
glibc 的 ptmalloc 把释放的小块留在 arena 的 bin 里以便下次复用，只有超过 `M_MMAP_THRESHOLD` 的大块（本来就是 `mmap` 来的）才会 `munmap` 直接还 OS。所以 RSS 是「进程向 OS 要过的水位」，不是「当前活着的对象大小」。堆块机制见 [书 Ch2](../02-heap-structures/README.md)。

**Q3：RAII 是 C++ 的，我写纯 C 怎么办？**
用三条等价纪律：① 函数只留一个出口，失败路径统一 `goto cleanup`；② 明确写清「谁申请、谁释放」，跨模块传递时把所有权写进注释或命名；③ 需要自动释放时可用 GCC `__attribute__((cleanup(fn)))`。本模块 [7.4 泄漏实战](../../symptom/chapter-07-case-study/notes/04-leak-valgrind.md) 就是一个「多分支 return 漏 free」的现场。

</details>

- [book/ 全书索引与两遍法](../README.md) · [两层导航与双向映射](../../BOOK-MAP.md) · [按症状查](../../symptom/)
