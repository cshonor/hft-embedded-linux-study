# 第 7 章 调试多线程程序（书 p171–179）

> 📖 主书《高效 C/C++ 调试》· 严琦（Michael Yan）、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717
> **章导航**：← [第 6 章](../06-process-image/README.md) · [book/ 索引](../README.md) · [第 8 章](../08-more-debugging-methods/README.md) →
> **读/跳**：🔴 精读 · 这一章是主线地基，建议按小节顺序读完并跑对应 demo。 · 对应按症状层：[symptom/chapter-04-concurrency](../../symptom/chapter-04-concurrency/)
> **本章规模**：6 个二级小节 → 6 篇笔记；0 个三级小节收进所属篇内 `###`。

---

## 这一章要解决什么

单线程 bug 是「照着菜谱做，某一步错了」；多线程 bug 是「两个厨师同时用同一口锅，先后顺序每次都不一样」。所以它的三个特征特别折磨人：

1. **偶发**：跑 100 次错 2 次；
2. **加日志就消失**：`printf` 改变了时序，等于换了调度；
3. **崩溃点不是根因点**：数据早被另一个线程改坏了，当前线程只是第一个读到坏值的。

书这一章先给两类主角：**竞争条件**（data race，结果依赖谁先跑完）和**死锁**（互相等对方手里的锁），再讲怎么判断「这到底是不是竞态」以及 gdb 手工调法。

> 生活类比：两个人同时往一个共享账本上写「+1」，都读到 5、都写回 6，于是两次操作只加了一。账本没坏，程序也没崩，只是钱少了——这就是最危险的「静默错误」。

首见术语：

| 术语 | 一句话 |
|------|--------|
| 数据竞争 (data race) | 两个线程无同步地访问同一内存，且至少一个在写 |
| 竞态条件 (race condition) | 结果依赖执行时序（比 data race 更宽） |
| 临界区 | 必须互斥执行的一段代码 |
| 死锁 | 两方各持一把锁、又等对方的锁，永久卡住 |
| AB-BA | 最典型的死锁模式：线程 1 按 A→B、线程 2 按 B→A 加锁 |
| happens-before | 同步建立的「先于」关系，没有它就没有顺序保证 |

---

这一章处理「时对时错」的并发 bug：先分清竞争条件与 data race，再讲调试手法与死锁。对应 symptom/Ch4 并发篇，书给概念，笔记给 TSan / Helgrind / rr 的可跑实测。

## 官方小节清单（逐字核自清华社目录）

| 小节 | 官方标题 | 页 | 用大白话说是什么 | 笔记 |
|------|----------|-----|------------------|------|
| 7.1 | 竞争条件 | 171 | 竞态是什么、怎么产生 | [7.1 篇](./7.1-竞争条件.md) |
| 7.2 | 它是竞争条件吗 | 172 | **分诊**：怎么确认眼前这个偶发 bug 是竞态 | [7.2 篇](./7.2-它是竞争条件吗.md) |
| 7.3 | 调试竞争条件 | 174 | gdb 手工调多线程的手法 | [7.3 篇](./7.3-调试竞争条件.md) |
| 7.4 | 实战故事 5：记录重要区域 | 175 | 真实案例（症状 / 分析调试） | [7.4 篇](./7.4-实战故事-5记录重要区域.md) |
| 7.5 | 死锁 | 177 | 死锁的识别与排查 | [7.5 篇](./7.5-死锁.md) |
| 7.6 | 本章小结 | 179 | —— | [7.6 篇](./7.6-本章小结.md) |

> **本层规范**：一个官方二级小节 = 一篇独立笔记；三级小节（`X.Y.Z`）不单开文件，作为所属篇内 `###`；本章「小结 / 实战故事」也照常单开一篇。
> **诚实边界**：小节号与页码来自官方目录，笔记内容是「这一节在解决什么问题」的导读，**不是原书正文复述**；书里的案例、命令输出、截图请看纸书。

## 自查清单（读完本章能回答什么）

1. 竞争条件（race condition）与 data race 是一回事吗？
2. 为什么加 printf 会让并发 bug 消失？
3. 确定性复现死锁的最小手法是什么？
4. TSan、Helgrind、rr 各自适合哪一步？

## 和 `symptom/` 已有笔记怎么对上

| 想深入 | 去哪篇 |
|--------|--------|
| 第一次数据竞争，逐行读 TSan 报告 | [4.0′ 第一次数据竞争](../../symptom/chapter-04-concurrency/notes/00-first-tsan-race.md) |
| `thread apply all bt` 看全线程现场、gdb 多线程命令 | [4.1 多线程调试](../../symptom/chapter-04-concurrency/notes/01-thread-debugging.md) |
| rr 可逆调试（书 `8.4` 对齐的一节） | [4.2 rr 可逆调试](../../symptom/chapter-04-concurrency/notes/02-rr-reversible-debugging.md) |
| TSan / Helgrind 报告解读、裸自增丢 50% 更新实测 | [4.3 TSan](../../symptom/chapter-04-concurrency/notes/03-threadsanitizer.md) |
| AB-BA 确定性死锁 + 看门狗 | [symptom/chapter-04-concurrency/code/](../../symptom/chapter-04-concurrency/code/) 的 `c4_2_deadlock.c` |
| 综合实战里的竞态 | [7.3 竞态 / TSan](../../symptom/chapter-07-case-study/notes/03-race-tsan.md) |

---

## 书里没讲、本模块补了什么

| 缺口 | 补位 |
|------|------|
| **TSan / Helgrind** | 书 `7.3` 用 gdb 手工调；[4.3](../../symptom/chapter-04-concurrency/notes/03-threadsanitizer.md) 给编译器插桩报告 |
| **确定性可复现的 demo** | `c4_1_data_race.c` 裸自增、`c4_2_deadlock.c` AB-BA + 看门狗自证 |
| **rr 逆向调试的实战口径** | [4.2](../../symptom/chapter-04-concurrency/notes/02-rr-reversible-debugging.md)（书 `8.4.1` 只给概念） |
| **零起点入口** | `4.0′` 从「退出码 0 但结果错」讲起 |
| HFT 场景 | 错单、盘前 TSan 防线、`g_running` 布尔标志也要 `atomic_int` 的实测 |

---

## HFT / 嵌入式关联（章级）

- **错单往往来自竞态不是逻辑错**：两个线程同时改订单状态，最终值取决于谁后写。这类 bug 不崩、不报错、只是钱不对，最危险。
- **一个真实教训**：本模块 `c7_1_trader.c` 九种跑法里，加了 TSan 后仍报 1 条 `g_running` 竞争——布尔标志也必须 `atomic_int`，`-DFIX_RUNNING` 才让报告静默。
- **嵌入式 RTOS**：FreeRTOS / Zephyr 的任务间共享变量与 Linux 线程同理，只是同步原语换成信号量 / 互斥量 / 队列；「volatile 不等于原子」这条在两个平台都成立。

---

## 本章可运行实验（本轮未实跑，需在 Linux / Pi 5 上验证）

`race_probe.c`（裸自增丢更新）：

```c
#include <stdio.h>
#include <pthread.h>
#define N 200000
static long counter = 0;
static void *worker(void *arg) {
    (void)arg;
    for (int i = 0; i < N; i++) counter++;
    return 0;
}
int main(void) {
    pthread_t a, b;
    pthread_create(&a, 0, worker, 0);
    pthread_create(&b, 0, worker, 0);
    pthread_join(a, 0); pthread_join(b, 0);
    printf("expected=%d got=%ld\n", 2 * N, counter);
    return 0;
}
```

```bash
gcc -g -O0 -pthread -o race_probe race_probe.c && for i in 1 2 3; do ./race_probe; done
gcc -g -O0 -pthread -fsanitize=thread -o race_tsan race_probe.c && ./race_tsan 2>&1 | head -20
gcc -g -O0 -pthread -o deadlock ../symptom/chapter-04-concurrency/code/c4_2_deadlock.c && timeout 3 ./deadlock
```

| 预期现象 | 说明 |
|----------|------|
| 非 TSan 版 `got` 常小于 `2*N`，且每次不同 | 两次读-改-写交叠，丢更新 |
| TSan 版报 `WARNING: ThreadSanitizer: data race` 并给两个线程的读写栈 | 工具把偶发变确定 |
| 死锁 demo 被 `timeout` 杀掉，`thread apply all bt` 显示两线程各卡在一把锁 | AB-BA 模式 |

**验证路径**：Linux / Pi 5；Mac 本机无 gcc，且 TSan 在 macOS 上支持有限，本轮未实跑。
**翻车点**：`counter++` 在 `-O2` 下可能被优化成寄存器累加再写回，现象变化；观察竞态用 `-O0`。另外 TSan 与 ASan 不能同时挂。

---

> 各小节篇里的「代码自测」是**概念自测题**；上面这份可运行 C 实验是**章级共享**的，避免同一份代码在每篇里重复。

## 衔接

下一章 [Ch8 更多调试方法](../08-more-debugging-methods/README.md) 从「具体 bug 类型」升到「方法论」：怎么重现偶发错误、分治法、保留调试历史、以及 rr 逆向调试——正好是本章「偶发难复现」的通解。

---

## 章级 Q&amp;A

<details>
<summary>本章剩余 Q&amp;A（未归入具体小节）</summary>

**Q1：`volatile` 能不能解决数据竞争？**
不能。`volatile` 只保证「每次都真的去内存读写」，不保证原子性、也不建立线程间 happens-before。计数器、标志位都要用原子类型或锁。本模块 `c7_1_trader.c` 的 `g_running` 就是活例子。

**Q3：死锁时 CPU 是 100% 吗？**
通常相反——线程都阻塞在 `futex` 等待，CPU 接近 0%，但服务不再响应。看门狗 / 心跳超时是发现它的常用手段，见 `c4_2_deadlock.c` 的实测。

</details>

- [book/ 全书索引与两遍法](../README.md) · [两层导航与双向映射](../../BOOK-MAP.md) · [按症状查](../../symptom/)
