# 第 6 章 进程镜像（书 p142–170）

> 📖 主书《高效 C/C++ 调试》· 严琦（Michael Yan）、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717
> **章导航**：← [第 5 章](../05-optimized-binary/README.md) · [book/ 索引](../README.md) · [第 7 章](../07-multithreaded-debugging/README.md) →
> **读/跳**：🔴 精读 · 这一章是主线地基，建议按小节顺序读完并跑对应 demo。 · 对应按症状层：[symptom/chapter-02-crash](../../symptom/chapter-02-crash/)
> **本章规模**：4 个二级小节 → 4 篇笔记；11 个三级小节收进所属篇内 `###`。

---

## 这一章要解决什么

一个运行中的进程，内存里不是只有「你的代码」。它是加载器按 ELF 文件的说明，把一堆东西拼起来的：

- 可执行文件自己的代码段 / 数据段；
- 每个共享库（`libc.so`、`libpthread.so`…）各占一片；
- 每个线程一条栈；
- 堆、`mmap` 出来的匿名区域、`vdso`、`vsyscall`……

这一整张「谁占哪段地址、什么权限」的表，就是**进程映射表**（Linux 上直接看 `/proc/<pid>/maps`）。

书这一章从「ELF 格式 → 加载器怎么铺 → 铺完长什么样」讲一遍，然后落到两个调试利器：`LD_PRELOAD` 拦截库函数，以及 **core 转储文件格式**。

> 生活类比：ELF 是「家具装箱单」，加载器是「按单把家具摆进房子的搬运工」，进程映射表是「摆完之后画的平面图标注哪块是谁的」。core 文件则是「房子出事那一刻，把每个房间原样拍下来的快照」。

首见术语：

| 术语 | 一句话 |
|------|--------|
| ELF program header | 告诉加载器「哪段要映射、权限 R/W/X」 |
| `/proc/<pid>/maps` | 运行时真实的内存区域清单 |
| PLT / GOT | 动态链接的跳转表 / 全局偏移表，`LD_PRELOAD` 拦截就发生在这里 |
| `LD_PRELOAD` | 让自定义 `.so` 先于 libc 加载，从而覆盖同名函数 |
| core dump | 进程崩溃瞬间的内存 + 寄存器快照（ELF 格式） |
| NT_FILE / PT_NOTE | core 里记录「加载了哪些文件 / 寄存器」的注记段 |

---

这一章把视角从编译器拉到运行期：ELF 格式、加载与动态链接、进程映射表与 core。它是理解 coredump、LD_PRELOAD 拦截、PLT/GOT 的地基。

## 官方小节清单（逐字核自清华社目录）

| 小节 | 官方标题 | 页 | 用大白话说是什么 | 笔记 |
|------|----------|-----|------------------|------|
| 6.1 | 二进制文件格式 | 144 | ELF 容器长什么样 | [6.1 篇](./6.1-二进制文件格式.md) |
| 6.2 | 运行期加载和链接 | 148 | 加载器 / 动态链接器把 ELF 变成进程 | [6.2 篇](./6.2-运行期加载和链接.md) |
| 6.3 | 进程映射表 | 153 | 运行时内存全景 | [6.3 篇](./6.3-进程映射表.md) |
| 6.4 | 本章小结 | 170 | —— | [6.4 篇](./6.4-本章小结.md) |
| 6.3.1 | 可执行文件 | 154 | 主程序各段 | ↳ 并入 [6.3 篇](./6.3-进程映射表.md) |
| 6.3.2 | 共享库 | 156 | 每个 `.so` 的区域 | ↳ 并入 [6.3 篇](./6.3-进程映射表.md) |
| 6.3.3 | 线程栈 | 157 | 每线程一条栈，别只看主线程 | ↳ 并入 [6.3 篇](./6.3-进程映射表.md) |
| 6.3.4 | 无名区域 | 157 | 匿名 mmap / 堆外大块 | ↳ 并入 [6.3 篇](./6.3-进程映射表.md) |
| 6.3.5 | 拦截 | 158 | 在函数入口插手 | ↳ 并入 [6.3 篇](./6.3-进程映射表.md) |
| 6.3.6 | 链接时替换 | 158 | 链接期换实现 | ↳ 并入 [6.3 篇](./6.3-进程映射表.md) |
| 6.3.7 | 预先加载代理函数 | 159 | **`LD_PRELOAD` 代理** | ↳ 并入 [6.3 篇](./6.3-进程映射表.md) |
| 6.3.8 | 修改导入和导出表 | 159 | 改 PLT/GOT | ↳ 并入 [6.3 篇](./6.3-进程映射表.md) |
| 6.3.9 | 对目标函数进行手术改变 | 164 | 运行时打补丁 | ↳ 并入 [6.3 篇](./6.3-进程映射表.md) |
| 6.3.10 | 核心转储文件格式 | 166 | **core 里到底存了什么** | ↳ 并入 [6.3 篇](./6.3-进程映射表.md) |
| 6.3.11 | 核心转储文件分析工具 | 169 | 怎么读 core | ↳ 并入 [6.3 篇](./6.3-进程映射表.md) |

> **本层规范**：一个官方二级小节 = 一篇独立笔记；三级小节（`X.Y.Z`）不单开文件，作为所属篇内 `###`；本章「小结 / 实战故事」也照常单开一篇。
> **诚实边界**：小节号与页码来自官方目录，笔记内容是「这一节在解决什么问题」的导读，**不是原书正文复述**；书里的案例、命令输出、截图请看纸书。

## 自查清单（读完本章能回答什么）

1. ELF 的 program header 和 section header 分别给谁看？
2. /proc/<pid>/maps 里每行代表什么？
3. PLT/GOT 在动态链接里各起什么作用？
4. core 里有什么、没有什么？

## 和 `symptom/` 已有笔记怎么对上

| 想深入 | 去哪篇 |
|--------|--------|
| `ulimit -c` / `core_pattern` / `systemd-coredump` 配置 | [2.4 core 生成配置](../../symptom/chapter-02-crash/notes/04-core-dump-config.md) |
| `gdb ./a.out core` + `bt` / `bt full` 事后回溯 | [2.5 加载 core 回溯](../../symptom/chapter-02-crash/notes/05-load-core-backtrace.md) |
| 从 core 里 `x/` 看被写坏的内存 | [2.6 深入内存分析](../../symptom/chapter-02-crash/notes/06-analyze-corrupted-memory.md) |
| `LD_PRELOAD` / PLT / GOT 拦截原理 | [5.3 ltrace 库调用追踪](../../symptom/chapter-05-behavior/notes/03-ltrace-library-calls.md) |
| ELF 与 DWARF、调试段不占固件 Flash | [01.7 · 4.4 ELF 与 DWARF](../../../01.7-platform-toolchain/04-linux-gnu/4.4-ELF与DWARF.md) |
| 书 `6.3.10` 对应的真实 core 格式笔记 | [03 TLPI Ch22 22.1 core dump](../../../03-linux-userspace-api/chapter-22-signals-advanced/notes/22.1-core-dump-files.md) |

---

## 书里没讲、本模块补了什么

| 缺口 | 补位 |
|------|------|
| core 生成的**系统配置**（`core_pattern` 管道、`systemd-coredump`） | 书讲格式不讲怎么让系统吐出 core；[2.4](../../symptom/chapter-02-crash/notes/04-core-dump-config.md) 给完整配置 |
| 「调试信息不占固件 Flash」辨误 | [4.4 ELF 与 DWARF](../../../01.7-platform-toolchain/04-linux-gnu/4.4-ELF与DWARF.md)（`.debug_*` 无 `SHF_ALLOC`） |
| strace / ltrace 的**系统化五篇** | 书 `6.3.5`–`6.3.9` 讲拦截原理，不给工具化流程；Ch5 五篇 + 3 份 demo |
| AArch64 / Pi 5 远程 gdbserver | [Ch16 远程调试](../16-remote-debugging/README.md) 与 [4.3 实测 gdb](../../../01.7-platform-toolchain/04-linux-gnu/4.3-实测gdb.md) |

---

## HFT / 嵌入式关联（章级）

- **线上崩溃不留 core 等于没现场**：交易进程常设 `RLIMIT_CORE=0` 或 core 太大被裁，出事后只能靠日志猜。正确做法是 core 走 `core_pattern` 管道到专用存储，并保留同次构建的带符号 ELF。
- **`/proc/<pid>/maps` 是低延迟排查的常用手段**：确认共享库是否落在预期地址、有无意外 `mmap`、栈是否够用；配合 `perf` 看热点在哪片区域。
- **嵌入式裸机没有加载器**：ELF 的 `PT_LOAD` 由 `objcopy -O binary` 摊平成 `.bin` 烧进 Flash，运行期没有 `/proc/maps`。但「代码段 / 数据段 / 栈各占哪」的心智模型完全一致，见 STM32 链接脚本笔记。

---

## 本章可运行实验（本轮未实跑，需在 Linux / Pi 5 上验证）

`maps_probe.c` + 一个 `LD_PRELOAD` 代理（观察映射表与拦截）：

```c
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int main(void) {
    void *p = malloc(64 * 1024);
    printf("pid=%d heap=%p\n", (int)getpid(), p);
    sleep(30);
    return 0;
}
```

```c
#include <stdio.h>
#include <dlfcn.h>
static ssize_t (*real_write)(int, const void *, size_t) = 0;
ssize_t write(int fd, const void *buf, size_t n) {
    if (!real_write) real_write = dlsym(RTLD_NEXT, "write");
    fprintf(stderr, "[probe] write fd=%d n=%zu\n", fd, n);
    return real_write(fd, buf, n);
}
```

```bash
gcc -g -O0 -o maps_probe maps_probe.c
./maps_probe & PID=$!; cat /proc/$PID/maps; kill $PID
gcc -shared -fPIC -o probe.so probe.c -ldl
LD_PRELOAD=./probe.so ./maps_probe
readelf -l ./maps_probe | head -30
```

| 预期现象 | 说明 |
|----------|------|
| `/proc/$PID/maps` 列出主程序、libc、堆、栈、`[vdso]` 等分段 | 书 `6.3` 的运行时实证 |
| `LD_PRELOAD=./probe.so` 后每次 `write` 都打印 `[probe]` | `6.3.7 预先加载代理函数` 生效 |
| `readelf -l` 显示 `PT_LOAD` / `PT_INTERP` / `PT_NOTE` | ELF program header 与加载器契约 |

**验证路径**：Linux / Pi 5；Mac 用 `DYLD_INSERT_LIBRARIES` 且需关闭 SIP，口径不同，本轮未实跑。
**翻车点**：代理 `write` 里再调 `fprintf(stderr, ...)` 会递归触发 `write` → 无限递归；真实代理要用「不经 libc 的裸 syscall」或加递归保护标志。

---

> 各小节篇里的「代码自测」是**概念自测题**；上面这份可运行 C 实验是**章级共享**的，避免同一份代码在每篇里重复。

## 衔接

下一章 [Ch7 调试多线程程序](../07-multithreaded-debugging/README.md) 把 `6.3.3 线程栈`那一条展开成整章：竞争条件、死锁、以及为什么多线程 bug 一加 printf 就消失。

---

## 章级 Q&amp;A

<details>
<summary>本章剩余 Q&amp;A（未归入具体小节）</summary>

**Q1：core 文件那么大，能不能只存有用部分？**
可以。`core_pattern` 支持管道过滤，或用 `gdb` 生成 `gcore` 快照；Linux 还有 `PR_SET_DUMPABLE` 与 coredump_filter（`/proc/<pid>/coredump_filter`）控制哪些映射写进 core。代价是可能丢掉堆/共享库内容，权衡见 [2.4](../../symptom/chapter-02-crash/notes/04-core-dump-config.md)。

**Q2：`LD_PRELOAD` 和 strace 有什么区别？**
strace 拦的是**系统调用**（内核入口），`LD_PRELOAD` 拦的是**库函数**（用户态符号）。`printf` 走 libc 再落到 `write`，两者观测层级不同，见 [5.1 strace](../../symptom/chapter-05-behavior/notes/01-strace-basics.md) 与 [5.3 ltrace](../../symptom/chapter-05-behavior/notes/03-ltrace-library-calls.md)。

**Q3：为什么 gdb 加载 core 还要求给可执行文件？**
core 里有内存和寄存器，但符号表（哪块是什么函数/变量）在 ELF 里。两者配对才能把地址翻译成源码行——这正是 [Ch1](../01-debug-symbols/README.md) 的调试符号。

</details>

- [book/ 全书索引与两遍法](../README.md) · [两层导航与双向映射](../../BOOK-MAP.md) · [按症状查](../../symptom/)
