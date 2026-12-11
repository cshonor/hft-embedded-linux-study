# 2.1 gdb 入门与调试信息（-g 编译 / debuginfo / 加载方式）

> 🔴 精读 · 用户态正确性调试

## 本节要点

gdb 是 GNU Debugger，Linux 用户态调试的标配。它能在程序运行时**暂停、单步、查看内存与寄存器、回溯调用栈**。但这一切的前提是：**可执行文件里带有调试信息**（源码行号、变量名、类型）。没有调试信息，gdb 只能给你一堆反汇编和裸地址，几乎没法用。本节讲清「怎么编译出可调试的二进制」和「怎么把它喂给 gdb」。

## 为什么需要调试信息

C 编译器默认不把源码信息塞进可执行文件——因为那会让二进制膨胀、还可能泄露源码结构。要让 gdb 认识你的源码，必须显式告诉编译器生成**调试信息**：

```bash
gcc -g -O0 -o orderbook orderbook.c   # -g 生成调试信息，-O0 关优化（变量不被优化掉）
```

调试信息以 **DWARF**（Debugging With Attributed Record Formats）格式编码，存进 ELF 的 `.debug_*` 段。gdb 读取这些段，把「地址 ↔ 源码行号 ↔ 变量名 ↔ 类型」对应起来。

| 编译选项 | 效果 | 调试体验 |
|----------|------|----------|
| 无 `-g` | 无调试信息 | 只有反汇编 + 裸地址，`bt` 看不到源码行 |
| `-g` | 生成 DWARF（默认 DWARF4/5） | 断点/单步/变量/行号全部可用 ✅ |
| `-g -O0` | 关优化 | 每行源码精确对应，变量值真实可读 ✅✅ |
| `-g -Og` | 轻度优化（GCC 推荐给调试用） | 行号与变量基本可用，执行路径更接近真实 ✅✅ |
| `-g -O2` | 开优化 | 变量可能被优化掉（`<optimized out>`），行号可能错位 ⚠️ |
| `-g3` | `-g2` + 全部宏定义（`.debug_macro`） | GDB 求值表达式时**自动展开宏调用**，`p MACRO` 可用；`info macro` 查定义（`-g`/`-g2` 默认不带宏，详见下文） |
| `-ggdb` / `-ggdb3` | GDB 专用格式（最具表达力的格式 + GDB 扩展），**等级直接拼在后面** | 与 `-g` 同类但可带 level；多个 `-g*` 选项**只有最后一个生效**，不是叠加 |

### -g 的四个等级（GCC 官方文档口径）

上表只回答了"有没有 `-g`"。其实 `-g` 后面能跟 0–3 的等级，**`-g` 默认就是 `-g2`**。以下引文逐字来自 GCC 官方手册
《[Options for Debugging Your Program](https://gcc.gnu.org/onlinedocs/gcc/Debugging-Options.html)》的 `-glevel` 段：

> Level 0 produces no debug information at all. Thus, `-g0` negates `-g`.
>
> Level 1 produces minimal information, enough for making backtraces in parts of the program that you don’t plan to debug. This includes descriptions of functions and external variables, and line number tables, but no information about local variables.
>
> Level 2 is the normal setting to produce debuggable code. The debug output includes all the information from level 1, plus information about local variables and typedefs to allow stepping through code and examining its state. For C++ code, additional information is also emitted to assist in debugging namespace, class, and template functions.
>
> Level 3 includes extra information, such as all the macro definitions present in the program. Some debuggers support macro expansion when you use `-g3`.

| 等级 | 官方给的信息 | 能干什么 | 边界 / 代价 |
|------|--------------|----------|-------------|
| `-g0` | 无调试信息；官方措辞是 **negates `-g`**（放在已有 `-g` 后面能把它关掉） | 只有反汇编 + 裸地址 | `bt` 看不到源码行；发布固件用 |
| `-g1` | 函数描述、外部变量、**行号表**；无局部变量 | `bt` 抓崩溃调用链、地址 ↔ 行号 | 看不到局部变量、无 typedefs；不能单步检查函数内部状态 |
| `-g2`（`-g`） | level 1 + **局部变量、typedefs**（C++ 另有 namespace / class / template 附加信息） | 单步、断点、`print` 变量、`ptype struct` | **不含宏定义**，GDB 查不到 `#define` |
| `-g3` | level 2 + **全部宏定义**（`.debug_macro`） | 以上全部 + `info macro` / `macro expand` / 表达式里自动展开宏 | 调试段更大（占的是主机 ELF，见下文嵌入式小节） |

**一句话对照表**

| 参数 | 内容 | 适用场景 |
|------|------|----------|
| `-g1` | 函数、外部符号、**行号表**；无局部变量 / typedefs | 只看崩溃栈，省主机 ELF 体积 |
| `-g2` | level 1 + 局部变量 + typedefs（默认） | 绝大多数常规调试，首选 |
| `-g3` | level 2 + 宏定义信息 | 宏很多的驱动、寄存器底层调试 |

> ⚠️ 两处最容易记反：
> 1. **行号表不是 `-g2` 新增的**——官方 level 1 就含 `line number tables`，level 2 相对 level 1 只多了 `local variables and typedefs`。"`-g1` 没有行号"是老版本 GCC 文档的口径，别拿旧资料套当前工具链；不确定就 `readelf -S a.out | grep debug_line` 数一下（见 [4.4 ELF 与 DWARF](../../../../01.7-platform-toolchain/04-linux-gnu/4.4-ELF与DWARF.md)）。
> 2. **`-g2` 的"类型信息"官方措辞是 `typedefs`**；结构体 / 基础类型的 DW_TAG 在普通 `-g` 下就有（4.4 的 `readelf --debug-dump=info` 实测里数得出 `DW_TAG_base_type` / `DW_TAG_structure_type`），别把它当成 `-g2` 才解锁的能力。

### 优化等级如何破坏调试

```bash
gcc -g -O2 -o orderbook_o2 orderbook.c
gdb orderbook_o2
(gdb) break print_orders
(gdb) run
(gdb) print qty
$1 = <optimized out>   # ← 变量被寄存器化/消除，读不到了
```

这是调试「性能版」二进制时的常态。**规则：调试阶段用 `-Og -g`（或 `-O0 -g`）；出 release 前再做优化**——[2.7](07-debug-vs-release-build.md) 引了手册原文：不开任何 `-O` 时，某些收集调试信息的编译 pass 根本不跑，所以 `-Og` 的调试体验可能反而比 `-O0` 更好。若必须在优化版上调试，优先看反汇编 + 寄存器（2.3 节的 `disassemble` + `info registers`）。

### 容易混淆的几组选项

**（1）`-ggdb` 能带等级，多个 `-g*` 不是叠加而是"最后一个生效"**

官方把三个写法并列：`-glevel` / `-ggdblevel` / `-gvmslevel`，默认 level 都是 2。`-ggdb` 的含义是格式 / 消费者维度——用最具表达力的格式并尽量带 GDB 扩展：

> Produce debugging information for use by GDB. This means to use the most expressive format available (DWARF, stabs, or the native format if neither of those are supported), including GDB extensions if at all possible.

关键在另一句：

> If you use multiple `-g` options, with or without level numbers, the last such option is the one that is effective.

所以 `-ggdb -g3` 不是"叠加"，最终等级由最后那个选项决定；要带等级直接写 `-ggdb3`。仓库里就有现成实证：STM32- 的 `third_party/libopencm3/tests/rules.mk:80` 写的是 `TGT_CFLAGS += $(OPT) $(CSTD) -ggdb3`。

**（2）`-gdwarf-N` 是正交的"格式版本"维度，且不能把等级拼在后面**

> `-gdwarf` does not accept a concatenated debug level, to avoid confusion with `-gdwarf-level`. Instead use an additional `-glevel` option to change the debug level for DWARF.

GDB 官方手册 §12 的示例正是两个选项并用：`gcc -gdwarf-2 -g3 sample.c -o sample`。另外官方写明多数 target 默认 DWARF 5，而 Darwin / macOS 默认 DWARF 2 —— 同一句 `-g3` 在 Mac 与 Linux 上落在不同版本的调试格式里，别混着记。

**（3）`-g` 与 `-O` 正交，但"开 `-g` 就一定好调"是错觉**

官方允许 `-g` 与 `-O` 同用，也直说优化会让变量不存在、控制流跳来跳去。反过来 `-O0` 也不是万能最优（见上）。**`-g` 只管"信息全不全"，`-O` 管"代码有没有被改写"**，两者要一起交代清楚。

**（4）宏：`-g3` 下 `p` 能用，但按作用域生效**

GDB 官方手册《[C Preprocessor Macros](https://sourceware.org/gdb/current/onlinedocs/gdb.html/Macros.html)》原文：

> Whenever GDB evaluates an expression, it always expands any macro invocations present in the expression.
>
> If there is a current stack frame, GDB uses the macros in scope at that frame’s source code line. Otherwise, GDB uses the macros in scope at the current listing location.

所以 `-g3` 下 `print` 表达式里的宏会被自动展开（官方 transcript 里 `print N Q M` → `$1 = 1`），不是必须换专门命令；查定义用 `info macro MACRO`，只看展开结果用 `macro expand EXPR`。最容易踩的坑是**作用域**：同一个宏在 `#undef` / 重定义前后查到的定义不同；有栈帧时按该帧源码行，没跑起来时按 `list` 的当前位置。这也是"明明编了 `-g3`，`info macro` 却说没定义"的头号原因。

**（5）`-g0` 的准确语义是"否定"而不是"等价于没写"**

`gcc -g -g0 app.c -o app` → 无调试信息。工程上常见于全局 `CFLAGS=-g` 时，给某个不需要符号的第三方文件单独关掉。

### 嵌入式场景怎么选

先纠正一个最值钱的误解：

> **调试信息不占目标板 Flash / RAM。** `.debug_*` 节不带 `SHF_ALLOC`，不是可加载段；`objcopy -O binary fw.elf fw.bin` 只抽 `.text` / `.rodata` / `.data` 这类可加载节，`-g0` 与 `-g3` 编出来的 `.bin` **一样大**。变大的是**主机上的 ELF**、CI 产物和符号归档，不是固件。

推论两条：

1. 「Flash 紧张 → 改用 `-g1`」这个理由其实站不住。`-g1` 省的是主机 ELF 体积 / 链接时间 / 归档空间；真要省 Flash 靠 `-Os` + `-ffunction-sections -fdata-sections -Wl,--gc-sections`。
2. 发布固件可以放心用 `-g3` 编译、烧写时只发 `.bin`，**但主机侧必须留一份未 strip 的 ELF**：板子 HardFault 往往只吐 PC/LR，事后靠 `addr2line -e fw.elf 0x0800xxxx`（或 `llvm-symbolizer`）还原源码行。下面 Q&A 的 `--only-keep-debug` + debuglink 就是这套机制在 Linux 用户态的对应做法。

| 场景 | 建议 | 依据 |
|------|------|------|
| 普通板级 / 用户态调试 | `-g2 -Og`（或 `-O0`）——**首选** | 官方 "normal setting to produce debuggable code" |
| 大量寄存器宏、驱动宏，要在 GDB 里查宏 | `-g3` | 只有它写 `.debug_macro`；注意宏按作用域生效 |
| 只抓 HardFault 栈、产物体积 / 构建时间极敏感 | 评估 `-g1` | 官方定位原话 "enough for making backtraces in parts of the program that you don’t plan to debug" |
| 发布固件 | `-g0` / 不带 `-g` + `strip` 烧写产物 | 调试段本来就不进 `.bin`；主机侧归档未 strip ELF |

> 交叉编译工具链用 clang + ld.lld 的话，上面的 `objcopy` / `addr2line` 对应 `llvm-objcopy` / `llvm-symbolizer`；语义一致，只是命令名不同。


## 检查二进制是否带调试信息

```bash
# 方法 1：file 看有没有 debug_info
file orderbook
# orderbook: ELF 64-bit LSB ..., with debug_info, not stripped   ← 有调试信息

# 方法 2：readelf 数 .debug_* 段
readelf -S orderbook | grep debug
#   [28] .debug_info    PROGBITS   ...
#   [29] .debug_abbrev  PROGBITS   ...
#   [30] .debug_line    PROGBITS   ...   ← .debug_line 存行号映射，bt 靠它

# 方法 3：gdb 里问
(gdb) info sources
# Source files for which symbols have been read in:
# .../orderbook.c, /usr/src/debug/glibc-...
```

### 什么是 stripped（剥离）

发行版的二进制通常 `strip` 过——把 `.debug_*` 段和符号表删掉以缩小体积：

```bash
strip orderbook        # 删掉调试信息
file orderbook
# orderbook: ELF 64-bit LSB ..., stripped   ← 没了

# 想知道一个发行版库的调试信息？装 debuginfo 包
# Debian/Ubuntu: apt install libc6-dbg      （glibc 调试符号）
# Fedora:        dnf debuginfo-install glibc
```

装了 `libc6-dbg` 后，`bt` 就能穿透 glibc 内部帧，看到 `__libc_start_main` 下面的完整调用链。

## gdb 加载程序的 4 种方式

| 方式 | 命令 | 适用场景 |
|------|------|----------|
| 直接加载 | `gdb ./prog` | 从头开始调试 |
| 加载 core 文件 | `gdb ./prog core` | 程序崩了，事后回溯现场（Ch3 详解） |
| attach 运行中进程 | `gdb -p <PID>` | 程序在跑、不能重启，现场抓取 |
| 远程调试 | `gdb` → `target remote :port` | 调试板端/容器内进程（gdbserver） |

```bash
# 方式 1：直接加载
gdb ./orderbook
(gdb) run            # 运行（可带参数：run 100 200）

# 方式 2：崩溃后加载 core
ulimit -c unlimited  # 先允许生成 core 文件
./orderbook          # → Segmentation fault (core dumped)
gdb ./orderbook core # 进入后直接 bt 看崩溃点

# 方式 3：attach 到已在运行的进程（需 ptrace 权限）
gdb -p $(pidof orderbook)
# 附加后程序会暂停；detach 再 detach 放它继续跑

# 方式 4：gdbserver 远程（树莓派 5 常用）
# 板端：gdbserver :1234 ./prog
# 本地：gdb ./prog  →  (gdb) target remote 192.168.x.x:1234
```

### 最小命令流

```gdb
(gdb) run              # r，开始运行
(gdb) quit             # q，退出
(gdb) Ctrl-C           # 打断正在跑的程序，回到 gdb 提示符
(gdb) list             # l，显示当前行附近源码
```

## 一个贯穿本章的崩溃示例

下面这个迷你订单簿故意埋了两个雷：`qty` 传了负数、末尾解引用 `NULL` 指针。本章三节都用它：

```c
// orderbook.c —— 迷你订单簿，埋雷
#include <stdio.h>
#include <stdlib.h>

typedef struct order {
    int    id;
    double price;
    long   qty;
    struct order *next;
} order_t;

order_t *head = NULL;

void add_order(int id, double price, long qty) {
    order_t *o = malloc(sizeof(order_t));
    o->id = id; o->price = price; o->qty = qty;
    o->next = head; head = o;
}

void print_orders(void) {
    for (order_t *p = head; p; p = p->next)
        printf("id=%d price=%.2f qty=%ld\n", p->id, p->price, p->qty);
}

int main(void) {
    add_order(1, 100.5, 100);
    add_order(2, 101.0, 200);
    add_order(3,  99.5, -1);   // 雷 1：qty 负数
    print_orders();
    int *p = NULL;
    *p = 42;                    // 雷 2：段错误
    return 0;
}
```

编译并跑：

```bash
gcc -g -O0 -o orderbook orderbook.c
./orderbook
# id=3 price=99.50 qty=-1
# id=2 price=101.00 qty=200
# id=1 price=100.50 qty=100
# Segmentation fault (core dumped)   ← 崩了，gdb 登场
```

## 代码自测：验证 -g3 的宏到底能不能用

> **本轮未实跑**：这台 Mac 的 `gcc` 因 Xcode 许可未同意不可用、没有 `gdb`（只有 clang 23.1.0 / lldb 22.1.8），Pi `192.168.31.109:22` 本轮也不可达。下面的 GDB 会话输出**逐字引自 GDB 官方手册 §12 的 transcript**，其余命令按 GCC/GDB 官方语义编写；要真实 tty 输出请在 Linux / Pi 5 上跑一遍。

```c
/* macro_probe.c */
#include <stdio.h>
#define REG_BASE  0x40010800u
#define REG_ODR   (REG_BASE + 0x0Cu)
#define BIT(n)    (1u << (n))

int main(void) {
    unsigned int odr = REG_ODR;
    printf("odr=0x%08x bit5=0x%08x\n", odr, BIT(5));
    return 0;
}
```

`REG_ODR` 是两层宏嵌套、`BIT(n)` 是带参宏，正好覆盖嵌入式寄存器头文件里最常见的两种写法；`-g2` 编完这些名字在预处理阶段就消失了，只有 `-g3` 会把它们记进 `.debug_macro`。

```bash
gcc -g0 -O0 -o probe_g0 macro_probe.c
gcc -g2 -O0 -o probe_g2 macro_probe.c
gcc -g3 -O0 -o probe_g3 macro_probe.c

readelf -S probe_g2 | grep debug_macro   # 无输出：-g2 不生成宏节
readelf -S probe_g3 | grep debug_macro   # 有 .debug_macro

objcopy -O binary probe_g0 /tmp/g0.bin
objcopy -O binary probe_g3 /tmp/g3.bin
wc -c /tmp/g0.bin /tmp/g3.bin            # 预期：两个数字相同
```

GDB 批处理（`-batch` 便于脚本化，见 [6.5.1](../../../../01-c-language/05-embedded-kernel-practice/06-ch6-toolchain-custom/6.01-toolchain/6.5-gdb/6.5.1-GDB基础概念与启动.md) 的"启动时执行命令"）：

```bash
gdb -batch -ex "break main" -ex "run" -ex "info macro REG_ODR" -ex "macro expand BIT(5)" -ex "p BIT(5)" ./probe_g3
```

官方手册 §12 的 transcript（`-gdwarf-2 -g3` 编译的 `sample.c`，逐字摘录）：

```gdb
(gdb) info macro ADD
Defined at /home/jimb/gdb/macros/play/sample.c:5
#define ADD(x) (M + x)
(gdb) macro expand ADD(1)
expands to: (42 + 1)
(gdb) print N Q M
$1 = 1
(gdb) info macro N
The symbol `N' has no definition as a C/C++ preprocessor macro
at /home/jimb/gdb/macros/play/sample.c:12
```

最后两行是"作用域"的实证：跨过 `#undef N` 之后，同一个名字查不到定义了。换成 `probe_g2` 跑同样命令，`info macro` 会报无定义，`p BIT(5)` 里的 `BIT` 也拿不到。

**翻车点清单**：① 别指望 `-g3` 修复 `-O2` 的 `<optimized out>`，它只加宏信息；② 没 `break` / `run` 建栈帧时宏作用域按 `list` 位置走，容易查到别的定义；③ 多个 `-g*` 选项只有最后一个生效；④ Mac 默认 DWARF 2、Linux 默认 5，跨平台别照搬宏节细节；⑤ 先确认烧进去的确实是 `.bin`，直接烧整个 ELF 是另一回事。

## HFT 关联

交易进程崩溃时，你往往只有一句 `Segmentation fault` 和一堆日志。gdb 加载 core 文件 + `bt` 是**第一现场**：

1. **发行版编译规范**：调试阶段 `-O0 -g` 全量生成；发布前单独出 `-O2` 优化版，但**必须保留一份带符号的副本**（`objcopy --only-keep-debug` 或直接存未 strip 的构建产物），否则线上 core 拿回来没法回溯。→ 为什么不该「为了性能把 `-g` 也去掉」、以及发行版在你不知情时加的加固旗标，见 [2.7](07-debug-vs-release-build.md)。
2. **attach 能力**：交易进程通常 7×24 运行、不能随便重启，`gdb -p <PID>` 现场 attach 看死循环/阻塞卡在哪，比重启复现高效得多。
3. **debuginfo 包**：`bt` 要穿透 glibc / libstdc++，务必在开发机装 `libc6-dbg`、`libstdc++6-...-dbg`，否则栈回溯断在库边界。
4. **gdbserver 远程**：树莓派 5 上的用户态程序（配合 eBPF/驱动），用 gdbserver 暴露端口、本地 gdb 远程连，免去在板端装全套工具链。

```bash
# HFT 常用：崩溃后立刻回溯
gdb ./matching_engine core
(gdb) bt          # 立刻定位崩溃函数与行号
(gdb) info locals # 看崩溃点局部变量
```

---

<details>
<summary>自测题（点击展开）</summary>

**Q1:** `-g` 和 `-O0` 分别管什么？为什么调试时要一起给？

> `-g` 让编译器生成 DWARF 调试信息（行号/变量名/类型），是 gdb 认识源码的前提；`-O0` 关优化，避免变量被优化成寄存器或直接消除（否则 `print` 报 `<optimized out>`）。两者缺一不可：只有 `-g` 无 `-O0`，优化版上变量难读；只有 `-O0` 无 `-g`，gdb 根本看不到源码。

**Q2:** `stripped` 二进制和带调试信息的二进制，本质区别是什么？

> stripped 删掉了 `.debug_*` 段和符号表（`.symtab`），只剩动态链接必需的 `.dynsym`。gdb 加载 stripped 二进制时只能反汇编 + 看动态符号，`bt` 拿不到源码行号。带调试信息的二进制保留完整 DWARF，gdb 能精确映射地址↔行号↔变量。

**Q3:** 线上程序崩了，但没有保留带符号的构建产物，core 文件还有用吗？

> 还有有限价值：能反汇编看崩溃地址附近的指令、看寄存器、看内存内容，但很难还原到源码行。所以工程上务必在 CI 里**归档每个 release 的调试符号**（`objcopy --only-keep-debug prog prog.debug` + `objcopy --add-gnu-debuglink`），或直接保留未 strip 产物。这是 HFT 团队的基本纪律。

**Q4:** `gdb -p <PID>` attach 有什么前置条件？失败常见原因？

> 需要 ptrace 权限：同用户、且进程没被 `PR_SET_DUMPABLE=0` 屏蔽；新版内核受 `kernel.yama.ptrace_scope` 限制（默认 1 只允许父子关系 attach，root 可绕过）。attach 会向目标发 SIGSTOP 暂停它，调试完 `detach` 才能继续跑。容器内还要注意 `--cap-add=SYS_PTRACE`。

**Q5:** 为什么调试信息会「泄露源码结构」？HFT 为何在意？

> DWARF 里存了源文件路径、函数名、变量名、类型布局，相当于把源码骨架打包进了二进制。对闭源交易系统，这会暴露内部模块命名与数据结构的轮廓，利于逆向。所以发布版要 strip、调试符号内部归档不外发。

**Q6:** `-g1` 和 `-g2` 到底差什么？行号表是哪一级开始有的？

> 按 GCC 官方原文，level 1 已经含 `line number tables`；level 2 = level 1 + `local variables and typedefs`（C++ 再加 namespace / class / template 附加信息）。所以"行号表是 `-g2` 才加的"是旧资料口径。`-g1` 能看到崩溃在哪一行、能 `bt`，但 `print` 不到局部变量、也没有 typedefs。

**Q7:** 我写了 `-ggdb -g3`，是不是就等于"GDB 格式 + level 3"叠加？

> 不是叠加。官方原话：*If you use multiple `-g` options, with or without level numbers, the last such option is the one that is effective.* 多个 `-g*` 只有**最后一个**生效。想表达"GDB 格式 + level 3"直接写 `-ggdb3`（libopencm3 的 `rules.mk` 就是这么写的）。`-gdwarf-5` 是另一个维度，且不能拼等级，要另加 `-g3`。

**Q8:** 固件 Flash 只剩几 KB，是不是该从 `-g2` 降到 `-g1`？

> 不该为这个理由降。`.debug_*` 节没有 `SHF_ALLOC`，`objcopy -O binary` 根本不会把它写进烧写镜像，`-g0` 和 `-g3` 的 `.bin` 一样大；变大的只是主机 ELF。省 Flash 要动 `-Os` / `--gc-sections`。真正该做的是：发布固件 strip 掉符号烧进去，**主机侧归档一份未 strip 的 ELF**，事后用 `addr2line` / `llvm-symbolizer` 把 HardFault 的 PC 还原成源码行。

**Q9:** `-g3` 编了，`info macro` 却说没这个宏，可能是什么原因？

> 三个高频原因：① 实际生效的是后面的 `-g2` / `-g0`（多个 `-g*` 只看最后一个）；② 宏按**作用域**查——有栈帧时按当前帧源码行，没跑起来时按 `list` 位置，宏若已被 `#undef` 或在该行还没 `#define` 就查不到；③ 宏是命令行 `-D` 定义的，官方会显示 `-Dxxx=...` 与源文件第 0 行。查定义用 `info macro`，看展开用 `macro expand`，而 `-g3` 下普通 `print` 表达式也会自动展开宏调用。

</details>

## 交叉引用

- [2.0 GDB 总览：能干什么、不能干什么](00-gdb-overview.md) —— 先看这节划清能力边界（与 ASAN 的冲突、看不到内核）
- [2.2 断点与观察点](02-breakpoints.md)
- [2.3 栈帧与回溯](03-stack-backtrace.md)
- [4.4 ELF：调试信息就住在可执行文件里](../../../../01.7-platform-toolchain/04-linux-gnu/4.4-ELF与DWARF.md) —— `.debug_*` 节、strip / debuglink、为什么调试段不占固件 Flash
- [6.5.1 GDB 基础概念与启动](../../../../01-c-language/05-embedded-kernel-practice/06-ch6-toolchain-custom/6.01-toolchain/6.5-gdb/6.5.1-GDB基础概念与启动.md) —— 另一份更短的 `-g` 等级速查
- [03.6 模块导读](../../../README.md)
