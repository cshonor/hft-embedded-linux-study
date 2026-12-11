# 《高效 C/C++ 调试》逐小节笔记（book/ · 新手系统主线）

> 📖 **主书**：《高效 C/C++ 调试》· 严琦（Michael Yan）、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717 · 定价 99 元 · 正文 18 章 + 附录 A/B/C，目录止于 p309
> **章节号 / 小节号 / 页码**逐字核自[清华社官方目录页](https://www.tup.tsinghua.edu.cn/booksCenter/bookcatalog?id=10204101)；书目信息核自[官方图书详情页](https://www.tup.tsinghua.edu.cn/booksCenter/book_10204101.html)
> **这一层是「按书读」**：从 Ch1 到 Ch18 顺序读，一章一目录、一个知识点一篇。**另一层是「按症状查」**：[`../symptom/`](../symptom/) 下 7 章 37 篇深度笔记 + 7 套 `code/` 实验（18 个 C demo），出问题时反查工具。两层怎么对上见 [BOOK-MAP](../BOOK-MAP.md)。

---

## 本层的文件规范（和仓库里其它书的笔记一致）

```
book/
├── README.md                ← 本文件：全书索引 + 规范 + 进度表 + 两遍法 + 配套书目
├── NN-slug/                 ← 一章一目录，NN 跟书章号
│   ├── README.md            ← 章导航：官方小节清单 + 页码 + 与书的差异 + 自查清单 + 章级实验
│   └── X.Y-小节名.md        ← 一个官方二级小节 = 一篇独立笔记
└── ...（共 18 个章目录）
```

三条硬规则：

1. **二级小节（`X.Y`）= 一个文件**，首行标题就是 `# X.Y 小节名`；
2. **三级小节（`X.Y.Z`）不单独开文件**，作为所属篇内的 `###` 标题（通常半页纸，单开会变空壳）；
3. 章的「本章小结」「实战故事」「技巧和注意事项」也是二级小节，**照样单开一篇**。

小节编号、标题、页码全部从官方目录逐字抄录，**不自编**；章导航里保留完整 `X.Y` / `X.Y.Z` 清单与页码，方便拿着纸书对照。

**规模**：18 个章目录 · **84 篇逐小节笔记** · 68 个三级小节并入所属篇 · 附录 A/B/C 全跳。

---

## 18 章索引（官方标题 + 页码 + 读/跳）

| 章 | 官方标题 | 页 | 读/跳 | 章目录 | 本篇数 | 对应 `symptom/` |
|----|----------|-----|-------|--------|--------|-----------------|
| 1 | 调试符号和调试器 | 1 | 🔴 精读 | [01-debug-symbols/](./01-debug-symbols/README.md) | 5 篇 | Ch2 崩溃 `2.1`/`2.2`、Ch1 `1.5` |
| 2 | 堆数据结构 | 29 | 🟡 选读 | [02-heap-structures/](./02-heap-structures/README.md) | 3 篇 | Ch3 `3.1`/`3.2` |
| 3 | 内存损坏 | 43 | 🔴 精读 | [03-memory-corruption/](./03-memory-corruption/README.md) | 5 篇 | Ch3 全章、Ch2 `2.6` |
| 4 | C++ 对象布局 | 69 | ⚪ 跳读 | [04-object-layout/](./04-object-layout/README.md) | 5 篇 | 无（服务 `../../04-cpp/`） |
| 5 | 优化后的二进制 | 102 | 🔴 精读 | [05-optimized-binary/](./05-optimized-binary/README.md) | 6 篇 | Ch2 `2.7`、Ch6 `6.1` |
| 6 | 进程镜像 | 142 | 🔴 精读 | [06-process-image/](./06-process-image/README.md) | 4 篇 | Ch2 `2.4`–`2.6`、Ch5 `5.3` |
| 7 | 调试多线程程序 | 171 | 🔴 精读 | [07-multithreaded-debugging/](./07-multithreaded-debugging/README.md) | 6 篇 | Ch4 全章 |
| 8 | 更多调试方法 | 180 | 🔴 精读 | [08-more-debugging-methods/](./08-more-debugging-methods/README.md) | 5 篇 | Ch1 全章、Ch4 `4.2` |
| 9 | 拓展调试器能力 | 193 | 🟡 选读 | [09-extending-gdb/](./09-extending-gdb/README.md) | 3 篇 | Ch2 `2.0`（能力边界） |
| 10 | 内存调试工具 | 207 | 🔴 精读 | [10-memory-debug-tools/](./10-memory-debug-tools/README.md) | 6 篇 | Ch3 `3.2`、Ch7 `7.4` |
| 11 | Core Analyzer | 236 | 🟡 选读 | [11-core-analyzer/](./11-core-analyzer/README.md) | 3 篇 | Ch2 `2.6`（gdb `x/` 同类思路） |
| 12 | 更多调试工具 | 247 | 🔴 精读 | [12-more-debug-tools/](./12-more-debug-tools/README.md) | 7 篇 | Ch5 全章、Ch6 全章 |
| 13 | 崩溃发送机制 | 265 | ⚪ 跳读 | [13-crash-reporting/](./13-crash-reporting/README.md) | 4 篇 | Ch2 `2.4`（本地 core） |
| 14 | 内存泄漏 | 269 | 🔴 精读 | [14-memory-leaks/](./14-memory-leaks/README.md) | 4 篇 | Ch3 `3.1`、Ch7 `7.4` |
| 15 | 协程 | 276 | ⚪ 跳读 | [15-coroutines/](./15-coroutines/README.md) | 4 篇 | 无（服务 `../../04-cpp/`） |
| 16 | 远程调试 | 284 | 🟡 选读 | [16-remote-debugging/](./16-remote-debugging/README.md) | 3 篇 | Ch1 `1.0`、Pi 5 + gdbserver |
| 17 | 容器世界 | 288 | ⚪ 跳读 | [17-containers/](./17-containers/README.md) | 6 篇 | 无（转 `../../06.7-bpf-observability/`） |
| 18 | 尽量不要调试程序 | 295 | 🔴 精读 | [18-avoid-debugging/](./18-avoid-debugging/README.md) | 5 篇 | Ch1 `1.1`/`1.3`/`1.4`、Ch3 盘前防线 |
| 附录 A/B/C | 调试混合语言 / Windows x86 / C++ coroutine | 299/301/309 | ⚪ 全跳 | —— | 0 | 附录 B 可对照 `../../01.7-platform-toolchain/03-macos-xcode/3.3-实测lldb.md` |

**统计**：🔴 精读 **10 章**（`1/3/5/6/7/8/10/12/14/18`）· 🟡 选读 **4 章**（`2/9/11/16`）· ⚪ 跳读 **4 章**（`4/13/15/17`）· 附录全跳。合计 18 章。

### 进度表

| 批次 | 章 | 状态 |
|------|----|------|
| 全部 18 章 | Ch1–Ch18 | ✅ 已按官方小节拆完，章导航 + 逐小节笔记齐全，链接校验 0 失效 |

---

## 先说清楚两个文件夹的分工

| | `book/`（本层） | `symptom/`（另一层） |
|---|---|---|
| 组织方式 | **按书 1–18 章**，一章一目录、按官方小节拆篇 | **按症状 / 问题类型**，7 章 |
| 什么时候用 | **新手系统性从头学**，或拿着书找对应小节 | 程序崩了 / 慢了 / 卡了，反查该上哪个工具 |
| 内容形态 | 逐小节导读 + 知识点拆解 + 坑点表 + 概念自测 | 逐工具实战 + 真实输出逐行注释 + 可跑 demo |
| 依赖 | 不要求先会 gdb；每篇都有「先用人话说一遍」 | 部分 `0.x′` 篇是零起点，其余默认会编译运行 |

> **为什么分成两个文件夹**：书按「底层机制 + 工具」组织，适合系统学；但真正出 bug 时人脑是按「症状」想的（崩了 / 内存涨 / 卡住），不是按「DWARF 格式」想的。两根轴都保留，谁也不删。

---

## 新手怎么读这一层（两遍法）

书前 6 章是 DWARF / 堆元数据 / 汇编 / 进程镜像，门槛偏高；**别指望第一遍就全懂**，按这个顺序走：

1. **第一遍（顺序，建立地图）**：Ch1 → Ch2 → Ch3 → **跳 Ch4** → Ch5 → Ch6 → Ch7 → Ch8 → Ch9 → Ch10 → Ch11 → Ch12 → **跳 Ch13** → Ch14 → **跳 Ch15** → Ch16 → **跳 Ch17** → Ch18。每篇先读「先用人话说一遍」和「书这一节讲什么」，看不懂的自测题先跳过，不要卡住。
2. **动手穿插**：每读完一章，去 `../symptom/` 里对应笔记跑一遍 demo。书讲「是什么」，demo 讲「长什么样」。
3. **第二遍（带着症状回查）**：等真的遇到段错误 / 内存涨 / 卡死，再回来读 Ch1（为什么 gdb 能看行号）、Ch6（core 里存了什么）、Ch3（内存损坏分类），这时原理不再是天书。
4. **收口**：Ch8 + Ch18 是方法论，配合 [Ch1 方法论](../symptom/chapter-01-methodology/) 的分诊动作；ASan/UBSan/TSan 这些书没讲的工具，仍以 LLVM 官方文档 + `../symptom/chapter-03-memory/` 为准。

> ⚠️ **诚实边界**：这 84 篇是**按官方目录小节结构写的「逐小节导读 + 概念笔记」**，不是书的正文复述。书里的具体案例、命令输出、截图请看纸书；本层负责把「这一节在讲什么、为什么重要、和我已经写的笔记怎么接」讲清楚，并补上书里没有的现代工具与嵌入式口径。可运行的 C 实验按章收在章导航里（本轮未实跑），各小节篇里是概念自测题。

---

## 配套参考书（你问的那几本，名字都在这）

| 层 | 资料 | 定位 |
|----|------|------|
| **主书** | 《高效 C/C++ 调试》 | 本层 18 章的依据 |
| **命令权威** | **《Debugging with GDB》**（GNU 官方手册，[sourceware](https://sourceware.org/gdb/current/onlinedocs/gdb.html/)） | ⚠️ 准确书名是 *Debugging with **GDB***，不是《Debugging with GNU》。含 *C Preprocessor Macros* 章，正对 [1.1 调试符号](./01-debug-symbols/1.1-调试符号.md) 的 `-g3` 宏实验 |
| 命令权威 | LLVM ASan / UBSan / TSan / libFuzzer 官方文档 | 书 2024 年出版仍没覆盖的工具，旗标与报告格式以官方为准 |
| 命令权威 | valgrind / strace / perf / rr 官方手册 | 各自命令权威 |
| **新手教程** | Matloff & Salzman《The Art of Debugging with GDB, DDD, and Eclipse》（中译《软件调试的艺术》） | 书单里唯一标「新手第一本 gdb 实操」的；2008 年，DDD/Eclipse 已过时，只取 gdb 部分 |
| **方法论** | Spinellis《Effective Debugging: 66 Specific Ways to Debug Software and Systems》 | 你提到的 effective debug；8 章 66 条，最利于建立分诊思维 |
| 底层原理 | 张银奎《软件调试》**第 2 版卷 1《硬件基础》**（人邮 2018） | CPU 异常 / 断点机制；⚠️ 第 1 版以 Windows/WinDBG 为主线，别买错 |
| 辅读 | 《Writing Solid Code》《C++ Concurrency in Action》《High-Performance C++》/《Optimized C++》 | 非调试专著，按需查 |
| 待核 | 《C/C++ 代码调试的艺术》 | 未核到出版信息，不作为推荐依据 |
| **已下架** | 《Advanced Linux Debugging》 | 精确书名 + ISBN + 作者 + 出版社核查**查无此书**，旧版曾误标 ⭐ |

> ⚠️ **最容易买错的一处**：主书的原英文书稿名也叫 ***Effective Debugging***（Michael Yan），与 Spinellis 那本 **完全不是同一本书**。另外 GitHub 上 [`zhangf911/effective-debugging-zh`](https://github.com/zhangf911/effective-debugging-zh) 是英文书稿的中译，纸书由卢宪廷增补了 ASan、逆向调试、第 9 章、第 12–18 章，**在线版章节号与纸书不一致**，本层一律以纸书官方目录为准。

---

## 相关链接

- [按症状查：`symptom/` 7 章索引](../symptom/) · [模块总导读](../README.md) · [BOOK-MAP 双向映射](../BOOK-MAP.md)
- [05.6 内核调试（对照模块，按书 12 章排）](../../05.6-kernel-debugging/README.md)
