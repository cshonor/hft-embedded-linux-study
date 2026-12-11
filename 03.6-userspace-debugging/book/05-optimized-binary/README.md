# 第 5 章 优化后的二进制（书 p102–141）

> 📖 主书《高效 C/C++ 调试》· 严琦（Michael Yan）、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717
> **章导航**：← [第 4 章](../04-object-layout/README.md) · [book/ 索引](../README.md) · [第 6 章](../06-process-image/README.md) →
> **读/跳**：🔴 精读 · 这一章是主线地基，建议按小节顺序读完并跑对应 demo。 · 对应按症状层：[symptom/chapter-02-crash](../../symptom/chapter-02-crash/)
> **本章规模**：6 个二级小节 → 6 篇笔记；4 个三级小节收进所属篇内 `###`。

---

## 这一章要解决什么

「我本地 Debug 版跑得好好的，一上线 Release 版就崩」——这是 C/C++ 最经典的一类问题，书这一章就是专门讲它的。

原因不是编译器有 bug，而是**优化把你的源码重写了**：变量被塞进寄存器、循环被展开、函数被内联、甚至整段「编译器认为没用的代码」被删掉。源码里的第 42 行，在优化后的二进制里可能根本不存在，或者被挪到了别处。于是：

- gdb 停在「奇怪的行号」，单步跳来跳去；
- `print x` 回你一句 `<optimized out>`；
- `bt` 的栈帧比源码少好几层（内联 / 尾调用）。

> 生活类比：你按菜谱写了 10 个步骤，厨师为了出菜快，把第 3、4 步合并、把第 7 步提前、还把「尝一下味道」这步省了。菜还是那道菜，但你想逐步复盘「哪一步放多了盐」就对不上号了。

首见术语：

| 术语 | 一句话 |
|------|--------|
| `-O0` / `-Og` / `-O2` | 优化等级；`-Og` 是「为调试体验优化」的折中 |
| 内联 (inline) | 把函数体直接铺到调用处，栈帧少一层 |
| `<optimized out>` | gdb 找不到该变量的存储位置 |
| 调用约定 (calling convention) | 参数放哪个寄存器、谁清栈、返回地址在哪 |
| DWARF 行号表 | 机器指令 ↔ 源码行的映射，优化后变得不连续 |

---

这一章回答「为什么 Debug 好端端、Release 就崩」，并给出读优化后汇编与 core 的方法。正对 symptom/2.7 的实测现象。

## 官方小节清单（逐字核自清华社目录）

| 小节 | 官方标题 | 页 | 用大白话说是什么 | 笔记 |
|------|----------|-----|------------------|------|
| 5.1 | 调试版和发行版的区别 | 102 | 两种构建到底差在哪（符号、优化、断言、检查） | [5.1 篇](./5.1-调试版和发行版的区别.md) |
| 5.2 | 调试优化代码的挑战 | 106 | 为什么单步会跳、变量会消失 | [5.2 篇](./5.2-调试优化代码的挑战.md) |
| 5.3 | 汇编代码介绍 | 108 | 为读优化后代码补的最小汇编基础 | [5.3 篇](./5.3-汇编代码介绍.md) |
| 5.4 | 分析优化后的代码 | 127 | 拿着源码 + 反汇编对照定位 | [5.4 篇](./5.4-分析优化后的代码.md) |
| 5.5 | 调试优化后的代码示例 | 130 | 一个完整走查 | [5.5 篇](./5.5-调试优化后的代码示例.md) |
| 5.6 | 本章小结 | 141 | —— | [5.6 篇](./5.6-本章小结.md) |
| 5.3.1 | 寄存器 | 109 | 有哪些寄存器、各干什么 | ↳ 并入 [5.3 篇](./5.3-汇编代码介绍.md) |
| 5.3.2 | 指令集 | 111 | 常见指令怎么读 | ↳ 并入 [5.3 篇](./5.3-汇编代码介绍.md) |
| 5.3.3 | 程序汇编的结构 | 113 | 函数 / 循环 / 分支在汇编里长什么样 | ↳ 并入 [5.3 篇](./5.3-汇编代码介绍.md) |
| 5.3.4 | 函数调用习惯 | 116 | **最实用**：参数传递、栈帧、返回地址 | ↳ 并入 [5.3 篇](./5.3-汇编代码介绍.md) |

> **本层规范**：一个官方二级小节 = 一篇独立笔记；三级小节（`X.Y.Z`）不单开文件，作为所属篇内 `###`；本章「小结 / 实战故事」也照常单开一篇。
> **诚实边界**：小节号与页码来自官方目录，笔记内容是「这一节在解决什么问题」的导读，**不是原书正文复述**；书里的案例、命令输出、截图请看纸书。

## 自查清单（读完本章能回答什么）

1. -DNDEBUG 除了删 assert 还带走了什么？
2. `<optimized out>` 是 gdb 坏了还是编译器干了什么？
3. 为什么加 printf 或重编 -O0 会让 bug 消失？
4. 调用约定与栈帧在 -O2 下会怎么变？

## 和 `symptom/` 已有笔记怎么对上

| 想深入 | 去哪篇 |
|--------|--------|
| Debug vs Release 完整对照 + `-DNDEBUG` 副作用 + `-O0` 10 帧 / `-O2` 6 帧实测 | [2.7 Debug 构建 vs Release 构建](../../symptom/chapter-02-crash/notes/07-debug-vs-release-build.md) |
| 栈帧、返回地址、`bt` 怎么读 | [2.3 栈帧与回溯](../../symptom/chapter-02-crash/notes/03-stack-backtrace.md) |
| `-g0..-g3` 官方四级、调试信息去哪了 | [2.1 gdb 入门与调试信息](../../symptom/chapter-02-crash/notes/01-gdb-intro-build.md) |
| 从源码到断点的编译 / 链接 / `int3` 全链路 | [1.5 全链路](../../symptom/chapter-01-methodology/notes/05-build-to-debug-pipeline.md) |
| 编译器选项速查 | [01.7 编译器附录](../../../01-c-language/04-modern-c-standards/appendix-b-c-compilers/README.md) |

---

## 书里没讲、本模块补了什么

| 缺口 | 补位 |
|------|------|
| `-g0..-g3` 四级官方口径 | 书讲 DWARF 格式，不讲编译选项等级；[2.1](../../symptom/chapter-02-crash/notes/01-gdb-intro-build.md) 引 GCC 官方逐字原文 |
| `-Og` 的官方注记 | 同上，纠正「`-O0` 一定最好调」的常见误记 |
| AArch64（Pi 5）调用约定 | 书以 x86 为主；本模块目标平台含 AArch64 + gdbserver |
| HFT 场景 | 低延迟构建常开 `-O3 -march=native -flto`，与调试构建的差距比一般服务更大 |

---

## HFT / 嵌入式关联（章级）

- **低延迟构建天然与调试对抗**：`-O3 -march=native -flto -DNDEBUG` 下，源码行与指令几乎无法一一对应。实践做法是「两套构建」：生产用优化版 + 剥离符号，出问题用**同一次提交**编出的带符号 ELF + core 做后期分析（书 `1.4.4`）。
- **`-flto` 会跨文件内联**，`bt` 里函数名可能是合并后的怪名字；定位时要靠 `addr2line -e debug.elf` 落在源码行。
- **嵌入式 Release 常连 `printf` 都裁掉**，「Debug 能打印、Release 没输出」不一定是没跑到，可能是日志被编译期去掉了。

---

## 本章可运行实验（本轮未实跑，需在 Linux / Pi 5 上验证）

`opt_probe.c`（同一份源码，两种优化等级的行为差异）：

```c
#include <stdio.h>
#include <assert.h>
static int seq = 0;
static int next_seq(void) { return ++seq; }
__attribute__((noinline)) static int level3(int x) { return x + 3; }
__attribute__((noinline)) static int level2(int x) { return level3(x) + 2; }
__attribute__((noinline)) static int level1(int x) { return level2(x) + 1; }
int main(void) {
    assert(next_seq() == 1);
    printf("seq=%d result=%d\n", seq, level1(0));
    return 0;
}
```

```bash
gcc -g -O0 -o opt_O0 opt_probe.c && ./opt_O0
gcc -g -O0 -DNDEBUG -o opt_NDEBUG opt_probe.c && ./opt_NDEBUG
gcc -g -O2 -o opt_O2 opt_probe.c && gdb -batch -ex "break level3" -ex run -ex bt ./opt_O2
```

| 预期现象 | 说明 |
|----------|------|
| `-O0` 版打印 `seq=1` | `assert` 里的 `next_seq()` 执行了 |
| `-DNDEBUG` 版打印 `seq=0` | `assert` 被替换成 `((void)0)`，参数**不求值**，副作用消失 |
| `-O2` 版 `bt` 帧数少于源码层数 | 内联 / 尾调用合并；本模块 `c2_2_backtrace.c` 实测 10 → 6 帧 |

**验证路径**：Linux / Pi 5；Mac 本机无 gcc / gdb，本轮未实跑。
**翻车点**：想稳定观察帧数差异要用 `__attribute__((noinline))` 固定基线，否则不同编译器版本结果不同；`assert` 里**永远不要放有副作用的表达式**。

---

> 各小节篇里的「代码自测」是**概念自测题**；上面这份可运行 C 实验是**章级共享**的，避免同一份代码在每篇里重复。

## 衔接

下一章 [Ch6 进程镜像](../06-process-image/README.md) 把视角从「编译器怎么改写代码」放大到「加载器怎么把 ELF 铺进内存、core 里存了什么」——它是理解 coredump 和 `LD_PRELOAD` 拦截的地基。

---

## 章级 Q&amp;A

<details>
<summary>本章剩余 Q&amp;A（未归入具体小节）</summary>

**Q1：调 Release 崩溃，是不是应该重编一个 `-O0` 版复现？**
先别。重编 `-O0` 可能让 bug 直接消失（时序变了、UB 路径没被优化），那就永远复现不了。正确顺序是：先用原优化版 + core 定位到函数/指令，再决定要不要做最小复现，见 [Ch8 最小复现](../08-more-debugging-methods/README.md)。

**Q2：`-g3 -O2` 是不是万能？**
不是。`-g3` 只补宏定义信息，救不了被优化掉的变量。想要可调试又接近生产，用 `-Og`；想要完全对得上生产，就保留优化版带符号 ELF + `addr2line`。

**Q3：`bt` 里函数名不见了，只剩地址怎么办？**
用 `addr2line -e <带符号的 ELF> <地址>` 或 gdb `info symbol <地址>`；前提是你保留了同一次构建的符号文件（书 `1.4.4 后期分析`）。

</details>

- [book/ 全书索引与两遍法](../README.md) · [两层导航与双向映射](../../BOOK-MAP.md) · [按症状查](../../symptom/)
