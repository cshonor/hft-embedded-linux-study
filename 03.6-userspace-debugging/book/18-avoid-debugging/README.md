# 第 18 章 尽量不要调试程序（书 p295–298）

> 📖 主书《高效 C/C++ 调试》· 严琦（Michael Yan）、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717
> **章导航**：← [第 17 章](../17-containers/README.md) · [book/ 索引](../README.md) · **全书收官**
> **读/跳**：🔴 精读 · 这一章是主线地基，建议按小节顺序读完并跑对应 demo。 · 对应按症状层：[symptom/chapter-01-methodology](../../symptom/chapter-01-methodology/)
> **本章规模**：5 个二级小节 → 5 篇笔记；2 个三级小节收进所属篇内 `###`。

---

## 这一章要解决什么

前面 17 章都在教「着火了怎么灭火」：怎么抓 core、怎么读 ASan 报告、怎么分诊、怎么 attach。**这章反过来问：能不能压根不着火？**

> 生活类比：烟雾报警器（编译器警告）、自动喷淋（sanitizer）、逃生图与值班表（日志与监控）、防火材料（编码规范）。 firefighters 再专业，也不如房子不烧起来。

书只有 4 页，没讲任何新工具，却是全书最该读的一章 —— 因为它把前面所有工具**从「事后抢救」改组成「事前防线」**：

| 书里的小节 | 翻译成 03.6 的动作 |
|------------|--------------------|
| `18.1 借助编译器来提前发现错误` | `-Wall -Wextra -Werror` + CI 里跑 ASan/UBSan/TSan/LSan |
| `18.2 编写简短的实验代码` | [1.3 最小复现](../../symptom/chapter-01-methodology/notes/03-minimal-reproducer.md)：验证一个 API 假设写 20 行，别在 20 万行里猜 |
| `18.3 日志和监控` | 知道「什么时候开始调」，而不是事后靠猜 |
| `18.4 遵循最佳编码实践` | 单一出口释放、所有权明确、断言别带副作用 |

这也正是本模块标它 🔴 精读的理由：**它是 Ch1 方法论与 Ch3「盘前防线」的思想源头**。

---

全书收官。前 17 章讲「出事之后怎么查」，这一章讲「怎么让事别出」——编译器、最小实验、日志监控、编码实践。对应 HFT 盘前防线与 symptom/Ch1 方法论。

## 官方小节清单（逐字核自清华社目录）

| 小节 | 官方标题 | 页 | 用大白话说是什么 | 笔记 |
|------|----------|-----|------------------|------|
| 18.1 | 借助编译器来提前发现错误 | 295 | 编译告警 + 静态检查，把错误拦在编译期 | [18.1 篇](./18.1-借助编译器来提前发现错误.md) |
| 18.2 | 编写简短的实验代码 | 295 | 用最小代码验证假设 | [18.2 篇](./18.2-编写简短的实验代码.md) |
| 18.3 | 日志和监控 | 296 | 让系统自己告诉你「现在不对」 | [18.3 篇](./18.3-日志和监控.md) |
| 18.4 | 遵循最佳编码实践 | 297 | 编码规范减少整类 bug | [18.4 篇](./18.4-遵循最佳编码实践.md) |
| 18.5 | 本章小结 | 298 | —— | [18.5 篇](./18.5-本章小结.md) |
| 18.3.1 | 日志 | 296 | 分级、结构化、可关 | ↳ 并入 [18.3 篇](./18.3-日志和监控.md) |
| 18.3.2 | 监控 | 297 | 指标与告警 | ↳ 并入 [18.3 篇](./18.3-日志和监控.md) |

> **本层规范**：一个官方二级小节 = 一篇独立笔记；三级小节（`X.Y.Z`）不单开文件，作为所属篇内 `###`；本章「小结 / 实战故事」也照常单开一篇。
> **诚实边界**：小节号与页码来自官方目录，笔记内容是「这一节在解决什么问题」的导读，**不是原书正文复述**；书里的案例、命令输出、截图请看纸书。

## 自查清单（读完本章能回答什么）

1. 编译告警清零为什么是第一条防线？
2. 最小实验代码的边界是什么？
3. 监控和调试的分工是什么？
4. 为什么 assert 不能带副作用？

## 和 `symptom/` 已有笔记怎么对上

| 想深入 | 去哪篇 |
|--------|--------|
| 分诊：先判断是哪类问题、该上哪个工具 | [1.1 问题分类](../../symptom/chapter-01-methodology/notes/01-problem-taxonomy.md) · [1.2 症状到工具](../../symptom/chapter-01-methodology/notes/02-symptom-to-tool.md) |
| 最小复现 / 假设验证 / 完整流程 | [1.3 最小复现](../../symptom/chapter-01-methodology/notes/03-minimal-reproducer.md) · [1.4 调试流程](../../symptom/chapter-01-methodology/notes/04-debugging-process.md) |
| 盘前跑 sanitizer 的完整动作 | [3.0′ 第一次读 ASan 报告](../../symptom/chapter-03-memory/notes/00-first-asan-report.md) · [3.2 ASan](../../symptom/chapter-03-memory/notes/02-addresssanitizer.md) · [3.3 UBSan](../../symptom/chapter-03-memory/notes/03-undefinedbehaviorsanitizer.md) · [4.3 TSan](../../symptom/chapter-04-concurrency/notes/03-threadsanitizer.md) |
| `-DNDEBUG` / `<optimized out>` 的坑 | [2.7 Debug vs Release](../../symptom/chapter-02-crash/notes/07-debug-vs-release-build.md) · [书 Ch5](../05-optimized-binary/README.md) |
| 从编译到调试信息的全链路 | [1.5 全流程](../../symptom/chapter-01-methodology/notes/05-build-to-debug-pipeline.md) · [书 Ch1](../01-debug-symbols/README.md) |
| 把前六章串成一次完整闭环 | [7.0′ 第一次全流程调试](../../symptom/chapter-07-case-study/notes/00-first-full-debug.md) · [Ch7 实战索引](../../symptom/chapter-07-case-study/) |
| 回归防线：分治 / `git bisect` / 保留调试历史 | [书 Ch8](../08-more-debugging-methods/README.md) `8.2` / `8.3` |

---

## 书里没讲、本模块补了什么

| 缺口 | 补位 |
|------|------|
| **`-Werror` 在遗留代码里怎么渐进接入** | 书 `18.1` 只说「用编译器」；本模块给「新增文件先开」的落地口径 |
| **`clang-tidy` / `cppcheck` 静态分析** | 书未列工具名 |
| **CI 里的 sanitizer 矩阵** | ASan / UBSan / TSan / LSan 各自旗标与互斥关系（TSan 不能与 ASan 同跑），见 Ch3 / Ch4 笔记 |
| **HFT 无锁日志 / 编译期开关** | 书 `18.3.1` 是通用服务端视角；低延迟路径不能用 `printf` |
| **「修复后加回归防线」这一步** | 本模块把 Ch1 分诊树补成闭环，书 4 页没展开 |
| **三工具选型速记表与真实报告逐行读** | [3.1–3.3](../../symptom/chapter-03-memory/) 全部是书里没有的实战内容 |

---

## HFT / 嵌入式关联（章级）

- **HFT 盘前 Checklist（本章的直接落地）**：编译告警清零 → ASan/UBSan/TSan 在**回放环境**跑一遍 → 用历史行情回放验证 p99 → 检查日志开关处于生产档 → 确认监控与风控告警可用。交易时段只做旁路观测，不 attach、不打断（[Ch16](../16-remote-debugging/README.md)、[Ch17](../17-containers/README.md)）。
- **「尽量不要调试」在 HFT 是硬约束，不只是建议**：核心路径禁用运行时 `malloc`（同时消灭泄漏与分配毛刺，见 [Ch14](../14-memory-leaks/README.md)）、定长数据结构、无锁 ring buffer、断言只表达不变式不带副作用。
- **嵌入式 Release 固件**：不带 `.debug_*`（不占 Flash，见 [4.4 ELF 与 DWARF](../../../01.7-platform-toolchain/04-linux-gnu/4.4-ELF与DWARF.md)），但**保留 build-id 与独立存档的符号文件**，现场出事时符号化仍可做（[Ch13](../13-crash-reporting/README.md)）。
- **监控的嵌入式形态**：看门狗、复位原因寄存器、环形日志区 —— 没有 K8s 那套，但「知道何时开始调」的思路完全一致。

---

## 本章可运行实验（本轮未实跑，需在 Linux / Pi 5 上验证）

`defense_probe.c`：一次演示三条防线 —— 编译告警、assert 副作用在 `-DNDEBUG` 下消失、sanitizer 在 CI 里抓出两类问题。

```c
#include <stdio.h>
#include <assert.h>
static int side_effect(void) { static int n = 0; return ++n; }
int main(void) {
    int idx = -1;
    unsigned int len = 8;
    if (idx < (int)len) printf("in range\n");
    assert(side_effect() > 0);
    printf("side_effect=%d\n", side_effect());
    int a[4] = {0, 1, 2, 3};
    printf("a[4]=%d\n", a[4]);
    return 0;
}
```

```bash
gcc -g -O0 -Wall -Wextra -Wconversion -Werror -o defense_probe defense_probe.c
gcc -g -O0 -DNDEBUG -o defense_release defense_probe.c && ./defense_release
gcc -g -O0 -fsanitize=address,undefined -o defense_asan defense_probe.c && ./defense_asan
```

| 预期现象 | 说明 |
|----------|------|
| 第一条命令 `-Werror` 编译失败，报 `comparison of integer expressions of different signedness` | 书 `18.1`：编译期就拦下符号/无符号比较 |
| `-DNDEBUG` 版里 `side_effect()` 只被调用一次 | `assert` 里的调用随 `-DNDEBUG` 整个消失 → 书 `18.4` 最关键的坑 |
| ASan/UBSan 版报 `stack-buffer-overflow` 于 `a[4]` | 盘前防线：越界在 CI 里就暴露，不用等现场 core |
| 去掉 `-Werror` 单独编，程序「看似正常」 | 对照：没有防线的版本把两类 bug 都放过去了 |

**验证路径**：Linux / Pi 5（gcc 14 / clang 19）；Mac 用 micromamba `cdev` 环境 clang 亦可。本轮**未实跑**。
**翻车点**：① `assert` 里放 IO / 状态更新，Release 行为与 Debug 不一致（对照 [2.7](../../symptom/chapter-02-crash/notes/07-debug-vs-release-build.md)）；② ASan 与 TSan **不能同时**开，要分两次 CI job；③ `-Werror` 直接套到遗留代码会炸成一片，按「新增文件先开」渐进；④ 生产日志别照搬 `printf`，低延迟路径要用编译期开关 + 无锁缓冲。

---

> 各小节篇里的「代码自测」是**概念自测题**；上面这份可运行 C 实验是**章级共享**的，避免同一份代码在每篇里重复。

## 衔接



- [book/ 全书索引与两遍法](../README.md) · [两层导航与双向映射](../../BOOK-MAP.md) · [按症状查](../../symptom/)
