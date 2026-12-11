# 第 9 章 拓展调试器能力（书 p193–206）

> 📖 主书《高效 C/C++ 调试》· 严琦（Michael Yan）、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717
> **章导航**：← [第 8 章](../08-more-debugging-methods/README.md) · [book/ 索引](../README.md) · [第 10 章](../10-memory-debug-tools/README.md) →
> **读/跳**：🟡 选读 · 了解机制与工具边界即可，遇到对应症状再回来细看。 · 对应按症状层：[symptom/chapter-02-crash](../../symptom/chapter-02-crash/)
> **本章规模**：3 个二级小节 → 3 篇笔记；6 个三级小节收进所属篇内 `###`。

---

## 这一章要解决什么

gdb 自带的 `print` 对简单类型够用，但遇到 `std::vector`、链表、自定义结构体、或「每次都要敲同样的 8 条命令」，就会很难受。

书这一章讲两件事：

1. **给 gdb 写 Python 插件**——让 `print my_obj` 显示成人话（美化打印器），或把一套动作封装成一条命令；
2. **GDB 自定义命令**——不写 Python，用 gdb 自己的脚本语言也能定义命令。

对纯 C 嵌入式主线，这章不是当务之急；但「把重复动作自动化」这个思路是通用的，而且 gdb 的 `-x` / `.gdbinit` 在板端调试里很常用（每次连上 gdbserver 都要设 sysroot、架构、断点）。

> 生活类比：调试器是台机床，默认只给一把标准扳手。这章教你按自己工件的形状磨专用扳手，并把「上料→夹紧→走刀」编成一个按钮。

---

🟡 选读章。讲怎么把调试器从「手动敲命令」升级成「自动出结果」：Python pretty printer、自定义命令、.gdbinit 批处理。

## 官方小节清单（逐字核自清华社目录）

| 小节 | 官方标题 | 页 | 用大白话说是什么 | 笔记 |
|------|----------|-----|------------------|------|
| 9.1 | 使用 Python 拓展 GDB | 193 | gdb 内嵌 Python 解释器能做什么 | [9.1 篇](./9.1-使用-Python-拓展-GDB.md) |
| 9.2 | GDB 自定义命令 | 203 | 不写 Python，用 `define ... end` | [9.2 篇](./9.2-GDB-自定义命令.md) |
| 9.3 | 本章小结 | 206 | —— | [9.3 篇](./9.3-本章小结.md) |
| 9.1.1 | 美化输出 | 194 | 让复杂对象打印得可读 | ↳ 并入 [9.1 篇](./9.1-使用-Python-拓展-GDB.md) |
| 9.1.2 | 编写自己的美观打印器 | 195 | 动手写一个 pretty printer | ↳ 并入 [9.1 篇](./9.1-使用-Python-拓展-GDB.md) |
| 9.1.3 | 将重复的工作变成一个命令 | 197 | 把一串命令封装成 `gdb.Command` | ↳ 并入 [9.1 篇](./9.1-使用-Python-拓展-GDB.md) |
| 9.1.4 | 更快地调试 bug | 198 | 自动化带来的实际收益 | ↳ 并入 [9.1 篇](./9.1-使用-Python-拓展-GDB.md) |
| 9.1.5 | 使用 Python 设置断点 | 200 | 脚本里按条件 / 按类型批量下断点 | ↳ 并入 [9.1 篇](./9.1-使用-Python-拓展-GDB.md) |
| 9.1.6 | 通过命令行来启动程序和设置断点 | 203 | `-ex` / `-x` 批处理 | ↳ 并入 [9.1 篇](./9.1-使用-Python-拓展-GDB.md) |

> **本层规范**：一个官方二级小节 = 一篇独立笔记；三级小节（`X.Y.Z`）不单开文件，作为所属篇内 `###`；本章「小结 / 实战故事」也照常单开一篇。
> **诚实边界**：小节号与页码来自官方目录，笔记内容是「这一节在解决什么问题」的导读，**不是原书正文复述**；书里的案例、命令输出、截图请看纸书。

## 自查清单（读完本章能回答什么）

1. pretty printer 解决什么问题？
2. gdb.Command 与 define ... end 各适合什么？
3. -x / .gdbinit 如何做 core 自动分类？
4. 为什么自动化脚本要能自己退出？

## 和 `symptom/` 已有笔记怎么对上

| 想去哪 | 说明 |
|--------|------|
| [2.0 gdb 能力边界](../../symptom/chapter-02-crash/notes/00-gdb-overview.md) | 先知道 gdb 能干什么，再谈扩展 |
| [2.2 断点与观察点](../../symptom/chapter-02-crash/notes/02-breakpoints.md) | 批量下断点、条件断点的基础 |
| [Ch16 远程调试](../16-remote-debugging/README.md) | Pi 5 + gdbserver 的重复连接动作，最适合封装 |
| [4.3 实测 gdb](../../../01.7-platform-toolchain/04-linux-gnu/4.3-实测gdb.md) | 真机命令口径 |

---

## 书里没讲、本模块补了什么

| 缺口 | 补位 |
|------|------|
| 本模块目前**没写 GDB 脚本实战** | 标「进阶待补」，不冒充有实操 |
| 命令权威 | [《Debugging with GDB》官方手册](https://sourceware.org/gdb/current/onlinedocs/gdb.html/) 的 Python API 章 |
| `-g3` 宏与脚本配合 | [2.1](../../symptom/chapter-02-crash/notes/01-gdb-intro-build.md) 的 `-ex "info macro ..."` 批处理写法 |
| AArch64 / sysroot 设置 | [Ch16](../16-remote-debugging/README.md) 与 05.6 KGDB 连接 |

---

## HFT / 嵌入式关联（章级）

- **core 自动分类**：线上每天几百个 core，用 `gdb -batch -x classify.gdb` 批量提取「崩在哪个模块、`bt` 首帧、`errno`」，再聚合统计——这是 `9.1.6` 的直接工业用法。
- **自定义结构体打印**：订单簿、行情快照这类嵌套结构，手写 `p` 表达式很痛苦，pretty printer 能让现场分析快一个数量级。
- **板端调试**：每次连 Pi 5 都要 `set sysroot`、`set architecture aarch64`、`target remote`，封装成一条命令收益明显。

---

## 本章可运行实验（本轮未实跑，需在 Linux / Pi 5 上验证）

`mycmd.gdb`（不用 Python，先用 `define` 练手）：

```gdb
define showregs
  info registers
  x/8gx $sp
  bt 5
end
document showregs
  One-shot snapshot: registers, top of stack and 5 frames.
end
```

`pretty.py`（最小 pretty printer 骨架，书 `9.1.2` 的形态）：

```python
import gdb
class PairPrinter:
    def __init__(self, val):
        self.val = val
    def to_string(self):
        a = int(self.val["a"])
        b = int(self.val["b"])
        return "Pair(a=%d, b=%d)" % (a, b)
def lookup(val):
    if str(val.type) == "pair_t":
        return PairPrinter(val)
    return None
gdb.pretty_printers.append(lookup)
```

```bash
gcc -g -O0 -o target pair_probe.c
gdb -batch -ex "source mycmd.gdb" -ex "break main" -ex run -ex showregs ./target
gdb -batch -ex "source pretty.py" -ex "break main" -ex run -ex "p p" ./target
```

| 预期现象 | 说明 |
|----------|------|
| `showregs` 一条命令输出寄存器 + 栈顶 + 5 帧 | `9.2` 自定义命令生效 |
| `p p` 显示 `Pair(a=..., b=...)` 而非原始字段列表 | `9.1.2` pretty printer 生效 |

**验证路径**：Linux / Pi 5（`gdb` 需带 Python 支持，多数发行版默认有）；Mac 本机无 gdb，本轮未实跑。
**翻车点**：pretty printer 的 `val.type` 字符串要和实际类型完全一致，`typedef` / 匿名结构会匹配不上；`gdb.pretty_printers` 是**全局列表**，脚本重复 source 会重复注册。

---

> 各小节篇里的「代码自测」是**概念自测题**；上面这份可运行 C 实验是**章级共享**的，避免同一份代码在每篇里重复。

## 衔接

下一章 [Ch10 内存调试工具](../10-memory-debug-tools/README.md) 回到 🔴 精读主线：`MALLOC_CHECK_` / ASan / AccuTrak 三个工具，以及书里第 6 个实战故事。本章可以放心跳过，不影响后面。

---

## 章级 Q&amp;A

<details>
<summary>本章剩余 Q&amp;A（未归入具体小节）</summary>

**Q1：这章标选读，是不是 GDB Python 不重要？**
对新手顺序上不重要——先会用 `bt` / `p` / `x` / `break` 比写插件优先得多。等出现「同一个动作今天敲了第 30 遍」的信号，再回来读，收益才最大。

**Q2：不装 Python 的 gdb 能用自定义命令吗？**
能。`define ... end` 是 gdb 自带脚本语言，不依赖 Python；只有 pretty printer 和 `gdb.Command` 需要 Python 支持。

**Q3：书里的 pretty printer 能直接用在 C 结构体上吗？**
能，但收益不如 C++ 容器明显。C 里结构体字段固定，`p struct_var` 通常已经可读；真正值得写的是链表 / 树 / 环形缓冲这类需要遍历的结构。

</details>

- [book/ 全书索引与两遍法](../README.md) · [两层导航与双向映射](../../BOOK-MAP.md) · [按症状查](../../symptom/)
