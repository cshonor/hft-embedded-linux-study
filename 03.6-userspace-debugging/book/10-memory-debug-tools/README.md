# 第 10 章 内存调试工具

> **章导航**：← [第 9 章](../09-extending-gdb/README.md) · [book/ 索引](../README.md) · [第 11 章](../11-core-analyzer/README.md) →
> **本章规模**：6 个二级小节 → 6 篇笔记；0 个三级小节收进所属篇内 `###`。

---

## 这一章要解决什么

[Ch3](../03-memory-corruption/README.md) 讲了「内存会怎么坏」，这一章讲「用哪几样东西把它抓出来」。书列了三条路线：

| 工具 | 怎么用 | 代价 |
|------|--------|------|
| `MALLOC_CHECK_` | glibc 自带的环境变量，分配器自己做一致性检查 | 几乎零成本，但只能抓到「已经把堆弄坏」之后的现场 |
| **ASan** | 编译期插桩，在分配区两侧放 redzone、释放后隔离 | 约 2× 慢、内存涨，但**当场**报出越界 / UAF 的完整栈 |
| AccuTrak | 第三方内存调试工具 | 书里给了用法，社区活跃度低 |

关键心法：这些工具不是竞品，是**不同精度的滤网**。`MALLOC_CHECK_` 适合生产环境兜底，ASan 适合开发期盘前全量跑，valgrind（书没讲）适合深挖未初始化读。

### 书外补充：ASan / Valgrind / heaptrack 三件套选型（✅ 本机实测）

书里的老三件之外，现代 Linux 内存调试的日常主力是这三件——分工如下：

| 工具 | 介入方式 | 运行开销 | 最擅长 | 局限 |
|---|---|---|---|---|
| **ASan** | 编译期插桩 `-fsanitize=address` | 约 2× | 越界（堆/栈/全局）、UAF、Use-After-Return、泄漏（LSan） | 要重编；内存占用大，嵌入式目标板跑不动时在 x86 宿主机复现 |
| **Valgrind（Memcheck）** | 动态二进制插桩，**无需重编** | 10×–30×+ | **未初始化内存读**（独家强项）、非法读写、重复释放、泄漏 | 极慢——压测/实时场景不可用 |
| **heaptrack** | 拦截分配函数 | 低（比 ASan 还轻） | **堆泄漏定位**（分配点+调用栈）、分配热点、峰值来源 | 只管堆分配统计，不抓越界/未初始化 |

**本机实测**（Ubuntu 24.04，gcc 13.3 / valgrind 3.22）：

```text
ASan 抓 p[4]=1（int[4] 越界）  → heap-buffer-overflow，含完整栈与 BuildId ✓
Valgrind 抓未初始化 int 分支   → Conditional jump or move depends on uninitialised value(s) ✓
（heaptrack 本机未装，需 sudo apt install heaptrack；形态与用法同下）
```

**选型口诀**：

- 莫名崩溃/越界/UAF → 先 **ASan**（加 `-fno-omit-frame-pointer` 栈更清）；
- 不能重编、或怀疑未初始化读 → **Valgrind**（`--leak-check=full --show-leak-kinds=all`）；
- RSS 持续上涨、想知道谁在疯狂分配 → **heaptrack**（`heaptrack ./app` 出报告）；
- 嵌入式目标板资源紧 → 宿主机 ASan/heaptrack 跑单测，板上靠 gdb + coredump + `/proc/<pid>/smaps` 轻量定位。

> 生活类比：`MALLOC_CHECK_` 是「仓库管理员月底盘点发现标签对不上」，ASan 是「每个摊位都装了红外报警，手一伸出去就响」。前者便宜但滞后，后者当场但费电。


![内存调试三件套](assets/ch10-memtools.png)
---

这一章把 Ch3 的内存损坏分类接到具体工具：glibc 自带的 MALLOC_CHECK_、ASan、AccuTrak，再给一套调查流程与实战故事。

## 官方小节清单（逐字核自清华社目录）

| 小节 | 官方标题 | 页 | 用大白话说是什么 | 笔记 |
|------|----------|-----|------------------|------|
| 10.1 | ptmalloc's `MALLOC_CHECK_` | 208 | glibc 环境变量，堆一致性检查 | [10.1 篇](./10.1-ptmallocs-MALLOC_CHECK_.md) |
| 10.2 | Google Address Sanitizer | 212 | **本章重点**：ASan 用法与报告 | [10.2 篇](./10.2-Google-Address-Sanitizer.md) |
| 10.3 | AccuTrak | 213 | 另一个内存调试工具 | [10.3 篇](./10.3-AccuTrak.md) |
| 10.4 | 有效地调试内存损坏 | 225 | 工具怎么组合成调查流程 | [10.4 篇](./10.4-有效地调试内存损坏.md) |
| 10.5 | 实战故事 6：内存管理器的崩溃问题 | 228 | 真实案例（症状 / 分析和调试） | [10.5 篇](./10.5-实战故事-6内存管理器的崩溃问题.md) |
| 10.6 | 本章小结 | 235 | —— | [10.6 篇](./10.6-本章小结.md) |

> **本层规范**：一个官方二级小节 = 一篇独立笔记；三级小节（`X.Y.Z`）不单开文件，作为所属篇内 `###`；本章「小结 / 实战故事」也照常单开一篇。
> **诚实边界**：小节号与页码来自官方目录，笔记内容是「这一节在解决什么问题」的导读，**不是原书正文复述**；书里的案例、命令输出、截图请看纸书。

## 自查清单（读完本章能回答什么）

1. MALLOC_CHECK_ 拦得住哪一类、拦不住哪一类？
2. ASan 为什么需要重编？
3. ASan / valgrind / UBSan / LSan 怎么选？
4. 工具报了之后第一步该做什么？

## 和 `symptom/` 已有笔记怎么对上

| 想深入 | 去哪篇 |
|--------|--------|
| ASan 报告四段式逐行拆（零起点） | [3.0′ 第一次读 ASan 报告](../../symptom/chapter-03-memory/notes/00-first-asan-report.md) |
| ASan 的 redzone / shadow / 旗标 | [3.2 AddressSanitizer](../../symptom/chapter-03-memory/notes/02-addresssanitizer.md) |
| valgrind memcheck（书没系统讲的那块） | [3.1 valgrind memcheck](../../symptom/chapter-03-memory/notes/01-valgrind-memcheck.md) |
| UBSan（书没设专章） | [3.3 UBSan](../../symptom/chapter-03-memory/notes/03-undefinedbehaviorsanitizer.md) |
| 书 `10.5` 故事 6 的对照 | [3.0′](../../symptom/chapter-03-memory/notes/00-first-asan-report.md)、[BOOK-MAP 第三节](../../BOOK-MAP.md) |
| 泄漏实战（书 Ch14） | [7.4 泄漏 / valgrind](../../symptom/chapter-07-case-study/notes/04-leak-valgrind.md) |

---

## HFT / 嵌入式关联（章级）

- **盘前全量跑 sanitizer 是低成本高收益**：把 ASan + UBSan + TSan 各跑一遍构建，几分钟就能拦掉一类会让盘中静默出错的 bug。这比事后从 core 反推便宜得多。
- **生产环境不宜挂 ASan**（2× 慢、内存开销），但可以在灰度实例挂 `MALLOC_CHECK_=3` 做兜底，或保留带符号 ELF 供 core 分析。
- **嵌入式裸机没有 glibc / ASan runtime**：`MALLOC_CHECK_` 和 ASan 都用不上，只能靠 MPU / 硬故障捕获 + 静态分配 + 自定义堆的哨兵字节，机制相同、工具不同。

---

## 本章可运行实验（本轮未实跑，需在 Linux / Pi 5 上验证）

`tool_probe.c`（同一个越界，三种工具三种反应）：

```c
#include <stdio.h>
#include <stdlib.h>
int main(void) {
    char *p = malloc(16);
    p[16] = 'X';
    printf("still alive\n");
    free(p);
    return 0;
}
```

```bash
gcc -g -O0 -o tool_plain tool_probe.c && ./tool_plain
MALLOC_CHECK_=3 ./tool_plain
gcc -g -O0 -fsanitize=address -o tool_asan tool_probe.c && ./tool_asan 2>&1 | head -25
gcc -g -O0 -o tool_vg tool_probe.c && valgrind --tool=memcheck ./tool_vg 2>&1 | grep -A3 "Invalid write"
```

| 预期现象 | 说明 |
|----------|------|
| 裸跑打印 `still alive`（或 `free()` 时崩） | 症状延迟，看不到写坏的那一刻 |
| `MALLOC_CHECK_=3` 在 `free` 附近 abort | 分配器发现堆不一致，但没给「谁写的」 |
| ASan 输出 `heap-buffer-overflow` + 写栈 + 分配栈 | 当场定位，含完整调用链 |
| valgrind 输出 `Invalid write of size 1` + 位置 | 精确，但慢 |

**验证路径**：Linux / Pi 5；Mac 本机无 gcc / valgrind，本轮未实跑。
**翻车点**：ASan 与 valgrind **不要同时挂**（都改内存布局）；`MALLOC_CHECK_` 是 glibc 特性，musl / 嵌入式 libc 无此变量；ASan 默认 exit code 1 并继续，`ASAN_OPTIONS=halt_on_error=1` 可让它立刻停。

---

> 各小节篇里的「代码自测」是**概念自测题**；上面这份可运行 C 实验是**章级共享**的，避免同一份代码在每篇里重复。

## 衔接

下一章 [Ch11 Core Analyzer](../11-core-analyzer/README.md) 是 🟡 选读：作者自研的 core 分析工具，讲「在 core 里怎么搜谁还指着这块内存」。思路值得学，工具不必照搬——本模块用 gdb `x/` 达成同类目的。

---

## 章级 Q&amp;A

<details>
<summary>本章剩余 Q&amp;A（未归入具体小节）</summary>

**Q1：有了 ASan，还需要 `MALLOC_CHECK_` 和 valgrind 吗？**
需要。ASan 不查**未初始化读**（那是 valgrind / MSan 的活），也不适合挂生产。三者覆盖的是不同格子，见 [Ch3 选型速记表](../../symptom/chapter-03-memory/)。

**Q3：ASan 报告里「allocated by thread T0 here」和「freed by thread T0 here」有什么用？**
UAF 时这两段分别告诉你「这块内存哪来的」和「谁提前放了」，中间夹着的访问就是 bug。会读这四段，基本不用再猜，见 [3.0′](../../symptom/chapter-03-memory/notes/00-first-asan-report.md)。

</details>

- [book/ 全书索引与两遍法](../README.md) · [两层导航与双向映射](../../BOOK-MAP.md) · [按症状查](../../symptom/)
