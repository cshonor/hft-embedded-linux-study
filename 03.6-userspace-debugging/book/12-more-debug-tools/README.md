# 第 12 章 更多调试工具（书 p247–264）

> 📖 主书《高效 C/C++ 调试》· 严琦（Michael Yan）、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717
> **章导航**：← [第 11 章](../11-core-analyzer/README.md) · [book/ 索引](../README.md) · [第 13 章](../13-crash-reporting/README.md) →
> **读/跳**：🔴 精读 · 这一章是主线地基，建议按小节顺序读完并跑对应 demo。 · 对应按症状层：[symptom/chapter-05-behavior](../../symptom/chapter-05-behavior/)
> **本章规模**：7 个二级小节 → 7 篇笔记；6 个三级小节收进所属篇内 `###`。

---

## 这一章要解决什么

前面 11 章基本围着「内存和崩溃」转。这一章换视角：**程序没崩，但它做了不该做的事，或者慢得离谱**。三类工具上场：

| 工具 | 看什么 | 典型问题 |
|------|--------|----------|
| **strace** | 系统调用（内核入口） | 卡在哪个 `read`、多余 syscall、僵尸进程、链接问题 |
| **ltrace**（书没讲） | 库函数（用户态） | `malloc` / `memcpy` 层面的行为 |
| **Perf** | CPU 热点、cache miss | 太慢、CPU 高、延迟毛刺 |
| **eBPF** | 运行时动态追踪 | 生产环境不重启地观测 |

书这一章篇幅很紧（strace 约 2 页、Perf 约 1 页、eBPF 约 5 页），但它是本模块 Ch5 / Ch6 两整章的**出处**——书给引子，本模块把它展开成可跑的五篇 + 三篇。

> 生活类比：strace 是「看这人给前台打了哪些电话」，ltrace 是「看他在办公室里找了哪些同事」，perf 是「掐表看他时间花在哪」，eBPF 是「不打断营业、在门口装个计数器」。

---

这一章讲活体观测：strace（系统调用）、Perf（CPU 热点）、eBPF（动态追踪），加三个实战故事。对应 symptom/Ch5 行为与 Ch6 性能两章。

## 官方小节清单（逐字核自清华社目录）

| 小节 | 官方标题 | 页 | 用大白话说是什么 | 笔记 |
|------|----------|-----|------------------|------|
| 12.1 | strace | 247 | 系统调用追踪 | [12.1 篇](./12.1-strace.md) |
| 12.2 | 实战故事 7：僵尸进程 | 248 | 遇到难题 → 揭示 bug 的真相 | [12.2 篇](./12.2-实战故事-7僵尸进程.md) |
| 12.3 | Perf | 249 | 性能采样简介 | [12.3 篇](./12.3-Perf.md) |
| 12.4 | eBPF | 250 | 动态追踪 | [12.4 篇](./12.4-eBPF.md) |
| 12.5 | 实战故事 8：链接问题 | 255 | 切入 → 更奇怪的事情 → 柳暗花明 → 补充 → 结论 | [12.5 篇](./12.5-实战故事-8链接问题.md) |
| 12.6 | 实战故事 9：临时变量的生命周期 | 261 | 返回局部变量地址 / 栈上 UAF | [12.6 篇](./12.6-实战故事-9临时变量的生命周期.md) |
| 12.7 | 本章小结 | 264 | —— | [12.7 篇](./12.7-本章小结.md) |
| 12.1.1 | 常用功能 | 247 | 基本用法 | ↳ 并入 [12.1 篇](./12.1-strace.md) |
| 12.1.2 | 常用附加选项 | 248 | `-c` 统计 / `-f` 跟子进程 / `-p` attach | ↳ 并入 [12.1 篇](./12.1-strace.md) |
| 12.4.1 | 准备环境 | 251 | 装工具 / 内核配置 | ↳ 并入 [12.4 篇](./12.4-eBPF.md) |
| 12.4.2 | 编写代码 | 251 | 写 BPF 程序 | ↳ 并入 [12.4 篇](./12.4-eBPF.md) |
| 12.4.3 | 编译程序 | 252 | 编译 | ↳ 并入 [12.4 篇](./12.4-eBPF.md) |
| 12.4.4 | 加载和运行程序 | 254 | 加载执行 | ↳ 并入 [12.4 篇](./12.4-eBPF.md) |

> **本层规范**：一个官方二级小节 = 一篇独立笔记；三级小节（`X.Y.Z`）不单开文件，作为所属篇内 `###`；本章「小结 / 实战故事」也照常单开一篇。
> **诚实边界**：小节号与页码来自官方目录，笔记内容是「这一节在解决什么问题」的导读，**不是原书正文复述**；书里的案例、命令输出、截图请看纸书。

## 自查清单（读完本章能回答什么）

1. strace 和 ltrace 的观测层级差在哪？
2. strace -c / -f / -p 各用于什么？
3. Perf 与 eBPF 分别适合性能问题的哪一步？
4. 僵尸进程为什么 ps 里还在、CPU 却是 0？

## 和 `symptom/` 已有笔记怎么对上

| 想深入 | 去哪篇 |
|--------|--------|
| strace 入门（三段式读法、卡住行识别） | [5.0′ 第一次 strace 实战](../../symptom/chapter-05-behavior/notes/00-first-strace-trace.md)、[5.1 strace 入门](../../symptom/chapter-05-behavior/notes/01-strace-basics.md) |
| `-c` / `-f` / `-p attach` 系统化 | [5.2 strace 实战分析](../../symptom/chapter-05-behavior/notes/02-strace-practical-analysis.md)、[5.4 attach 运行中进程](../../symptom/chapter-05-behavior/notes/04-attach-running-process.md) |
| ltrace / PLT / GOT 拦截（书 `12.5` 链接问题的原理） | [5.3 ltrace 库调用追踪](../../symptom/chapter-05-behavior/notes/03-ltrace-library-calls.md) |
| Perf 采样 / 火焰图 / 自写采样器 | [6.0′](../../symptom/chapter-06-performance/notes/00-first-perf.md)、[6.1 perf 基础](../../symptom/chapter-06-performance/notes/01-perf-basics.md)、[6.2 火焰图](../../symptom/chapter-06-performance/notes/02-flamegraph.md) |
| eBPF 深入 | [06.7 BPF 可观测](../../../06.7-bpf-observability/) |
| 书 `12.2` 僵尸进程对照 | [03 TLPI Ch26 监控子进程](../../../03-linux-userspace-api/chapter-26-monitoring-child-processes/README.md) |

---

## 书里没讲、本模块补了什么

| 缺口 | 补位 |
|------|------|
| **ltrace 系统化** | 书只讲 strace；[5.3](../../symptom/chapter-05-behavior/notes/03-ltrace-library-calls.md) 讲 PLT/GOT 拦截与三份可跑 demo |
| **attach 运行中进程**（`-p` / `ptrace` 权限 / fork 跟随） | [5.4](../../symptom/chapter-05-behavior/notes/04-attach-running-process.md) |
| **火焰图、自写采样器实测** | 书 `12.3` 约 1 页；[6.2](../../symptom/chapter-06-performance/notes/02-flamegraph.md) 与 `c6_2_self_sampler.c`（`slow_sqrt` 占 87.8% 热点表） |
| **访存顺序 11.2× 差距** | `c6_1_cache_miss.c` 实测 |
| **零起点入口** | `5.0′` / `6.0′` 两篇解剖课 |
| 命令权威 | strace / perf / rr 官方手册，书教思路不列全命令 |

---

## HFT / 嵌入式关联（章级）

- **「多余 syscall」在低延迟里是钱**：一次本可避免的 `gettimeofday` / `read` 就是几百纳秒；strace `-c` 统计能直接把这类浪费揪出来，配合 `vdso` / 批量读取优化。
- **eBPF 是生产环境唯一低侵入的观测手段**：不重启、不改代码，挂 uprobe 就能看某个函数的延迟分布；但本模块主线是「正确性调试」，可观测性交给 06.7。
- **嵌入式板端**：strace 在 Pi 5 可用，Perf 需要内核 `PERF_EVENTS`；eBPF 在 Pi 5 内核 `DEBUG_INFO_NONE=y` 缺 BTF 时 CO-RE 受阻，先走 bpftrace 与非 CO-RE 路径（[06.7](../../../06.7-bpf-observability/)）。

---

## 本章可运行实验（本轮未实跑，需在 Linux / Pi 5 上验证）

`trace_probe.c`（制造 syscall 与卡住点）：

```c
#include <stdio.h>
#include <unistd.h>
#include <sys/types.h>
#include <sys/wait.h>
int main(void) {
    pid_t p = fork();
    if (p == 0) { write(1, "child\n", 6); _exit(0); }
    printf("parent waiting\n");
    waitpid(p, 0, 0);
    return 0;
}
```

```bash
gcc -g -O0 -o trace_probe trace_probe.c
strace -c ./trace_probe
strace -f -e trace=clone,wait4,write ./trace_probe
strace -c -p $(pidof trace_probe)   # attach 场景另开终端跑长驻程序
perf stat -e cache-misses,cycles ./trace_probe
```

| 预期现象 | 说明 |
|----------|------|
| `strace -c` 给出各 syscall 次数 / 耗时 / 错误数汇总 | 先统计再细看，性价比最高 |
| `-f` 输出里能同时看到父与子的 `clone` / `wait4` / `write` | 书 `12.2` 僵尸进程故事的观察手段 |
| `perf stat` 给出 cycles 与 cache-misses | 书 `12.3` 的最小实证 |

**验证路径**：Linux / Pi 5（需 `perf` 与内核 `PERF_EVENTS`）；Mac 用 `dtruss` / `dtrace` 口径不同，本轮未实跑。
**翻车点**：容器内 `ptrace` 常被 seccomp 限制，strace / gdb attach 会 `Operation not permitted`；本模块 [5.0′](../../symptom/chapter-05-behavior/notes/00-first-strace-trace.md) 明确标注「在容器里跑不了 strace，但输出语义可以实测」。`perf` 需要 `/proc/sys/kernel/perf_event_paranoid` 放宽。

---

> 各小节篇里的「代码自测」是**概念自测题**；上面这份可运行 C 实验是**章级共享**的，避免同一份代码在每篇里重复。

## 衔接

下一章 [Ch13 崩溃发送机制](../13-crash-reporting/README.md) 是 ⚪ 跳读，讲崩溃上报工程（客户端 / 收集服务器 / 集成器），与本地调试主线关系不大。继续主线请去 [Ch14 内存泄漏](../14-memory-leaks/README.md)。

---

## 章级 Q&amp;A

<details>
<summary>本章剩余 Q&amp;A（未归入具体小节）</summary>

**Q2：`strace -p` attach 会不会影响线上进程？**
会。ptrace 会让目标在每次 syscall 处停下，开销明显且可能触发超时；生产环境优先用 eBPF / 采样 profiler，见 [5.4](../../symptom/chapter-05-behavior/notes/04-attach-running-process.md)。

**Q3：书里 eBPF 只有 5 页，够用吗？**
不够，本来就是引子。系统学请走 [06.7 BPF 可观测](../../../06.7-bpf-observability/)；Pi 5 上还要注意内核缺 BTF 导致 CO-RE 受阻，先走 bpftrace 与非 CO-RE 路径。

</details>

- [book/ 全书索引与两遍法](../README.md) · [两层导航与双向映射](../../BOOK-MAP.md) · [按症状查](../../symptom/)
