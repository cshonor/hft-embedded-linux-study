# Ch11 Core Analyzer（书 p236–246）

> 📖 主书《高效 C/C++ 调试》· 章节号 / 小节号 / 页码逐字核自[清华社官方目录](https://www.tup.tsinghua.edu.cn/booksCenter/bookcatalog?id=10204101)
> **章节导航**：← [Ch10 内存调试工具](./ch10-内存调试工具.md) · [book/ 索引](./README.md) · 下一章 → [Ch12 更多调试工具](./ch12-更多调试工具.md)
> **读/跳**：🟡 选读（学思路，不照搬工具）· 对应按症状层：[symptom/Ch2 崩溃](../symptom/chapter-02-crash/) `2.6`

---

## 先用人话说一遍（新手铺垫）

拿到一个 core，最常问的不是「崩在哪」，而是：

- 「这块被写坏的内存，**谁还指着它**？」（可能有人持有野指针）
- 「这个地址**属于哪个堆块**、多大、是不是已释放？」
- 「整个堆里有没有一片连续的可疑模式（比如全是 `0x41`）？」

Core Analyzer 是作者自研的工具，把这些查询做成命令。对多数人来说不必装它——**gdb 的 `x/` + `/proc/<pid>/maps` + ASan 能达成同类目的**。但书里那套「水平搜索 / 垂直搜索 / 内存模式分析」的**分类方式**很值得学，它把「在 core 里瞎翻」变成了有章法的四步。

> 生活类比：core 是一座被封存的城市。水平搜索 = 「全城挨家挨户问谁认识这个人」；垂直搜索 = 「拿着门牌号查这栋楼的档案」；堆遍历 = 「把全市仓库清点一遍找破损货架」。

---

## 书里这一章讲什么（官方目录逐节）

| 小节 | 官方标题 | 页 | 用大白话说是什么 |
|------|----------|-----|------------------|
| 11.1 | 使用示例 | 237 | 先跑一遍看效果 |
| 11.2 | 主要功能 | 239 | 四类查询 |
| 11.2.1 | 搜索引用的对象（水平搜索） | 239 | 扫全内存，找谁存着指向目标地址的值 |
| 11.2.2 | 查询地址及其底层对象（垂直搜索） | 240 | 给地址，查它落在哪个对象 / 堆块里 |
| 11.2.3 | 内存模式分析 | 241 | 找重复字节模式、可疑填充 |
| 11.2.4 | 查询堆内存块 | 242 | 这个地址属于哪个 malloc chunk |
| 11.2.5 | 堆遍历（检查整个堆以发现损坏并获取内存使用统计） | 242 | 全堆体检，找元数据损坏 |
| 11.3 | 本章小结 | 246 | —— |

---

## 要点逐条（新手版）

1. **「水平搜索」的 C 版做法**：在 gdb 里 `find /g <start>, <end>, <address>`（gdb 的 `find` 命令）扫一段内存找指针值；配合 `/proc/<pid>/maps` 限定可扫范围。命中地址再 `x/` 看上下文，判断是全局表、栈变量还是堆对象。
2. **「垂直搜索」的 C 版做法**：`info proc mappings` 看区域，再用 `x/16gx <addr>` 看附近字节；如果是堆块，向前看 chunk 头（注意依赖 glibc 版本，别当通用 API）。
3. **「内存模式分析」**对应书 [Ch3](./ch03-内存损坏.md) `3.2.1 初始调查` 里的「地址模式」：`0x41414141` 常是字符串溢出，全零常是未初始化 / 已释放，看起来像指针的值常是 UAF 残留。
4. **「堆遍历」的现成替代品**：valgrind memcheck 的泄漏报告、`malloc_stats()`、`MALLOC_CHECK_`（[Ch10](./ch10-内存调试工具.md)）都能给堆使用统计与损坏提示，不必自己遍历 chunk。

---

## 和 `symptom/` 已有笔记怎么对上

| 想深入 | 去哪篇 |
|--------|--------|
| gdb `x/` 看被写坏的内存、反推地址模式 | [2.6 深入内存分析](../symptom/chapter-02-crash/notes/06-analyze-corrupted-memory.md) |
| core 生成配置 / 加载 core / `bt full` | [2.4](../symptom/chapter-02-crash/notes/04-core-dump-config.md) · [2.5](../symptom/chapter-02-crash/notes/05-load-core-backtrace.md) |
| 堆元数据长什么样（垂直搜索的原理） | [Ch2 堆数据结构](./ch02-堆数据结构.md) |
| 现代替代品（ASan / valgrind） | [3.2 ASan](../symptom/chapter-03-memory/notes/02-addresssanitizer.md) · [3.1 valgrind](../symptom/chapter-03-memory/notes/01-valgrind-memcheck.md) |
| core 文件格式本身 | [Ch6 进程镜像](./ch06-进程镜像.md) `6.3.10` · [03 TLPI 22.1](../../03-linux-userspace-api/chapter-22-signals-advanced/notes/22.1-core-dump-files.md) |

---

## 书里没讲、本模块补了什么

| 缺口 | 补位 |
|------|------|
| Core Analyzer 是作者自研工具，**不是通用标准** | 本模块用 gdb `find` / `x/` + valgrind 达成同类查询，避免绑定单一工具 |
| 扫描范围怎么定 | [Ch6](./ch06-进程镜像.md) 的 `/proc/<pid>/maps` 与 `info proc mappings` |
| 零起点 core 读法 | [2.0′ 第一次段错误](../symptom/chapter-02-crash/notes/00a-first-segfault.md) → [2.5](../symptom/chapter-02-crash/notes/05-load-core-backtrace.md) 一条链 |
| 现代工具（ASan / LSan）替代堆遍历 | [Ch10](./ch10-内存调试工具.md) · [Ch14 内存泄漏](./ch14-内存泄漏.md) |

---

## HFT / 嵌入式关联

- **线上大 core 的水平搜索很贵**：几十 GB 的 core 扫一遍指针值耗时可观，实践里先按 `maps` 缩小到堆区 / 全局区，再查关键地址。
- **「谁还指着它」在对象池系统里特别有用**：HFT 常用定长对象池复用内存，UAF 后旧指针仍指向被复用的新对象，值看着合理但语义全错——水平搜索能找出那些遗留引用。
- **嵌入式 core 常常不完整**：裸机没有 MMU / core dump 机制，等价物是 HardFault 时把寄存器 + 一小片 RAM 通过 SWO / 串口吐出来，「垂直搜索」只能靠链接脚本的 map 文件手工做。

---

## 代码自测（本轮未实跑，需在 Linux / Pi 5 上验证）

`core_probe.c` + gdb 脚本（用 gdb 原生命令模拟书里的四类查询）：

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int *g_held;
int main(void) {
    int *p = malloc(sizeof(int));
    *p = 0x41414141;
    g_held = p;
    free(p);
    printf("g_held=%p\n", (void *)g_held);
    *(volatile int *)g_held = 1;
    return 0;
}
```

```gdb
set pagination off
info proc mappings
x/16gx g_held
find /g $sp, $sp+0x100000, g_held
bt full
```

```bash
ulimit -c unlimited
gcc -g -O0 -o core_probe core_probe.c && ./core_probe
gdb -batch -x core_probe.gdb ./core_probe core
```

| 预期现象 | 说明 |
|----------|------|
| `info proc mappings` 列出 core 里保存的区域 | 垂直搜索的范围依据 |
| `x/16gx` 显示 `0x41414141` 之类的可疑模式 | 内存模式分析 |
| `find /g ...` 命中 `g_held` 这个全局引用 | 水平搜索：谁还指着它 |

**验证路径**：Linux / Pi 5；Mac 本机不产标准 ELF core、无 gdb，本轮未实跑。
**翻车点**：`find` 的范围要写实际存在的映射区间，越界会报 `Unable to access memory`；`free` 后立刻写属于 UB，本例只为制造 core，真实排查请用 ASan 而非故意 UAF。

---

## 衔接

下一章 [Ch12 更多调试工具](./ch12-更多调试工具.md) 是 🔴 精读：strace / Perf / eBPF 三个工具 + 三个实战故事，是本模块 Ch5 行为、Ch6 性能两章的书里出处。本章选读跳过不影响。

---

<details>
<summary>Q&amp;A</summary>

**Q1：一定要装 Core Analyzer 吗？**
不必。它作者自研、维护有限；gdb `find` / `x/`、`info proc mappings`、valgrind 的泄漏报告已经覆盖同类需求。学它的**四种查询分类**比学命令更有价值。

**Q2：水平搜索为什么慢？**
它要扫 core 里所有可寻址内存找某个指针值。几十 GB 的 core 先按 `maps` 缩小范围（比如只扫堆 + 全局数据区），再查，能快一个数量级。

**Q3：「0x41414141」为什么是经典线索？**
`'A'` = `0x41`，字符串溢出常把缓冲区刷成一片 `AAAA`，于是被踩坏的指针 / 返回地址正好是 `0x41414141`。看到这个值，第一反应就该去找 `strcpy` / `sprintf` / 无长度检查的 `memcpy`。

</details>
