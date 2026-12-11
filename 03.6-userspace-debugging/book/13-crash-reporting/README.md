# 第 13 章 崩溃发送机制（书 p265–268）

> 📖 主书《高效 C/C++ 调试》· 严琦（Michael Yan）、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717
> **章导航**：← [第 12 章](../12-more-debug-tools/README.md) · [book/ 索引](../README.md) · [第 14 章](../14-memory-leaks/README.md) →
> **读/跳**：⚪ 跳读 · 偏 C++ / 特定平台，纯 C 与嵌入式主线可先看章导航再决定。 · 对应按症状层：[symptom/chapter-02-crash](../../symptom/chapter-02-crash/)
> **本章规模**：4 个二级小节 → 4 篇笔记；0 个三级小节收进所属篇内 `###`。

---

## 这一章要解决什么

前面 12 章都有一个没说出口的前提：**程序崩的时候，人就在机器旁边**。你敲 `gdb ./a.out core`，看栈、看变量，一步步查。

这一章换了个场景：**程序在客户机房、在量产板子、在几千台设备上崩了，你人不在，也接不上 gdb**。那就得让程序自己「写一份现场报告」发回来。书把它拆成三段：

| 段 | 干什么 | 生活类比 |
|----|--------|----------|
| **13.1 客户端** | 崩的那一刻抓寄存器、栈、加载了哪些模块，写成文件 | 行车记录仪 |
| **13.2 远程报告收集服务器** | 收报告、去重、按版本号找对应的符号文件，把裸地址翻译成函数名 | 4S 店调维修档案 |
| **13.3 终端集成器** | 给人看的界面：哪天、哪个版本、崩了多少次、栈顶是什么 | 维修工单看板 |

> 一句话：本地调试是「我在现场看」，崩溃发送是「现场把证据寄给我」。两者用的证据**是同一份**（寄存器 + 栈 + 模块列表），只是搬运方式不同。

为什么在本模块标 ⚪ 跳读：这是 **crash-reporting 工程**（客户端 SDK、上报协议、符号服务器、去重聚合），属于服务端 / 发布流程，不是「拿 gdb 查 bug」的主线。但它跟本模块有一个真实的接口点，见下面第 4 条要点。

---

⚪ 跳读章，但它是前面所有 core 分析的「上游」：现场怎么被送出来。客户端 → 收集服务器 → 终端集成器，接口点是 `core_pattern` 管道。

## 官方小节清单（逐字核自清华社目录）

| 小节 | 官方标题 | 页 | 用大白话说是什么 | 笔记 |
|------|----------|-----|------------------|------|
| 13.1 | 客户端 | 266 | 崩的时候在本机抓现场、生成报告 | [13.1 篇](./13.1-客户端.md) |
| 13.2 | 远程报告收集服务器 | 267 | 收报告、存报告、符号化 | [13.2 篇](./13.2-远程报告收集服务器.md) |
| 13.3 | 终端集成器 | 268 | 把报告汇成人能看的看板 | [13.3 篇](./13.3-终端集成器.md) |
| 13.4 | 本章小结 | 268 | —— | [13.4 篇](./13.4-本章小结.md) |

> **本层规范**：一个官方二级小节 = 一篇独立笔记；三级小节（`X.Y.Z`）不单开文件，作为所属篇内 `###`；本章「小结 / 实战故事」也照常单开一篇。
> **诚实边界**：小节号与页码来自官方目录，笔记内容是「这一节在解决什么问题」的导读，**不是原书正文复述**；书里的案例、命令输出、截图请看纸书。

## 自查清单（读完本章能回答什么）

1. core_pattern 的管道语法是什么、为什么要以 | 开头？
2. 崩溃报告里最少要带哪些字段？
3. 为什么收集服务器要做去重与限流？
4. 嵌入式现场没网时这一章怎么退化？

## 和 `symptom/` 已有笔记怎么对上

| 想深入 | 去哪篇 |
|--------|--------|
| 本地 core 怎么产生、`ulimit -c` / `core_pattern` / `systemd-coredump` | [2.4 core dump 配置](../../symptom/chapter-02-crash/notes/04-core-dump-config.md) |
| 拿到 core 后怎么加载、看栈 | [2.5 加载 core 与 backtrace](../../symptom/chapter-02-crash/notes/05-load-core-backtrace.md) |
| core 文件格式的理论出处 | [书 Ch6 `6.3.10`](../06-process-image/6.3-进程映射表.md) · [4.4 ELF 与 DWARF](../../../01.7-platform-toolchain/04-linux-gnu/4.4-ELF与DWARF.md) |
| 调试信息与 bin 分离 / build-id | [4.4 ELF 与 DWARF](../../../01.7-platform-toolchain/04-linux-gnu/4.4-ELF与DWARF.md) · [Ch1 全链路](../../symptom/chapter-01-methodology/notes/05-build-to-debug-pipeline.md) |
| 信号与监控子进程（僵尸 / SIGCHLD） | [03 TLPI Ch26 监控子进程](../../../03-linux-userspace-api/chapter-26-monitoring-child-processes/README.md) |

---

## 书里没讲、本模块补了什么

| 缺口 | 补位 |
|------|------|
| **本地 core 的完整配置链** | 书直接假定报告已经生成；[2.4](../../symptom/chapter-02-crash/notes/04-core-dump-config.md) 补 `ulimit` / `core_pattern` / `systemd-coredump` 逐项实测口径 |
| **`core_pattern` 管道 = 本地调试接上报的开关** | 本模块点明这层衔接，书里三层架构没有落到 Linux 具体机制 |
| **调试段分离 / build-id / 符号服务器** | [4.4 ELF 与 DWARF](../../../01.7-platform-toolchain/04-linux-gnu/4.4-ELF与DWARF.md) 讲清 `.debug_*` 不带 `SHF_ALLOC`，`objcopy -O binary` 不进固件 |
| **async-signal-safe 的硬约束** | 书没强调；这是自己写崩溃处理器最容易翻车的地方 |
| **嵌入式现场约束** | 板子常没有网络 / 没有写 flash 的余量，通常用「少量日志 + 复位前写一小段 RAM/备份寄存器」代替完整上报 |

---

## HFT / 嵌入式关联（章级）

- **量产嵌入式设备**：现场没有串口、没有 gdbserver、OTA 前也拿不回设备，崩溃上报几乎是唯一手段；但板端带宽与 flash 有限，通常只上报栈顶若干帧 + build-id，符号化放在服务器。
- **Pi 5 开发态**：有网络有 gdbserver，反而用不上这章，直接走 [Ch16 远程调试](../16-remote-debugging/README.md)。
- **HFT 交易进程**：绝不允许在 SIGSEGV 处理器里做磁盘 IO / 网络上报（不确定延迟、可能卡住风控线程）。实际做法是**进程隔离 + 快速失败 + 旁路监控**，崩溃信息由外部 watchdog 采集，与书里「客户端自己发」的模型不同。
- **合规**：崩溃报告可能含内存里的订单 / 客户数据，上报前要脱敏，这也是纯技术方案之外必须考虑的一层。

---

## 本章可运行实验（本轮未实跑，需在 Linux / Pi 5 上验证）

`crash_probe.c`：演示「信号处理器里只用 async-signal-safe 调用」，以及 `core_pattern` 管道这个接口点。

```c
#include <signal.h>
#include <unistd.h>
#include <string.h>

static void handler(int sig) {
    const char msg[] = "caught fatal signal, writing minimal record\n";
    write(2, msg, sizeof(msg) - 1);
    _exit(128 + sig);
}

int main(void) {
    signal(SIGSEGV, handler);
    signal(SIGABRT, handler);
    volatile int *p = (volatile int *)0;
    *p = 1;
    return 0;
}
```

```bash
gcc -g -O0 -o crash_probe crash_probe.c
./crash_probe; echo "exit=$?"

cat /proc/sys/kernel/core_pattern
ulimit -c unlimited
# echo '|/usr/local/bin/core-handler %p %E' > /proc/sys/kernel/core_pattern   # needs root
```

| 预期现象 | 说明 |
|----------|------|
| 程序输出那行英文记录并以 `139`（128+SIGSEGV）退出 | 处理器没调 `printf` / `malloc`，没有二次崩溃 |
| `cat core_pattern` 显示 `core` 或 `|/...` 管道形式 | 前者由内核写本地 core 文件，后者把 core 喂给用户态 handler —— 书 13.1 客户端的落点 |
| 配成管道后，`/usr/local/bin/core-handler` 收到 stdin 的 core 字节流 | 本地调试与三层上报架构的接口 |

**验证路径**：Linux / Pi 5；`core_pattern` 需 root，容器里通常是宿主机内核全局变量改不动（见 [Ch17](../17-containers/README.md) Q3）。Mac 上无 `/proc/sys/kernel/core_pattern`，不适用。
**翻车点**：把 `printf` 放进 handler 会死锁在 malloc 锁上（这正是在崩溃现场二次挂掉）；完整 minidump 生成（Breakpad / Crashpad）本轮**没有实跑**，上面程序只验证「最小安全记录」这一层，不冒充 SDK。

---

> 各小节篇里的「代码自测」是**概念自测题**；上面这份可运行 C 实验是**章级共享**的，避免同一份代码在每篇里重复。

## 衔接

下一章 [Ch14 内存泄漏](../14-memory-leaks/README.md) 是 🔴 精读，回到本模块最实用的内存主线。中间 [Ch15 协程](../15-coroutines/README.md) / [Ch16 远程调试](../16-remote-debugging/README.md) / [Ch17 容器世界](../17-containers/README.md) 分别是 ⚪ / 🟡 / ⚪，赶时间可以直接跳到 [Ch18 收官](../18-avoid-debugging/README.md)。

---

## 章级 Q&amp;A

<details>
<summary>本章剩余 Q&amp;A（未归入具体小节）</summary>

**Q1：这章为什么标跳读？**
因为它讲的是「崩溃上报系统怎么搭」（客户端 SDK + 收集服务器 + 看板），是发布 / 服务端工程，不是「拿 gdb 查一个 bug」的技能。对纯 C 嵌入式 / HFT 主线，先掌握 [Ch2 本地 core](../../symptom/chapter-02-crash/) 就够；真要做量产设备上报时再回来读这 4 页。

**Q2：为什么信号处理器里不能用 `printf`？**
因为进程已经处于「异步信号中断」状态，`printf` 内部的 malloc / stdio 锁可能正被中断的那个线程持有，再进去就是死锁或未定义行为；只有 async-signal-safe 函数（POSIX 有明确清单，如 `write` / `_exit` / `open`）保证可重入。工程上更稳的做法是让内核写 core、由**另一个进程**做符号化，处理器里只 `_exit`。

**Q3：有了崩溃上报，还要本地 core dump 吗？**
要。上报是裁剪过的「摘要」，复杂问题（堆被踩烂、需要翻全部内存）还得完整 core；而且本地复现时 core 是最快的路径。两者不是替代关系：`core_pattern` 管道正好让同一份 core 既能给本地 gdb，也能喂给上报客户端。

</details>

- [book/ 全书索引与两遍法](../README.md) · [两层导航与双向映射](../../BOOK-MAP.md) · [按症状查](../../symptom/)
