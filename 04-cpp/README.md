# 04 · C++ 学习链

**文件夹 `04`** · [OUTLINE](./OUTLINE.md) · [README](../README.md)

> **定位：** 本仓库 **M4 PNP / muduo**（C++ 网络编程）、**[14 HFT](../14-hft-engineering/)** 的 C++ 前置。  
> **笔记正文已在本目录：** 自 [cpp-learning-notes](https://github.com/cshonor/cpp-learning-notes) 复制，按 M0–M7 六个模块组织（每个模块内部书从 01 开始编号）。  
> **C 语言** 在本仓 [01-c-language](../01-c-language/)（不要在这里重复啃 K&R）。

上游全书目录备份 → [README.external.md](./README.external.md)

---

## 学习路线（新手向 · 详细版）

> **定位：** 本节是 `OUTLINE.md`（精简里程碑表）的**新手友好展开版**。OUTLINE 讲"按 HFT 链怎么插"，本节讲"作为新手怎么一本一本啃"。
>
> **核心原则：原理 > 语法版本，Modern 先于 muduo，并发先于 HFT。** 10 本书里只有 3 本是"硬门槛"（不读后面走不动），其余都是按需查或进阶选读。

---

## 一、整体路线图（六层，从上到下就是阅读顺序）

```
┌─────────────────────────────────────────────────┐
│ M0 · 入门语法（可选）                            │
│   01 C++ Primer 5e —— 只读 Part I + 标准库基础   │
└──────────────────────┬──────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────┐
│ M1 · 现代 C++ 门槛 🔴 硬门槛，全书精读           │
│   01 Effective Modern C++ —— C++11/14 分水岭    │
│   （穿插查 M5·01 Effective STL 配对读）          │
└──────────────────────┬──────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────┐
│ M2 · 对象模型 🔴 硬门槛                          │
│   01 深度探索 C++ 对象模型 —— 编译器实现视角     │
└──────────────────────┬──────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────┐
│ M3 · 并发编程 🔴 硬门槛                         │
│   01 C++ 并发编程实战 —— 多线程全流程            │
└──────────────────────┬──────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────┐
│ M4 · C++ 网络编程 🔴                             │
│   陈硕 PNP —— UNP 实验 ×9 + muduo 主线 ×4        │
└──────────────────────┬──────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────┐
│ M5 / M6 · 工具书穿插（按需查，别顺序读）        │
│   M5 STL：01 Effective STL · 02 STL 源码剖析     │
│   M6 经典规范：01 Effective C++ · 02 More        │
└──────────────────────┬──────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────┐
│ M7 · 进阶标准（可选，用到再查）                  │
│   01 C++17 · 02 C++20                            │
│   （STL 源码剖析见 M5，如未读可放这）            │
└─────────────────────────────────────────────────┘
```

**记住一件事：模块按 M0→M1→M2 对象模型→M3 并发→M4 网络编程→M5/M6（穿插）→M7 的顺序读。** 每个模块内部书从 01 开始编号；M5/M6 是"碰到问题再查"的工具书层，别从头顺序啃，否则会卡在老 C++ 条目里耗尽耐心，还没碰到现代写法。

---

## 二、M0 · 入门语法（可选）

### 01 C++ Primer 5e

| 项目 | 说明 |
|------|------|
| **定位** | 语法扫盲字典，不是"精通"教材 |
| **怎么读** | **只读下面列的新手必读章节**，其余跳过 |
| **验收** | 能写 `vector`/`string`、引用、简单类、析构、智能指针基础 |
| **预计时间** | C 基础扎实：1–2 周翻完；零基础：3–4 周 |

#### 新手必读章节（有 C 基础，只读这些就够进 M1）

| 章 | 目录 | 为什么读 | 优先级 |
|----|------|----------|--------|
| **ch01** | [入门](./M0-entry-syntax/01-C++Primer/ch01-getting-started/) | 快速翻，了解编译流程 | ⭐ |
| **ch02** | [变量与基本类型](./M0-entry-syntax/01-C++Primer/ch02-variables-and-basic-types/) | 和 C 的差别（`auto`、`constexpr`、`enum class`） | ⭐⭐⭐ |
| **ch03** | [string、vector、数组](./M0-entry-syntax/01-C++Primer/ch03-strings-vectors-arrays/) | C++ 替代 `char*`/裸数组的标准方式 | ⭐⭐⭐ |
| **ch04** | [表达式](./M0-entry-syntax/01-C++Primer/ch04-expressions/) | 类型转换、运算符，和 C 类似但要看 `bool`/`constexpr` | ⭐⭐ |
| **ch05** | [语句](./M0-entry-syntax/01-C++Primer/ch05-statements/) | 和 C 几乎一样，快速翻 | ⭐ |
| **ch06** | [函数](./M0-entry-syntax/01-C++Primer/ch06-functions/) | 引用传参、默认参数、函数重载 —— C 没有的 | ⭐⭐⭐ |
| **ch07** | [类](./M0-entry-syntax/01-C++Primer/ch07-classes/) | **核心**：构造/析构/拷贝/this/const 成员 | ⭐⭐⭐ |
| **ch08** | [IO 库](./M0-entry-syntax/01-C++Primer/ch08-iostream-library/) | `cin`/`cout`/`fstream` 基础，写测试要用 | ⭐⭐ |
| **ch12** | [动态内存](./M0-entry-syntax/01-C++Primer/ch12-dynamic-memory/) | **智能指针入门**，衔接 M1 的 `unique_ptr`/`shared_ptr` | ⭐⭐⭐ |
| **ch13** | [拷贝控制](./M0-entry-syntax/01-C++Primer/ch13-copy-control/) | 拷贝构造/赋值/析构/移动 —— 衔接 M1 的 move 语义 | ⭐⭐⭐ |

#### 新手跳过章节（用到再查，别现在啃）

| 章 | 目录 | 为什么跳 |
|----|------|----------|
| ch09–11 | 顺序容器/泛型算法/关联容器 | 用到时查 Effective STL（05）更高效 |
| ch14 | 运算符重载 | 碰到再学 |
| ch15 | OOP（继承/多态） | **M1 之后再读**，先懂基类再谈继承 |
| ch16 | 模板与泛型编程 | **M1 之后再读**，模板需要现代 C++ 基础 |
| ch17 | 标准库特殊设施 | `tuple`/`regex`/`random`，用到再查 |
| ch18 | 大程序工具 | 异常/命名空间/多重继承，进阶 |
| ch19 | 特殊工具与技巧 | RTTI/位域/extern，专家级 |

**新手最常犯的错：** 把这本 900 多页当教材从头啃，会拖垮节奏。**只读上面 10 章（ch01–08 + ch12 + ch13）**，读完直接进 M1（01 Effective Modern C++）。模板那几章等 M1 之后回来读更顺。

---

## 三、M1 · 现代 C++ 门槛 🔴（硬门槛 · 全书精读）

### 01 Effective Modern C++

> **这是整个学习链的转折点。** C++11/14 是分水岭，老 C++ 和现代 C++ 是两种写法。这 42 条不过，后面 muduo 的回调、移动语义、智能指针全部看天书。

| 项目 | 说明 |
|------|------|
| **定位** | 现代 C++（11/14）最佳实践，42 条 |
| **怎么读** | **逐条精读**，每条都要写代码验证 |
| **不能跳** | 全书都是重点 |
| **验收** | 能读 muduo 里 `shared_ptr`/回调/移动语义不懵 |
| **预计时间** | 4–6 周（42 条，每天 1–2 条） |
| **何时读** | 03 TLPI 之后、M2 对象模型之前 |
| **配对读** | 条款 6（`vector<bool>`）、42（`emplace`）沾 STL 时，穿插翻 [M5·01 Effective STL](./M5-STL/01-Effective-STL/) 对应条目 |

### 章节重点（8 章，按读序）

#### Ch1 · 类型推导（条款 1–4）
- **条款 1** 模板类型推导三规则 —— `T`、`T&`、`T&&` 三种形参如何推导
- **条款 2** `auto` 推导 —— 和模板几乎一样，但 `auto` 对 `{}` 推导出 `initializer_list`
- **条款 3** `decltype` —— `decltype(x)` vs `decltype((x))`（后者返回引用，巨坑）
- **条款 4** 查看推导结果的三种方法 —— IDE、编译错误、`std::type_info`

**新手要点：** `auto` 用起来爽，但要记住 `auto x = {1}` 推出的是 `initializer_list<int>` 不是 `int`。

#### Ch2 · auto（条款 5–6）
- **条款 5** 优先用 `auto` —— 少写类型、避免未初始化、避免类型不匹配
- **条款 6** `auto` 的陷阱 —— `vector<bool>` 代理类型、显式类型初始化习惯 `auto b = static_cast<bool>(vb[0])`

**新手要点：** `vector<bool>` 不是存 `bool`，是存 bit，`[]` 返回代理类型。用 `auto` 接会拿到悬垂引用。

#### Ch3 · 移步现代 C++（条款 7–10）
- **条款 7** `{}` 初始化 —— 防窄化，但会优先匹配 `initializer_list` 构造函数（陷阱）
- **条款 8** `nullptr` 替代 `0`/`NULL` —— 指针就是指针，别和整数混淆
- **条款 9** `using` 替代 `typedef` —— 别名模板更清晰
- **条款 10** `enum class` —— 强类型枚举，不污染外层命名空间

#### Ch4 · 智能指针（条款 11–22）⭐ 核心
- **条款 18–22** 是重点：`unique_ptr` 零开销、`shared_ptr` 控制块 + 原子计数代价、`weak_ptr` 破环、`make_unique`/`make_shared` 异常安全
- **Pimpl 惯用法** —— 指针实现，降低编译依赖

**新手要点：** 优先 `unique_ptr`，需要共享才用 `shared_ptr`。`shared_ptr` 的原子计数有开销，HFT 热路径别用。

#### Ch5 · 右值/移动/转发（条款 23–30）⭐ 核心
- **条款 23** `std::move` 不移动任何东西，只是个 cast
- **条款 24** 万能引用 `T&&` —— 右值引用不是万能引用
- **条款 25** 对万能引用用 `std::forward`，对右值引用用 `std::move`
- **条款 28** 引用折叠四规则 —— `& + && = &`，`&& + && = &&`
- **条款 29** 假定移动操作不存在/不便宜/不做用

**新手要点：** `move` 只是申请移动，对方接不接是另一回事。`const` 对象没法移动，会退化成拷贝。

#### Ch6 · Lambda（条款 31–34）
- **条款 31** lambda 捕获 `[=]` 捕获 `this` 的隐患（C++17 用 `[*this]`）
- **条款 32** 初始化捕获 —— C++14，`[p = std::move(ptr)]`
- **条款 33** 泛型 lambda —— `auto` 参数，C++14
- **条款 34** lambda vs `bind` —— 优先 lambda

#### Ch7 · 并发 API（条款 35–38）
- **条款 35** `async` 默认策略延迟执行 —— 不一定真异步
- **条款 36** `future` 析构会阻塞（`async` 启动的）
- **条款 37** `atomic` vs `volatile` —— `volatile` 不保证线程安全，`atomic` 才保证
- **条款 38** 线程句柄析构行为

**新手要点：** `volatile` 是给硬件寄存器/信号处理用的，**不是给多线程用的**。多线程用 `atomic`。这点和 Java 的 `volatile` 完全不同，别混淆。

#### Ch8 · 杂项（条款 39–42）
- **条款 41** 按值传参的条件 —— 可拷贝、移动便宜、可复制构造
- **条款 42** `emplace` vs `insert` —— `emplace` 避免临时对象，但有异常安全陷阱

### M1 验收自测（能答上来就过关）
1. `auto x = {1};` 推出什么类型？为什么？
2. `vector<bool>` 的 `[]` 返回什么？为什么 `auto b = vb[0]` 有坑？
3. `unique_ptr` 和 `shared_ptr` 的开销差别在哪？
4. `std::move` 到底做了什么？
5. `volatile` 能保证多线程安全吗？为什么？

<details>
<summary>参考答案</summary>

1. **`std::initializer_list<int>`**。`auto` 遇到花括号初始化列表时走"特殊规则"：把它推导成 `initializer_list<T>`，而不是 `int`。所以 `auto x = {1};` 的 `x` 是一个 `initializer_list<int>`；写成 `auto x{1}`（C++17 起）才是 `int`；`auto x = {1, 2.0};` 会推导失败（元素类型不统一）。

2. **`vector<bool>` 的 `[]` 返回代理对象 `std::vector<bool>::reference`**（因为 `vector<bool>` 是位压缩特化，无法返回真正的 `bool&`）。`auto b = vb[0];` 会把代理拷贝下来 —— 一旦原 vector 被改动/销毁，代理里那个指向内部存储的指针/位偏移就悬空了；且 `auto` 拿到的是代理而非 `bool`，后续类型推断会偏离预期。想拿真正的 `bool` 要显式写 `bool b = vb[0];`。

3. **`unique_ptr` 零额外开销**：大小等于裸指针（无自定义删除器时），没有控制块，析构直接 `delete`。
   **`shared_ptr` 有控制块开销**：对象通常两块内存（对象 + 控制块，`make_shared` 可合成一块），大小是裸指针的两倍（ptr + 控制块指针），引用计数是原子操作（有同步成本），且拷贝/析构要动引用计数。所以"独占就 `unique_ptr`、共享才 `shared_ptr`"。

4. **`std::move` 什么都不搬，它只做类型转换**：把实参无条件转成右值引用（`static_cast<T&&>`），从而让重载决议选中移动构造/移动赋值。真正的"搬"发生在被调用的移动构造里。它本身不生成任何代码，也不保证一定发生移动（若目标类型没有移动语义，就会退化成拷贝）。

5. **不能。** `volatile` 只保证"不做寄存器缓存优化、每次都从内存读/写"，用于信号、MMIO 等场景；它**不提供原子性**（`volatile int` 的自增仍是读-改-写三步，多线程交错就丢更新），也**不提供内存序/可见性保证**（不阻止 CPU 与编译器重排，且 C++ 内存模型里 `volatile` 访问不是同步操作）。多线程要用 `std::atomic` 或互斥量。

</details>

**答案都在 04 的笔记里，答不上来回去重读对应条款。**（上面是速查版，展开即可核对）

---

## 四、M2 · 对象模型 🔴（硬门槛）

> 这一层是 HFT 的地基之一。HFT 里每个字节的布局都算钱——不懂对象布局，后面的性能优化都是玄学。

### 01 深度探索 C++ 对象模型

| 项目 | 说明 |
|------|------|
| **定位** | 编译器实现视角，讲 C++ 对象在内存里长什么样 |
| **怎么读** | **精读 Ch1–Ch6**，Ch7 模板实例化可略读 |
| **不能跳** | Ch1 对象模型、Ch2 构造语义、Ch3 数据语义、Ch4 函数语义 |
| **验收** | 能解释"空类 sizeof 是 1"、"多继承怎么调 this"、"虚函数代价" |
| **预计时间** | 3–4 周 |
| **何时读** | M1 之后、M3 并发之前 |

#### 章节重点

##### Ch1 · 对象模型
- **对象模型三规则** —— 成员变量在对象内、成员函数不在对象内
- **vptr/vtable** —— 虚函数怎么实现，每个对象多一个指针
- **继承布局代价** —— 单继承零开销，多继承需要 this 调整
- **封装零运行开销** —— public/private 是编译期约束，运行时无代价

**新手要点：** `sizeof(空类)` = 1，不是 0。因为不同对象地址必须不同。有虚函数的类 `sizeof` 多 8 字节（64 位 vptr）。

##### Ch2 · 构造语意学
- **编译器合成默认构造的四种情况** —— 含成员有默认构造、基类有默认构造、有虚函数、有虚基类
- **按位 vs 逐成员拷贝** —— 什么时候编译器自己生成拷贝构造
- **初始化列表三必须** —— const 成员、引用成员、无默认构造的成员
- **NRVO** —— 命名返回值优化，避免拷贝

**新手要点：** 别以为"没写构造函数就没有构造函数"。编译器会在 4 种情况下偷偷给你合成一个。

##### Ch3 · 数据语意学
- **成员布局** —— 成员按声明顺序排列，对齐填充
- **多继承 this 调整** —— 派生类指针转基类指针可能要加减偏移
- **虚继承偏移表** —— 解决菱形继承，运行期查偏移
- **指向成员的指针** —— 本质是偏移量，不是地址

##### Ch4 · 函数语意学
- **vtable 间接代价** —— 虚函数多一次内存访问
- **thunk** —— 多继承下调整 this 的小函数
- **指向成员函数的指针** —— 虚函数和非虚函数大小不同
- **CRTP 静态多态** —— `template<class D> struct Base`，编译期多态，零运行开销 ⭐ HFT 必备

**新手要点：** HFT 热路径用 CRTP 替代虚函数，省掉 vtable 间接跳转，对分支预测友好。

##### Ch5 · 构造/析构/拷贝
- **构造析构顺序对称** —— 基类构造→成员构造→派生类构造；析构反之
- **存储期** —— auto/static/heap/static-local 四种
- **new/delete 两步** —— operator new 分配内存 + 构造函数；析构函数 + operator delete 释放
- **placement new** —— 在已有内存上构造，HFT mempool 必备 ⭐

##### Ch6 · 运行期语意学
- **new[] 头部存元素数** —— `delete[]` 要知道析构几次
- **dynamic_cast RTTI 代价** —— 运行期类型识别，有开销
- **table-based EH 零开销** —— 异常处理表，不抛异常时零运行开销

##### Ch7 · 高级对象模型（可略读）
- 模板实例化代码膨胀、extern template

### 对象模型验收自测
1. 空类 `sizeof` 是多少？为什么？
2. 有虚函数的类 `sizeof` 比无虚函数的多多少？
3. CRTP 怎么实现静态多态？和虚函数的代价差别？
4. `placement new` 用在什么场景？HFT 为什么需要它？
5. 多继承下，派生类指针转基类指针会发生什么？

<details>
<summary>参考答案</summary>

1. **`sizeof(空类) == 1`**，不是 0。因为每个对象必须有唯一地址，若大小为 0，两个对象的地址就会重合；编译器插入 1 字节占位。（若空类作为基类，会被"空基类优化 EBO"压成 0 开销。）

2. **多一个指针的大小**（64 位下 **8 字节**）——编译器在对象里插入 **vptr**，指向该类的虚函数表。注意：这个开销是"每个对象一个指针"，虚函数表本身是类级别的，不在对象里。多重继承可能有多个 vptr。

3. **CRTP**：`template<class Derived> struct Base { void interface(){ static_cast<Derived*>(this)->impl(); } };`，派生类 `struct Foo : Base<Foo>`。调用在**编译期**静态绑定，可直接内联、无 vtable 间接跳转、无额外 vptr 内存。
   **虚函数代价**：每次调用多一次"取 vptr → 查表 → 间接跳转"，阻碍内联、对分支预测不友好；额外的虚表内存与构造时写 vptr。
   所以 HFT 热路径常用 CRTP 换掉虚函数。

4. **`placement new` 在已分配好的原始内存上构造对象**（`new (buf) T(args)`），把"分配"和"构造"拆开。
   **HFT 场景**：内存池 / 对象池 / 环形队列 —— 启动时一次性申请大块内存（避免运行期 malloc 的不确定延迟与缺页），运行中只做 placement new 与显式析构，把延迟打平、杜绝抖动；也是自定义容器、共享内存（shm）里放对象的必备手段。用完必须手动调析构函数（`p->~T()`）。

5. **可能要做 this 指针调整**：派生类对象里，第一个基类子对象通常与对象起始地址重合（偏移 0），但**非第一个**基类子对象有非零偏移。因此 `Derived* → 第二及以后的 Base*` 时，编译器会在指针上**加减一个偏移常量**（编译期常量，运行期一次加法）。若是虚基类，偏移不固定，需要运行时查虚基类偏移表。这也是"同一个 `Derived*` 转成不同 `Base*` 后地址值可能不同"的原因，ABI 层面由编译器自动插入调整。

</details>

## 五、M3 · 并发编程 🔴（硬门槛 · 开 M4 网络编程前必过）

> muduo 是 one loop per thread 架构——不先懂线程与内存模型，M4 的 muduo 主线会看天书；每个数据竞争都是 bug，这一层也是 HFT 的地基。

### 01 C++ 并发编程实战

| 项目 | 说明 |
|------|------|
| **定位** | C++11/14 多线程全流程，从 thread 到无锁结构 |
| **怎么读** | **全书精读**，尤其内存模型章 |
| **不能跳** | Ch1–Ch5 是核心，Ch7 无锁结构 HFT 必读 |
| **验收** | 能写 mutex/condition_variable、理解 data race、能解释 6 种内存序 |
| **预计时间** | 5–6 周 |
| **何时读** | M2 对象模型之后、M4 网络编程（muduo）之前 |

#### 章节重点

##### Ch1 · 你好并发
- 并发 vs 并行 —— 并发是多任务切换，并行是真同时
- 并发风险：数据竞争、死锁、悬垂引用、开销

##### Ch2 · 管理线程
- `std::thread` 生命周期 —— join/detach 必须二选一，否则 terminate
- 传参 —— 默认拷贝，要引用用 `std::ref`
- RAII 守卫 —— 防止线程对象析构时 terminate
- `hardware_concurrency()` —— 查硬件并发数

**新手要点：** 线程对象析构前必须 join 或 detach，不然程序直接 `std::terminate` 崩溃。

##### Ch3 · 共享数据
- `mutex` + `lock_guard` —— RAII 锁
- 死锁四条件 + `scoped_lock` 原子锁多个资源
- 接口级竞争 —— `if(!empty()) top(); pop();` 错误示例
- `call_once` / Meyers singleton —— C++11 起局部 static 变量线程安全
- `shared_mutex` —— 读写锁

**新手要点：** `stack.top()` 在并发下有 race condition：A 检查非空→B pop 走→A top 取空栈。解决：把 top+pop 合成一个原子操作。

##### Ch4 · 同步操作
- `condition_variable` —— 等待/通知
- `future`/`promise` —— 一次性同步
- `async` —— 异步任务，注意默认策略是延迟执行
- C++20 `latch`/`barrier` —— 倒计时/循环同步

##### Ch5 · 内存模型与原子操作 ⭐⭐⭐ HFT 核心
- **6 种内存序** —— `memory_order_relaxed/acquire/release/acq_rel/seq_cst/consume`
- **acquire-release 配对** —— 释放-获取序，HFT 无锁队列标配
- **CAS** —— compare_exchange_weak/strong，无锁编程原语
- **ABA 问题** —— 值从 A→B→A，CAS 误以为没变过
- **atomic vs volatile** —— `atomic` 保证原子+可见性，`volatile` 只禁优化不保证原子

**新手要点：** 无锁队列用 `acquire`（读端）+ `release`（写端）配对，比 `seq_cst` 快很多。HFT SPSC 队列就靠这个。

##### Ch6 · 基于锁的并发容器
- 细粒度锁、分层锁
- 并发栈/队列/哈希表设计

##### Ch7 · 无锁数据结构 ⭐ HFT 必读
- **Treiber 栈** —— 无锁栈经典实现
- **SPSC 环形队列** —— 单生产者单消费者，HFT 热路径标配 ⭐
- ABA 问题的解决方案 —— 标签指针、 hazard pointer

##### Ch8 · 设计并发代码
- 数据并行 vs 任务并行
- 流水线模式
- Amdahl 定律 —— 加速比上限由串行部分决定
- 减少共享 —— 临界区越小越好

##### Ch9 · 高级线程管理
- 线程池
- work-stealing 调度
- C++20 `jthread`/`stop_token` —— 可取消线程

##### Ch10 · 并行算法
- 执行策略 —— `seq/par/par_unseq`
- 并行 STL

##### Ch11 · 测试与调试
- TSan —— 线程 sanitizer，检测 data race
- 死锁检测
- Heisenbug —— 一加调试就消失的 bug

### 并发编程验收自测
1. `std::thread` 析构前不 join/detach 会怎样？
2. `stack.top()` 在并发下有什么问题？怎么解决？
3. `memory_order_relaxed` 和 `memory_order_acquire` 的区别？
4. SPSC 无锁队列为什么用 `acquire`/`release` 而不是 `seq_cst`？
5. ABA 问题是什么？怎么解决？

<details>
<summary>参考答案</summary>

1. **程序直接终止**：`std::thread` 的析构函数若线程仍 `joinable()`，会调用 `std::terminate()` 终止整个进程（不是抛异常）。所以析构前必须**二选一**：`join()`（等它结束）或 `detach()`（分离，让它在后台自己跑完）。工程上更推荐用 C++20 `std::jthread`（析构自动 request_stop + join）或 RAII 封装。

2. **`stack::top()` 返回引用后立刻被其他线程 pop 掉 → 悬空引用**；即使没有 pop，也可能在并发修改下读到撕裂/不一致的数据。根因是"top 和 pop 分成两步，中间有窗口"。
   **解决**：把两步合成一个原子操作 —— ① 返回值而非引用（`std::optional<T> try_pop()`，内部一次加锁完成取顶 + 弹出）；② 或者在外部持有同一把锁期间调用；③ 或用无锁栈（注意 ABA）。

3. **`relaxed`**：只保证该原子操作自身的原子性，**不提供任何跨线程的顺序约束**，别的线程看到的读写顺序可以任意重排（典型用途：计数器自增、统计值）。
   **`acquire`**：用于**读**操作 —— 保证"本线程在这之后的读写不会被重排到它前面"，且能看见与之配对的 `release` 写入之前的所有写入。二者配对构成"同步于"关系，是发布-订阅（生产者写数据 → release 写标志；消费者 acquire 读标志 → 安全读数据）的基础。

4. SPSC 队列的语义只是"生产者发布数据、消费者看到数据"，用 **release（写端发布） + acquire（读端消费）** 就足够建立这对同步关系。
   `seq_cst` 额外提供"所有线程看到的全局单一操作顺序"，在 x86 上通常要付出更贵的指令（如 `xchg` / `mfence`）或阻止编译器优化，**而 SPSC 只有一个生产者一个消费者，根本不需要全局顺序**，白白付出开销。所以无锁队列只在必要时才升级到 `seq_cst`。

5. **ABA**：线程 1 读到指针值是 A，被挂起；线程 2 把 A 弹出并释放，随后又分配/压入了一个**地址恰好又是 A** 的新节点；线程 1 恢复后 CAS(A→B) 比较"值仍是 A"就判定成功，实际上它操作的是**另一个对象**，导致链表结构错乱。
   **解决**：① **tagged pointer**（把版本号与指针打包成一个原子单元，比较时同时比较版本，常需双字 CAS）；② **危险指针 hazard pointer** / **RCU** / **epoch-based reclamation**（延迟回收，保证节点在被引用期间不被复用）；③ 用索引代替指针、或依赖 GC 的语言环境自然免疫。

</details>

### M3 阅读建议
- **全书顺序读**：Ch1–Ch5 是核心，一条线推下来；Ch7 无锁结构最难，放最后啃
- **读不下去时回 M2 翻对象模型**：对象布局懂了，无锁结构的内存回收才好理解

---

## 六、M4 · C++ 网络编程 🔴（muduo / PNP）

> 陈硕《Linux 多线程服务端编程》主线：UNP 实验 ×9 + muduo 主线 ×4，共 13 篇扁平笔记，见 [M4 模块索引](./M4-cpp-network-programming/)。

| 项目 | 说明 |
|------|------|
| **定位** | C++ 网络服务实战：粘包、epoll、非阻塞 IO、muduo Buffer/EventLoop/TcpConnection、异步日志 |
| **前置** | M1 EMC++（回调/智能指针）+ M3 并发（muduo 是 one loop per thread） |
| **怎么读** | 按模块 README 的 A（UNP 实验面 1–9）→ B（muduo 主线 10–13）顺序做实验 |
| **穿插** | 写容器/缓冲区时查 [M5·01 Effective STL](./M5-STL/01-Effective-STL/) |
| **验收** | 能手写 epoll Reactor、讲清 muduo Buffer 与 TcpConnection 生命周期 |
| **C 侧对照** | [03.5 UNP](../03.5-unix-network-api/) |

---

## 七、M5 / M6 · 工具书穿插（按需查，别顺序读）

> 这两层不是"读"，是"查"。碰到具体问题再翻对应条目。

### M5 · 01 Effective STL（50 条）

| 项目 | 说明 |
|------|------|
| **定位** | STL 用法工具书 |
| **怎么读** | **当工具书查**，写容器/缓冲区时翻 |
| **必记条目** | `remove`-`erase` 惯用法、`reserve` 预分配、迭代器失效、成员函数 vs 算法（`O(log n)` vs `O(n)`） |
| **何时读** | M4 PNP 写 muduo 缓冲区、容器时；也可与 M1 EMC++ 配对读（条款 6/42 沾 STL 时翻对应条目） |

### M5 · 02 STL 源码剖析（选读，可后补）

| 项目 | 说明 |
|------|------|
| **定位** | SGI STL 实现剖析，最重的一本 |
| **怎么读** | **时间紧可后补**，等写 HFT 碰到性能瓶颈再回来 |
| **重点章** | allocator 双级配置器、vector 三指针、RB-tree、introsort |
| **何时读** | M3 之后，HFT 主线进行中按需 |

### M6 · 01 Effective C++（55 条）+ 02 More Effective C++（35 条）

| 项目 | 说明 |
|------|------|
| **定位** | pre-C++11 老规矩，部分仍有效，部分被现代特性取代 |
| **怎么读** | **选读**，M1 之后碰到问题再查 |
| **仍有效** | "尽可能用 const/inline/enum 替代 #define"、"多态基类析构加 virtual" |
| **已过时** | "用 `shared_ptr`/`auto_ptr`" —— `auto_ptr` 已废弃，用 `unique_ptr` |
| **何时读** | 不必专门读，写代码踩坑时回来查 |

---

## 八、M7 · 进阶标准（可选，用到再查）

> 这一层是"新标准特性集"，不是"必读教材"。理解概念即可，工程用到哪个特性查哪章。

### M5 · 02 STL 源码剖析（如未读，可放这）

- SGI STL 实现，最重的一本
- 时间紧可后补，等 HFT 碰到性能瓶颈再回来

### 01 C++17 The Complete Guide

| 项目 | 说明 |
|------|------|
| **定位** | C++17 特性集，35 章 |
| **怎么读** | **新手精简 8 章**，其余跳过 |
| **新手必读** | ch01 结构化绑定、ch02 if-init、ch10 if constexpr、ch15 optional、ch09 CTAD、ch16 variant、ch19 string_view、ch06 lambda 扩展 |
| **新手跳过** | ch11 折叠表达式、ch12 字符串模板参数、ch13 auto 模板参数、ch29 PMR、ch32 launder、ch33 泛型改进 |
| **何时读** | M4 网络编程之后，HFT 主线进行中穿插 |

### 02 C++20 The Complete Guide

| 项目 | 说明 |
|------|------|
| **定位** | C++20 四大件（Concepts/Ranges/Coroutines/Modules） |
| **怎么读** | 理解概念，不用现在全啃 |
| **重点** | Concepts（编译期约束）、Ranges（惰性视图）、Coroutines（协程）、Modules（替代 #include） |
| **何时读** | **14 HFT 主线跑通后** |

### C++17 → C++20 依赖关系
C++20 很多特性在 C++17 基础上完善：
- Concepts 约束 CTAD（C++17 ch09）
- `jthread` 扩展并发模型（C++17 ch27）
- Ranges 延续 `string_view` 思路（C++17 ch19）

**先吃透 17 再读 20 更顺。**

---

## 九、新手最常踩的 3 个坑

### 坑 1：把 01 Primer 当教材从头啃
**症状：** 啃了 3 个月还在 Part I，没碰到现代写法
**纠正：** 01 是字典，只读 Part I + 标准库基础，模板章跳过

### 坑 2：先读 M6 的老 Effective
**症状：** 条目过时且与现代写法冲突，学了一堆被取代的写法
**纠正：** 先过 01 Effective Modern C++（M1），M6 的 01/02 碰到问题再查

### 坑 3：跳过 M3 并发直接碰 muduo / HFT
**症状：** muduo 的 `EventLoopThread` 线程封装看天书；data race 让程序"时好时坏"，调试到崩溃
**纠正：** M3 并发必须在 M4 网络编程之前读完，尤其内存模型章

---

## 十、最短路径（时间紧）

如果时间紧，只读 3 本硬门槛就能开 HFT：

1. **01 Effective Modern C++**（M1，全书精读，4–6 周）
2. **01 深度探索 C++ 对象模型**（M2，Ch1–Ch6，3–4 周）
3. **01 C++ 并发编程实战**（M3，全书精读，5–6 周）

其余（M0·01 Primer、M4 PNP、M5/M6 四本、M7·01/02）**边做 HFT 边补**，碰到什么查什么。

---

## 十一、进度追踪

读完一本就在对应文件夹的 README 里勾选章节，这里记录整体里程碑：

- [ ] M0 · 01 C++ Primer（可选）
- [ ] M1 · 01 Effective Modern C++ 🔴
- [ ] M2 · 01 C++ 对象模型 🔴
- [ ] M3 · 01 C++ 并发 🔴
- [ ] M4 · C++ 网络编程（muduo / PNP，13 篇）🔴
- [ ] M5 · 01 Effective STL 按需查（穿插）
- [ ] M5 · 02 STL 源码（选读，可后补）
- [ ] M6 · 01/02 老 Effective 按需查（穿插）
- [ ] M7 · 01 C++17（新手 8 章）
- [ ] M7 · 02 C++20（跑通 HFT 后）

---

## 书单（本目录）

| 模块 | 目录 | 书籍 |
|------|------|------|
| M0 入门语法 | [0-C++Primer](./M0-entry-syntax/01-C++Primer/) | C++ Primer 5e |
| M1 现代 C++ 🔴 | [1-Effective-Modern-C++](./M1-modern-cpp/01-Effective-Modern-C++/) | Effective Modern C++ |
| M2 对象模型 🔴 | [M2-Cpp-Object-Model](./M2-object-model/01-Cpp-Object-Model/) | 深度探索 C++ 对象模型 |
| M3 并发编程 🔴 | [3-Cpp-Concurrency](./M3-concurrency/01-Cpp-Concurrency/) | C++ 并发编程实战 |
| **M4 C++ 网络编程** 🔴 | [M4-cpp-network-programming](./M4-cpp-network-programming/) | 陈硕《Linux 多线程服务端编程》（UNP 实验 ×9 + muduo 主线 ×4，共 13 篇） |
| M5 STL 🟡 | [4.0-Effective-STL](./M5-STL/01-Effective-STL/) | Effective STL |
|  | [4.0-STL-Source-Analysis](./M5-STL/02-STL-Source-Analysis/) | STL 源码剖析 |
| M6 经典规范 🟡 | [4.5-Effective-C++](./M6-Classic-Effective/01-Effective-C++/) | Effective C++ |
|  | [4.5-More-Effective-C++](./M6-Classic-Effective/02-More-Effective-C++/) | More Effective C++ |
| M7 进阶标准 ⚪ | [4-C++17-The-Complete-Guide](./M7-advanced-standards/01-C++17-The-Complete-Guide/) | C++17 Complete Guide |
|  | [4-C++20-The-Complete-Guide](./M7-advanced-standards/02-C++20-The-Complete-Guide/) | C++20 Complete Guide |

---

## 在主学习链里插在哪？

```
… → 03 TLPI → 03.5 UNP socket（C）
         ↓
    【04 C++ · 本目录】M1 Modern C++ → M2 对象模型 → M3 并发
         ↓
    M4 PNP/muduo（本目录）→ … → 14 HFT（C++ 引擎）→ 18 Rust
```

| 阶段 | 本仓库模块 | 本目录要读到哪 |
|------|------------|----------------|
| 打底 | **02 CSAPP** | 可选：[0-C++Primer](./M0-entry-syntax/01-C++Primer/) Part I |
| **开写 C++ 网络前** | → **M4 PNP**（本目录） | 🔴 [1-Effective-Modern-C++](./M1-modern-cpp/01-Effective-Modern-C++/) + M2 对象模型 + M3 并发 |
| **开 HFT 引擎前** | → **14 HFT** | 🔴 [M3-Cpp-Concurrency](./M3-concurrency/01-Cpp-Concurrency/) + 🟡 [M2-Cpp-Object-Model](./M2-object-model/01-Cpp-Object-Model/) |
| 进阶 | 17 之后 / 与 Rust 对照 | [4-C++17](./M7-advanced-standards/01-C++17-The-Complete-Guide/) · [4-C++20](./M7-advanced-standards/02-C++20-The-Complete-Guide/) |

完整里程碑 → [OUTLINE.md](./OUTLINE.md)

---

## 和「还没怎么学 C++」的对照

| 你的状态 | 建议 |
|----------|------|
| CSAPP 还没过完 | **先 02**，C++ 只开 Primer 语法扫盲 |
| CSAPP + TLPI 已有体感 | **集中刷 `01-Effective-Modern-C++`**，再按 **M2 对象模型 → M3 并发 → M4 PNP** |
| 想直接碰 muduo / HFT | **停** — 先 Modern C++ + 并发 |

**一句话：** C++ 在会 C + 会 Linux 用户态（TLPI）之后、写 muduo 之前上最省时间。

---

## 交叉阅读

| 本仓库 | 本目录 |
|--------|--------|
| [02 CSAPP](../02-computer-systems/) Ch12 并发 | → [M3-Cpp-Concurrency](./M3-concurrency/01-Cpp-Concurrency/) |
| [02 CSAPP](../02-computer-systems/) Ch6 缓存 | → [M2-Cpp-Object-Model](./M2-object-model/01-Cpp-Object-Model/) |
| [M4 PNP / muduo](./M4-cpp-network-programming/) | 前置 [1-Effective-Modern-C++](./M1-modern-cpp/01-Effective-Modern-C++/) + M2 + M3；C 侧对照 [03.5 UNP](../03.5-unix-network-api/) |
| [14 HFT](../14-hft-engineering/) | 前置 Modern + Concurrency + Object Model |
| [01 C](../01-c-language/) | C 数据面；与 C++ **分工不重复** |

← [README](../README.md) · [READING-LIST](../READING-LIST.md)
