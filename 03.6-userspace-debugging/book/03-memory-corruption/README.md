# 第 3 章 内存损坏（书 p43–68）

> 📖 主书《高效 C/C++ 调试》· 严琦（Michael Yan）、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717
> **章导航**：← [第 2 章](../02-heap-structures/README.md) · [book/ 索引](../README.md) · [第 4 章](../04-object-layout/README.md) →
> **读/跳**：🔴 精读 · 这一章是主线地基，建议按小节顺序读完并跑对应 demo。 · 对应按症状层：[symptom/chapter-03-memory](../../symptom/chapter-03-memory/)
> **本章规模**：5 个二级小节 → 5 篇笔记；7 个三级小节收进所属篇内 `###`。

---

## 这一章要解决什么

**内存损坏 = 程序写到了不该写的地方，或者读了不该读的值**。它是 C/C++ 里最烦人的一类 bug，因为「写坏」和「崩」经常不在同一个时间、同一行代码：

- 你第 10 行把数组写穿了；
- 第 200 行的 `free()` 才因为元数据被撕坏而 abort；
- gdb 停在第 200 行，你却要回去找第 10 行。

书这一章给的是**分类学 + 调查路径**：先把损坏分成几类，再讲从现场（core / 崩溃栈 / 被破坏的内存）反推初始现场的方法。

> 生活类比：有人在仓库里把货架标签偷偷改了。当天没人发现，三天后叉车按错标签取货才撞塌货架。查事故不能只看「撞塌那一刻」，要看「标签什么时候被改的」。

首见术语：

| 术语 | 一句话 |
|------|--------|
| 溢出 / 下溢 | 写过了缓冲区末尾 / 写到了缓冲区起始之前 |
| UAF (use-after-free) | 内存已释放，还继续读写 |
| 未初始化读 | 拿了没赋值的栈/堆内存，值是上一位「住客」留下的 |
| redzone | ASan 在分配区两侧插的禁区，碰它就报错 |
| 堆损坏 vs 栈损坏 | 前者破坏 chunk 元数据、延迟发作；后者常直接踩坏返回地址 / 栈帧 |

---

这一章给内存损坏分类（溢出/下溢、UAF、未初始化读），再讲调试方法，最后两个实战故事。它是 symptom/Ch3 内存篇的原理底座。

## 官方小节清单（逐字核自清华社目录）

| 小节 | 官方标题 | 页 | 用大白话说是什么 | 笔记 |
|------|----------|-----|------------------|------|
| 3.1 | 内存是怎么损坏的 | 44 | 先给损坏分类 | [3.1 篇](./3.1-内存是怎么损坏的.md) |
| 3.2 | 调试内存损坏 | 47 | 从现场反推根因的调查流程 | [3.2 篇](./3.2-调试内存损坏.md) |
| 3.3 | 实战故事 2：神秘的字节序转换 | 55 | 真实案例（症状 / 分析调试 / 错误与有价值的点） | [3.3 篇](./3.3-实战故事-2神秘的字节序转换.md) |
| 3.4 | 实战故事 3：覆写栈变量 | 65 | 真实案例：栈被写穿 | [3.4 篇](./3.4-实战故事-3覆写栈变量.md) |
| 3.5 | 本章小结 | 68 | —— | [3.5 篇](./3.5-本章小结.md) |
| 3.1.1 | 内存溢出与下溢 | 44 | 数组 / `memcpy` 写越界 | ↳ 并入 [3.1 篇](./3.1-内存是怎么损坏的.md) |
| 3.1.2 | 访问释放的内存 | 45 | UAF | ↳ 并入 [3.1 篇](./3.1-内存是怎么损坏的.md) |
| 3.1.3 | 使用未初始化的值 | 46 | 拿垃圾值当真值用 | ↳ 并入 [3.1 篇](./3.1-内存是怎么损坏的.md) |
| 3.2.1 | 初始调查 | 49 | 先看什么：崩溃类型、地址、附近内存 | ↳ 并入 [3.2 篇](./3.2-调试内存损坏.md) |
| 3.2.2 | 内存调试工具 | 53 | 工具选型 | ↳ 并入 [3.2 篇](./3.2-调试内存损坏.md) |
| 3.2.3 | 堆与栈内存损坏对比 | 53 | 两类现场的判别特征 | ↳ 并入 [3.2 篇](./3.2-调试内存损坏.md) |
| 3.2.4 | 工具箱 | 54 | 常用手法清单 | ↳ 并入 [3.2 篇](./3.2-调试内存损坏.md) |

> **本层规范**：一个官方二级小节 = 一篇独立笔记；三级小节（`X.Y.Z`）不单开文件，作为所属篇内 `###`；本章「小结 / 实战故事」也照常单开一篇。
> **诚实边界**：小节号与页码来自官方目录，笔记内容是「这一节在解决什么问题」的导读，**不是原书正文复述**；书里的案例、命令输出、截图请看纸书。

## 自查清单（读完本章能回答什么）

1. 溢出、下溢、UAF、未初始化读分别会在什么时候暴露？
2. 为什么内存损坏常常「崩在别的地方」？
3. ASan / valgrind / UBSan 各自拦哪一类？
4. 栈损坏和堆损坏在 core 里看起来有什么不同？

## 和 `symptom/` 已有笔记怎么对上

| 症状 / 想深入 | 去哪篇 |
|---------------|--------|
| 第一次读 ASan 报告，逐行拆四段式 | [3.0′ 第一次读 ASan 报告](../../symptom/chapter-03-memory/notes/00-first-asan-report.md) |
| 越界 / UAF / 泄漏精确定位 | [3.1 valgrind memcheck](../../symptom/chapter-03-memory/notes/01-valgrind-memcheck.md) |
| ASan 的 redzone / 报告格式 | [3.2 AddressSanitizer](../../symptom/chapter-03-memory/notes/02-addresssanitizer.md) |
| 未定义行为（`1<<40`、有符号溢出等） | [3.3 UBSan](../../symptom/chapter-03-memory/notes/03-undefinedbehaviorsanitizer.md) |
| 从 core 里 `x/` 看被写坏的内存、反推谁写的 | [2.6 深入内存分析](../../symptom/chapter-02-crash/notes/06-analyze-corrupted-memory.md) |
| 三工具（valgrind / ASan / UBSan）选型速记 | [Ch3 内存 README](../../symptom/chapter-03-memory/) |
| 可跑 demo（越界 / UAF / 未初始化） | [symptom/chapter-03-memory/code/](../../symptom/chapter-03-memory/code/) |

---

## 书里没讲、本模块补了什么

| 缺口 | 补位 |
|------|------|
| **valgrind memcheck** | 书 `3.2.2` 只列工具名，未系统讲；本模块有逐行报告解读 |
| **UBSan** | 书未设专章；[3.3](../../symptom/chapter-03-memory/notes/03-undefinedbehaviorsanitizer.md) 四种 UB 实测 |
| **`-O1` 把 UAF 优化掉**的实测 | [Ch3 README](../../symptom/chapter-03-memory/)，诚实标注「没报错 ≠ 没 bug」 |
| **零起点入口** | 书预设 C/C++ 基础；`3.0′` 从「退出码 0 的越界」讲起 |
| HFT / 嵌入式关联 | 每篇末尾的「盘前防线」与 Pi 5 远程调试口径 |

---

## HFT / 嵌入式关联（章级）

- **7×24 长跑进程的慢泄漏 / 偶发内存损坏是致命伤**：现场灭失后只能靠 core + 符号做后期分析（书 `1.4.4`），所以更要在盘前把 ASan / UBSan / valgrind 跑一遍。
- **错单往往不是逻辑错，是内存错**：某个字段被越界写改了值，下单价格/数量变成垃圾数，但程序不崩。这类「静默错误」正是 `3.1.3 使用未初始化的值` 的典型后果。
- **嵌入式 MMIO 场景**：寄存器地址写错一位不会崩，只是设备没反应；把「内存损坏」的心智模型迁移到「地址映射写错」同样适用，见 [STM32 裸机笔记](../../../01-c-language/) 里 `volatile uint32_t *` 的解释。

---

## 本章可运行实验（本轮未实跑，需在 Linux / Pi 5 上验证）

`corrupt_probe.c`（三类损坏一次看全）：

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv) {
    int mode = argc > 1 ? atoi(argv[1]) : 0;
    if (mode == 0) {
        char buf[8];
        memset(buf, 0, 8);
        buf[8] = 'X';
        printf("overflow done\n");
    } else if (mode == 1) {
        int *p = malloc(sizeof(int));
        *p = 42;
        free(p);
        printf("uaf value=%d\n", *p);
    } else {
        int x;
        printf("uninit=%d\n", x);
    }
    return 0;
}
```

```bash
gcc -g -O0 -fsanitize=address,undefined -o corrupt_probe_asan corrupt_probe.c
./corrupt_probe_asan 0     # 预期：stack-buffer-overflow
./corrupt_probe_asan 1     # 预期：heap-use-after-free
./corrupt_probe_asan 2     # 预期：UBSan 未必报，valgrind 会报 uninitialised value
gcc -g -O1 -o corrupt_probe_o1 corrupt_probe.c && ./corrupt_probe_o1 1   # 对照：可能安静通过
valgrind --tool=memcheck --track-origins=yes ./corrupt_probe_asan 2
```

| 预期现象 | 说明 |
|----------|------|
| mode 0 / 1 被 ASan 当场抓住并给出分配栈与释放栈 | redzone + quarantine 机制 |
| mode 2 需 valgrind `--track-origins` 才定位到未初始化来源 | ASan 不查未初始化读 |
| `-O1` 版 mode 1 可能 exit 0、零报告 | 优化把 UB 路径删掉了，故调试构建必须 `-O0` |

**验证路径**：Linux / Pi 5；Mac 本机无 gcc / valgrind，本轮未实跑。
**翻车点**：ASan 与 valgrind 不要同时挂（都改内存布局，会互相干扰）；UBSan 默认不终止，`-fno-sanitize-recover=all` 才让它变致命错误。

---

> 各小节篇里的「代码自测」是**概念自测题**；上面这份可运行 C 实验是**章级共享**的，避免同一份代码在每篇里重复。

## 衔接

下一章 [Ch4 对象布局](../04-object-layout/README.md) 是 C++ 专场（对齐 / 大小端 / 对象布局 / 搜索引用树），**纯 C 嵌入式主线标 ⚪ 跳读**，将来调 C++ 代码再回来。继续主线请直接去 [Ch5 优化后的二进制](../05-optimized-binary/README.md)。

---

## 章级 Q&amp;A

<details>
<summary>本章剩余 Q&amp;A（未归入具体小节）</summary>

**Q1：为什么崩溃栈看起来完全「干净」，找不到写坏内存的那行？**
因为堆损坏常延迟发作（见 [Ch2](../02-heap-structures/README.md)）。崩溃点是「第一次有人读到被破坏的元数据」，不是「写坏的那刻」。这类要靠 ASan 把延迟发作改成当场抓住，或从 core 里 `x/` 看地址模式反推。

</details>

- [book/ 全书索引与两遍法](../README.md) · [两层导航与双向映射](../../BOOK-MAP.md) · [按症状查](../../symptom/)
