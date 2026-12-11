# 第 17 章 容器世界（书 p288–294）

> 📖 主书《高效 C/C++ 调试》· 严琦（Michael Yan）、卢宪廷 · 清华大学出版社 2024-01 · ISBN 9787302649717
> **章导航**：← [第 16 章](../16-remote-debugging/README.md) · [book/ 索引](../README.md) · [第 18 章](../18-avoid-debugging/README.md) →
> **读/跳**：⚪ 跳读 · 偏 C++ / 特定平台，纯 C 与嵌入式主线可先看章导航再决定。 · 对应按症状层：[symptom/chapter-05-behavior](../../symptom/chapter-05-behavior/)
> **本章规模**：6 个二级小节 → 6 篇笔记；0 个三级小节收进所属篇内 `###`。

---

## 这一章要解决什么

容器**不是虚拟机**。虚拟机是「另起一台电脑、另跑一个内核」；容器是「**同一个内核**，用 namespace 给进程戴上滤镜」——PID 编号、文件系统、网络、用户、cgroup 配额，都是被过滤后的视图。

这直接决定了「在容器里调试」和「在宿主机上调试」不是一回事：

| 你以为 | 实际 |
|--------|------|
| `ps` 看到的 pid 就是能 `gdb -p` 的 pid | PID namespace 里是另一套编号；宿主看到的是不同的 pid |
| 装了 gdb / strace 就能用 | seccomp 默认禁 `ptrace`，报 `Operation not permitted` |
| distroless 镜像里也能 `bash` 进去查 | 可能连 shell 都没有，工具得从外面送进去 |
| 进程「无故消失」是崩了 | 可能是 cgroup OOMKill，连 core 都没有 |
| `core_pattern` 我在容器里改一下就行 | 那是**宿主机内核的全局变量**，容器改不动 |

> 生活类比：不是换了台房子，是给同一个房子装了单向玻璃和隔音墙 —— 屋里的人看到的门牌号、听到的声音，都跟屋外不一样。调试工具拿到的也是「被过滤后的读数」。

---

⚪ 跳读章，但和 SWE-bench 评测 / Docker 主线意外相关：容器隔离解释了「为什么容器里 strace 跑不了、core_pattern 不生效」。

## 官方小节清单（逐字核自清华社目录）

| 小节 | 官方标题 | 页 | 用大白话说是什么 | 笔记 |
|------|----------|-----|------------------|------|
| 17.1 | 容器示例 | 288 | 起一个容器、看清隔离了什么 | [17.1 篇](./17.1-容器示例.md) |
| 17.2 | 容器应用 | 289 | 容器化部署的形态 | [17.2 篇](./17.2-容器应用.md) |
| 17.3 | C/C++容器调试 | 291 | 在容器里调 C/C++ 程序与本机有何不同 | [17.3 篇](./17.3-C-C-容器调试.md) |
| 17.4 | 实战故事10：CrashLoopBackOff | 292 | K8s 里反复重启 | [17.4 篇](./17.4-实战故事10CrashLoopBackOff.md) |
| 17.5 | 实战故事11：liveness failure | 292 | 健康检查把活进程杀了 | [17.5 篇](./17.5-实战故事11liveness-failure.md) |
| 17.6 | 本章小结 | 294 | —— | [17.6 篇](./17.6-本章小结.md) |

> **本层规范**：一个官方二级小节 = 一篇独立笔记；三级小节（`X.Y.Z`）不单开文件，作为所属篇内 `###`；本章「小结 / 实战故事」也照常单开一篇。
> **诚实边界**：小节号与页码来自官方目录，笔记内容是「这一节在解决什么问题」的导读，**不是原书正文复述**；书里的案例、命令输出、截图请看纸书。

## 自查清单（读完本章能回答什么）

1. 容器隔离靠哪两组内核机制？
2. 为什么容器里 attach/strace 常失败？
3. CrashLoopBackOff 与 liveness failure 各是什么现象？
4. 为什么不在 baseline 容器里装调试工具？

## 和 `symptom/` 已有笔记怎么对上

| 想深入 | 去哪篇 |
|--------|--------|
| `ptrace` / attach 权限、`Operation not permitted` 现场 | [5.4 attach 运行中进程](../../symptom/chapter-05-behavior/notes/04-attach-running-process.md) |
| strace 为什么在容器里跑不了、输出语义仍可实测 | [5.0′ 第一次 strace 实战](../../symptom/chapter-05-behavior/notes/00-first-strace-trace.md) · [书 Ch12](../12-more-debug-tools/README.md) Q2 |
| 「进程没了但没 core」→ 本地 core 配置与 `core_pattern` | [2.4 core dump 配置](../../symptom/chapter-02-crash/notes/04-core-dump-config.md) · [Ch13](../13-crash-reporting/README.md) |
| 「内存一直涨」→ 真泄漏 vs 缓存 vs OOMKill | [Ch14 内存泄漏](../14-memory-leaks/README.md) · [3.1 valgrind](../../symptom/chapter-03-memory/notes/01-valgrind-memcheck.md) |
| 卡住 / 反复重启的分诊动作 | [1.2 症状到工具](../../symptom/chapter-01-methodology/notes/02-symptom-to-tool.md) |
| 深入可观测（不装工具、不 attach） | [06.7 BPF 可观测](../../../06.7-bpf-observability/) |
| 书 `17.4` / `17.5` 两个故事 | ⚪ 本模块不覆盖，见 [BOOK-MAP 第三节](../../BOOK-MAP.md) |

---

## 书里没讲、本模块补了什么

| 缺口 | 补位 |
|------|------|
| **`--cap-add=SYS_PTRACE --security-opt seccomp=unconfined` 具体口径** | 书 `17.3` 只说「容器里调试有差异」；本模块给出放行命令与根因 |
| **`nsenter` / `kubectl debug` / `docker cp` 三种送工具方式** | 书未展开 distroless 场景 |
| **cgroup v2 `memory.events` 的 `oom_kill`** | 「无故被杀」的判定证据，书两个故事侧重 K8s 事件 |
| **`core_pattern` 是宿主全局 sysctl** | 本模块点明，避免读者在容器里白改 |
| **「不要在 baseline 容器里装工具」的工程纪律** | 见下节，与仓库评测主线直接相关 |
| **eBPF 无侵入观测替代 ptrace** | [06.7](../../../06.7-bpf-observability/) |

---

## HFT / 嵌入式关联（章级）

- **嵌入式**：板子一般跑裸机或精简 Linux，不跑 K8s；这一章的隔离概念主要用于「开发/复现环境」，不是板端调试。
- **HFT 生产**：容器化交易进程**禁止 ptrace / attach**（停顿延迟、风控超时），也禁止在镜像里塞调试工具（攻击面 + 镜像漂移）。观测交给旁路 [06.7](../../../06.7-bpf-observability/) 与结构化日志（[Ch18](../18-avoid-debugging/README.md)）。
- **与本仓库评测主线的关系（很实用）**：`03.6` 之外还有一条 SWE-bench 评测 / 策展主线，做法是「镜像以 tar.gz 加载、**baseline 容器保持原状**、代码变更一律放在一次性 `--rm` 容器里执行」。这其实就是本章第 3 条要点的工程化版本 —— **绝不在 baseline 容器里装 gdb/strace 或改配置**，那样会污染评测基线、让 baseline 与 gold 的对比失去意义。要调试某个 case，正确做法是另起一次性容器、显式加 `--cap-add=SYS_PTRACE --security-opt seccomp=unconfined`，跑完即弃。
- **`CrashLoopBackOff` 的通用读法**：`logs --previous` 拿上一次输出，再回 [Ch2](../../symptom/chapter-02-crash/) 分诊 —— 这套「先看结果层、再回崩溃层」的动作，和本模块 Ch1 的分诊树是同一套。

---

## 本章可运行实验（本轮未实跑，需在 Linux / Pi 5 上验证）



> 各小节篇里的「代码自测」是**概念自测题**；上面这份可运行 C 实验是**章级共享**的，避免同一份代码在每篇里重复。

## 衔接

下一章 [Ch18 尽量不要调试程序](../18-avoid-debugging/README.md) 是 🔴 精读，也是全书收官：**最好的调试是不用调试**。它把本模块 [Ch1 方法论](../../symptom/chapter-01-methodology/) 与 Ch3 的「盘前 ASan/UBSan/TSan」串成一个闭环，建议一定要读。

---

## 章级 Q&amp;A

<details>
<summary>本章剩余 Q&amp;A（未归入具体小节）</summary>

**Q2：容器里 `strace` / `gdb` 报 `Operation not permitted` 是什么问题？**
不是工具没装好，是 Docker 默认 seccomp profile 禁止 `ptrace` 系统调用。放行：`docker run --cap-add=SYS_PTRACE --security-opt seccomp=unconfined ...`。另外 attach 已运行进程还受宿主 `Yama ptrace_scope` 限制，而 `gdbserver` 启动新进程一般不受限 —— 两者别混为一谈（见 [Ch16](../16-remote-debugging/README.md)）。

**Q3：为什么我在容器里改 `core_pattern` 不生效？**
`/proc/sys/kernel/core_pattern` 是**宿主机内核的全局 sysctl**，不是 per-container 的；容器内的 `/proc/sys` 大多是只读挂载。要收 core 得在宿主层面配置，并给容器挂可写卷；或者干脆走 [Ch13](../13-crash-reporting/README.md) 的管道上报方案。同理，容器内「莫名被杀」先查宿主 `dmesg` / `memory.events`，别只盯着容器日志。

</details>

- [book/ 全书索引与两遍法](../README.md) · [两层导航与双向映射](../../BOOK-MAP.md) · [按症状查](../../symptom/)
