# Ch3 内存类：越界 / 泄漏 / use-after-free

> 🔴 精读 · 内存「越用越多」或「偶发崩」怎么办

**这一章解决什么症状**：内存持续增长、偶发崩溃、值莫名被改、未初始化读——「内存管理错误」这一类问题。内存 bug 的阴险在于：越界写、use-after-free 往往**不立即崩溃**，而是潜伏到很久之后在毫不相关的地方爆出来。

本章工具：valgrind（memcheck）动态分析、ASan/UBSan 编译期插桩——一个准但慢、一个快但需重编译。

---

## 📖 对应主书章节

> 主书《高效 C/C++ 调试》（严琦、卢宪廷 · 清华社 2024）。章节号/页码逐字核自[官方目录](https://www.tup.tsinghua.edu.cn/booksCenter/bookcatalog?id=10204101)；全局 18 章映射见 [BOOK-MAP](../../BOOK-MAP.md)。

| 书章 | 书里给什么 | 本模块怎么接 |
|------|------------|--------------|
| **Ch2** 堆数据结构 · p29 | `2.1` ptmalloc / TCMalloc / 多个堆、`2.2` 利用堆元数据 | 书讲「堆块长什么样」，本模块讲「怎么用工具抓越界」；堆布局底层补 [01-c-language 自实现 malloc](../../../01-c-language/)（顶层 README L0） |
| **Ch3** 内存损坏 · p43 | `3.1` 溢出与下溢 / 访问释放的内存 / 使用未初始化的值、`3.2` 调试内存损坏与工具箱、**实战故事 2/3** | [3.1 valgrind](notes/01-valgrind-memcheck.md)、[3.2 ASan](notes/02-addresssanitizer.md)、[3.3 UBSan](notes/03-undefinedbehaviorsanitizer.md) |
| **Ch10** 内存调试工具 · p207 | `10.2` Google Address Sanitizer、`10.3` AccuTrak、`10.5` **实战故事 6** | [3.0′ 第一次读 ASan 报告](notes/00-first-asan-report.md)（报告四段式逐行读）、3.2 |
| **Ch14** 内存泄漏 · p269 | 为什么 RAII 是基石、分析、调试内存泄漏 | 3.1 valgrind memcheck 泄漏定位、[Ch7 7.4 泄漏实战](../chapter-07-case-study/) |

> **读法**：书 **Ch3 / Ch10 / Ch14 精读**，Ch2 选读；**书没系统讲 valgrind、没有 UBSan 专章**，这三样是本模块的主场。

> **本模块额外补的**：三工具（valgrind / ASan / UBSan）选型速记表；`code/c3_1_mem_bugs.c` 五个内存错误一个程序；**`-O1` 会把 case 3 的 UAF 优化掉、exit 0、零报告**的实测（书里没有优化等级这一层）；`3.0′` 零起点 ASan 报告解剖课。

---

## 小节索引

| 小节 | 笔记文件 |
|------|----------|
| 🟢 3.0′ 第一次读 ASan 报告（零起点：退出码 0 的越界 + 报告四段式） | [00-first-asan-report.md](notes/00-first-asan-report.md) |
| 3.1 valgrind memcheck（泄漏 / 越界 / UAF 精确定位） | [01-valgrind-memcheck.md](notes/01-valgrind-memcheck.md) |
| 3.2 AddressSanitizer（ASan 快速内存错误检测） | [02-addresssanitizer.md](notes/02-addresssanitizer.md) |
| 3.3 UndefinedBehaviorSanitizer（UBSan 未定义行为） | [03-undefinedbehaviorsanitizer.md](notes/03-undefinedbehaviorsanitizer.md) |

## 工具选型速记

| 工具 | 原理 | 开销 | 需重编译 | 抓什么 |
|------|------|------|----------|--------|
| valgrind memcheck | 动态二进制翻译 + 影子内存 | 20–50× | ❌ | 越界 / UAF / 泄漏 / 未初始化值 |
| ASan | 编译期插桩 + 红区/隔离区 | ~2× | ✅ | 越界（含栈）/ UAF / 泄漏 |
| UBSan | 编译期插桩 | ~1.2× | ✅ | 有符号溢出 / 移位 / 除零等 UB |

> 分工口诀：ASan 管「地址」、valgrind 管「地址+值」（兜底）、UBSan 管「运算语义」。开发期默认 ASan+UBSan 全家桶，无源码二进制用 valgrind 定性。

---

## 可跑的 demo（`code/`）

三篇笔记共用同一批「病人」，全部在 Compiler Explorer（gcc 13.3.0）上真跑过，输出原样抄进笔记：

| 文件 | 演示什么 |
|------|----------|
| `code/c3_1_mem_bugs.c` | 五个内存错误一个程序（argv 选 1..5）：堆越界 / 栈越界 / UAF / double free / 泄漏 |
| `code/c3_2_uninit_read.c` | 未初始化读：ASan 看不见（exit 0），valgrind / MSan 才看得见 |
| `code/c3_3_ubsan_ops.c` | 四种 UBSan 能抓的 UB：溢出 / 移位（`1<<40` 实测得 **256**）/ 取负 / 除零 |

编译与期望退出码见 [`code/README.md`](code/README.md)。**注意 `-O0` 是前提**——实测 `-O1` 下 case 3（UAF）会被优化掉、exit 0、零报告。

---

## HFT 关联

- **7×24 长跑进程最怕慢泄漏**：交易进程内存缓慢增长，几周后 OOM 崩溃，`valgrind memcheck` 定位到具体分配点；
- **越界是崩溃的潜伏根因**：一块内存被写坏，可能几十万次调用后才在别处崩溃，ASan 在开发期就把它钉死；
- **valgrind 定性 → ASan 复测**：valgrind 慢但无需重编，先定性；确认后 ASan 重编译快速回归。
