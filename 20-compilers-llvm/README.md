# Compilers & LLVM（编译器与工具链）

> 仓库编号 **20** · **语言中立**模块 · 反哺 `01-c` / `04-cpp` / `07-arm` / `15-computer-architecture` / `17-rust-foundation`
> 编译器笔记（原 17/06）已并入本模块：[`06_Compilers-and-LLVM-Learning/`](./06_Compilers-and-LLVM-Learning/README.md)

---

## 为什么把 17/06 并进来（2026-12-12）

原先挂在 `17-rust-foundation` 下的 `06_Compilers-and-LLVM-Learning` 的定位是「**Rust 导出 IR 对照**」，
本模块承接**纯 C++ 工程**（用 LLVM API 写 C 编译器前端 + 自研后端）。
当时按「共享 LLVM IR、方向相反」分成 Rust 侧消费者 / C++ 侧生产者两处，并把 LLVM 视频课单开到 20。

做虚拟机（[`c-vm-lab`](https://github.com/cshonor/c-vm-lab)，跟 Tsoding `bm`）时需要编译前端与 IR 知识：
`basm` 汇编器、`debasm` 反汇编器、`bang` 编译到字节码都要用。编译器笔记散在 Rust 仓里不好取用，
于是把 17/06 **整体并入本模块**，集中为一个顶层入口。目录名沿用 `06_Compilers-and-LLVM-Learning`，
以保留 Git 重命名历史与既有引用；17 侧的交叉引用改为跨模块链接。

| 原判断 | 现在 |
|--------|------|
| 挂在 Rust 仓下有「语言 / 层级 / 读者」错位 | 仍成立，但结论从「单开 20」变成「把 06 也收进 20」 |
| `06` 是 Rust 主线最后一环 | 不再是 17 的一环，改由本模块统一索引 |
| 共享 LLVM IR、方向相反、两处互链 | 两处同在一个模块，仍按「读 IR / 写编译器」两种视角分用 |

本模块现在是**编译器 / LLVM / 虚拟机相关笔记的唯一顶层入口**：
`06_Compilers-and-LLVM-Learning/` 是已写完的书笔记，`01`–`03` 是任务节点。

---

## 任务节点（目录 = 任务，不是 = 书 / = 课）

| # | 任务节点 | 讲次 | 视频时长 | 要做出什么 | 验收标准 | 状态 |
|---|----------|:----:|:--------:|-----------|----------|:---:|
| **01** | [01-frontend-pipeline](./01-frontend-pipeline/README.md) | 1, 3–11 | 7.9 h | 跑通 **词法 → 语法 → AST → IR** 最小闭环 | 对一小段 C 子集 `.c` 输出合法 `.ll`，`lli` 能跑 | 待启动 |
| **02** | [02-c-semantics-to-ir](./02-c-semantics-to-ir/README.md) | 12–37 | 23.7 h<br>（必做 16.5） | C 语义落 IR：控制流 / 指针 / 数组 / 结构体 / 函数 | 覆盖 C 子集全部语义，IR 与 `clang -S -emit-llvm` **逐条对照** | 待启动 |
| **03** | [03-backend-riscv](./03-backend-riscv/README.md) | 38–61 | 17.6 h | 自研 RISC-V 后端：TargetMachine → DAGToDAG → AsmPrinter | 产出可汇编 `.s`，riscv 工具链能链接运行 | **冻结** |

**03 冻结理由**：课程第 **45 讲**确认目标平台是 **RISC-V**，而主线是 HFT + **aarch64**（Pi 5）——
后端细节跨 target 可迁移度很低。24 讲 / 视频 17.6 h（实际 26–35 h）投入产出不划算。
且 `./06_Compilers-and-LLVM-Learning/04_Learn-LLVM-17/Learn-LLVM-17-学习取舍.md` 已把同类内容（TableGen、指令选择、后端扩展）判为「**整段跳过**」。
先冻着，需要时再解冻。

### 真实时间账

| 路线 | 视频 | 实际投入（1.5–2×） |
|------|:----:|:------------------:|
| **01 + 02 必做**（推荐） | 24.4 h | **37–49 h** |
| 01 + 02 全做 | 31.6 h | 47–63 h |
| 全部 61 讲 | 49.2 h | 74–98 h |

---

## 资源（全部降级为 `_refs` 索引）

| 类型 | 入口 |
|------|------|
| LLVM 视频课（61 讲） | [`_refs/c-compiler-llvm-course.md`](./_refs/c-compiler-llvm-course.md) · **讲数 → 任务节点映射表** |

> **原则**：课程与书都只作 `_refs` 里的**工具索引**。学到哪讲，笔记写进对应**任务节点**目录，不按讲数建 61 个文件夹。

---

## 前置：C++ 最小子集（不是「学完 C++」）

LLVM 本体是 C++，但它用的是**非典型 C++**——禁用异常、禁用 RTTI，热路径用自研 ADT
（`SmallVector` / `StringRef` / `DenseMap`），并自研 RTTI（`isa<>` / `dyn_cast<>`）。

所以**不需要**先系统学完 C++：

- ✅ **走 [`_refs/cpp-minimum-for-llvm.md`](./_refs/cpp-minimum-for-llvm.md)**：P0 必做 10 项 + P1 建议 3 项，约 **30–40 小时**
- ✅ 笔记全在**本仓 [`04-cpp`](../04-cpp/README.md)**（751 篇真内容），**无需**去姊妹仓 `cpp-learning-notes`
- ⛔ 明确跳过：Effective STL、STL 源码剖析、C++17/20、并发 —— 对 LLVM 性价比低，理由见清单

```text
开课前 1 周：M0 核心 5 章（类 / 动态内存 / 拷贝控制 / OOP / 模板）
   ↓
刷课讲 1, 3–4（启航 + lexer + parser，不碰 C++ API，有缓冲）
   ↓
讲 5 前补：M1 现代 C++（auto / 智能指针 / 移动 / lambda）
   ↓
01-frontend-pipeline 验收（讲 11 单测）
```

> 讲 **5**（codegen）才第一次碰 `IRBuilder`，**不必等 C++ 全补完再开课**。

---

## 本模块的两层：书笔记 + 任务节点

```text
06_Compilers-and-LLVM-Learning（读 IR / 书笔记）   01–03 任务节点（写编译器 / C++ 工程）
Rust → AST → HIR → MIR ──┐                        C → AST ──────────────┐
                          ├──→ LLVM IR ←─────────────────────────────────┘
                          ↓                                   ↓
                    读 asm（HFT 优化）                   造机器码（03 后端·冻结）
```

| | `06_Compilers-and-LLVM-Learning` | `01`–`03` 任务节点 |
|---|---|---|
| 视角 | **消费者**：Rust 代码怎么变成 IR | **生产者**：怎么用 LLVM API 造 IR |
| 语言 | Rust（不写 C++） | C++ |
| 关键层 | **MIR**（Rust 独有） | 无 MIR 层 |
| 产出 | 读懂 rustc 的 MIR / IR / asm | 能造一个编译器 |
| 形态 | 已写完的 5 本子书 / 412 篇 md | 任务节点 + 验收口径 |

> **纠正一个常见说法**：「rustc 就是 LLVM」**不准确**。rustc **默认**用 LLVM 后端，但后端**可插拔**
> （另有 Cranelift / GCC / SPIR-V / NVVM）。且 rustc 走的是 `MIR → LLVM IR`，
> **MIR 这一层是 C 编译器路径没有的**。

### ⚠️ 前端部分与 01/03 重复 —— 请降级处理

`01` 任务（课程 3–11 讲：词法 → 语法 → AST → codegen）与
`06_.../01_Crafting-Interpreters`、`03_Build-Your-Own-Compiler` **是同一件事**，只是换成 C++ / LLVM 实现。

**所以 01 任务不是「再学一遍编译前端」，而是「把已学到的理论用 LLVM C++ API 落地」：**

| 已有 | 定位 | 与任务节点 |
|------|------|----------|
| `06_.../01_Crafting-Interpreters` | 前端直觉（手写解释器） | 理论基础 —— **不重复学** |
| `06_.../03_Build-Your-Own-Compiler` | 《自制编译器》C♭ → cbc | 同上 |
| `06_.../04_Learn-LLVM-17` | Rust 导出 IR 对照实验 | 与 01/02 任务互为 C++ 侧镜像 |
| `06_.../02_Compiler-Principles` | 《编译器工程》（橡书）理论 | 03 后端（冻结）的理论对照 |
| `06_.../05_rustc-pipeline` | MIR → LLVM IR → asm | **汇合点**：它看 IR 的输入，任务节点看 IR 的生成 |

**结论要想清楚**：如果目标是「理解 rustc 为什么生成这样的机器码」，那门课 **ROI 有限**——
rustc 的独特性在 MIR，而 C 编译器路径无 MIR，后端又冻结。
C++ 侧真正的独特价值只有一条：**LLVM C++ API 实操 + 造编译器的完整工程体验**。

---

## HFT / 嵌入式视角（真实收益边界）

**说清楚这门课能给你什么、不能给你什么：**

| 项 | 判断 |
|----|------|
| 能 | 彻底搞懂 **C 语义如何一步步落到 IR 再到机器码**；读懂 codegen、栈帧、调用约定 |
| 能 | 建立读汇编的底层直觉 —— 这是 HFT 延迟优化（内联、边界检查消除、panic 冷路径、LTO）的**前置能力** |
| 不能 | 不教延迟优化、cache、lock-free、网络协议 —— 这些在 `14-hft-engineering` |
| 不能 | 不教 Rust —— 它与 `17-rust-foundation` 的关系是「底层原理支撑」，不是语法 |

**性价比更高的取法**：01 全做 + 02 的**必做 15 讲**（合计 25 讲 / 视频 24.4 h，实际约 **37–49 h**）
即可覆盖读 codegen 所需的全部直觉；02 选做 11 讲可只记要点，03 后端默认不动。
省下的时间优先给 `14-hft-engineering` 与 TLPI。
