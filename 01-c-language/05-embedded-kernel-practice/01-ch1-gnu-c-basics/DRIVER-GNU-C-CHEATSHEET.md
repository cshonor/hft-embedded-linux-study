# 驱动开发必会 GNU C 扩展 · 速查表

> 跟读内核/驱动用 · 全文策略见 [1.0](./1.0-driver-how-much-gnu-c.md) · 分节精读见本目录 1.2–2.2 等

| 扩展 | 典型写法 | 驱动里干什么 | 深挖 |
|------|----------|--------------|------|
| **指定初始化** | `{ .compatible = "a,b" }, { .probe = fn }` | `of_match_table`、`file_operations`、`platform_driver` | [1.2](./1.2-designated-init/) · [struct 驱动向](../../01-basics-syntax-and-types/ch06-structures/6.0-struct-for-drivers.md) |
| **`packed`** | `__attribute__((packed))` | 寄存器/协议结构体紧凑布局，忌乱对齐 | [2.2.4](../02-ch2-gnu-c-advanced/2.2-aligned/2.2.4-属性声明-packed.md) |
| **`section`** | `__attribute__((section("…")))` | 放到指定 ELF 段（init、特殊表） | [2.1](../02-ch2-gnu-c-advanced/2.1-section) |
| **`unused` 等** | `__attribute__((unused))` | 消警告、标记 | 属性总览见 ch06 |
| **零长/柔性数组** | `char data[0];` / `char data[];` | 变长缓冲尾随 | [1.5](./1.5-zero-length-array/) |
| **语句表达式** | `({ …; expr; })` | 带类型安全的宏 | [1.3](./1.3-statement-expr/) |
| **`typeof`** | `typeof(x)` | `min`/`max`、类型推导宏 | [1.4](./1.4-typeof-container-of/) |
| **`container_of`** | （基于 typeof + offsetof） | 从成员指针还原结构体 | [1.4.3](./1.4-typeof-container-of/1.4.3-Linux内核中的container_of宏.md) |
| **`asm`** | `asm volatile (…)` | 架构相关、屏障、原子等 | 按需；demo 见 [demo07](../02-ch2-gnu-c-advanced/demo/) |
| **`likely`/`unlikely`** | `__builtin_expect` | 分支预测提示 | [2.5.6](../02-ch2-gnu-c-advanced/2.5-builtin/2.5.6-Linux内核中的likely和unlikely.md) |

### 指定初始化（读驱动第一眼）

```c
static const struct of_device_id match[] = {
	{ .compatible = "vendor,device" },
	{ /* sentinel */ }
};
```

### `packed`（寄存器映射）

```c
struct regmap {
	u32 ctrl;
	u32 status;
} __attribute__((packed));
```

### 高频 `__attribute__` 速查（嵌入式场景版）

嵌入式/内核代码里 GNU 扩展是「日常词汇」，下面这组按出现频率排序。语法统一是 `__attribute__((xxx))`（两层括号，GNU 扩展不是 C 标准）；内核从不裸写，一律封成短宏（`__packed`、`__aligned(n)`、`__noreturn`……），认得宏 = 认得属性。

| 属性 | 嵌入式里干什么 | 风险 / 注意 | 深挖 |
|------|----------------|-------------|------|
| `packed` | 寄存器块、网络协议头的紧凑布局 | 未对齐访问：x86 变慢，部分 ARM 直接 `SIGBUS`；HFT 慎用 | [2.2.4](../02-ch2-gnu-c-advanced/2.2-aligned/2.2.4-属性声明-packed.md) |
| `aligned(N)` | cache 行对齐（64B）、DMA 缓冲、防 false sharing | N 必须是 2 的幂；管不了 malloc 的运行时分配 | [2.2](../02-ch2-gnu-c-advanced/2.2-aligned/2.2-属性声明-aligned.md) |
| `section("...")` | 放进指定 ELF 段：`__init`/`__exit`、initcall 表 | 段名写错静默落到默认段 | [2.1.2](../02-ch2-gnu-c-advanced/2.1-section/2.1.2-属性声明-section.md) |
| `noreturn` | `panic()`/`do_exit()` 类函数永不返回 | 谎称 noreturn = 静默 UB（实测 SIGSEGV） | [2.1.1](../02-ch2-gnu-c-advanced/2.1-section/2.1.1-GNU-C编译器扩展关键字-__attribute__.md) |
| `always_inline` / `noinline` | 低延迟热路径强制内联 / 性能调试时禁止内联 | always_inline 滥用胀代码挤 i-cache；做不到内联时 always_inline 直接报错 | [1.6.1](./1.6-inline/1.6.1-属性声明-noinline.md) |
| `hot` / `cold` | 冷热路径分开放，热路径不占 i-cache | gcc 会把热函数里的冷分支自动抽成 `xxx.cold` | [2.1.1 实测](../02-ch2-gnu-c-advanced/2.1-section/2.1.1-GNU-C编译器扩展关键字-__attribute__.md) |
| `constructor` / `destructor` | main 之前/退出前自动执行（初始化钩子） | 内核里对应物是 initcall 机制（section + 链接表实现） | [2.1.1](../02-ch2-gnu-c-advanced/2.1-section/2.1.1-GNU-C编译器扩展关键字-__attribute__.md) |
| `unused` | 条件编译下抑制未使用警告 | — | [2.1.1](../02-ch2-gnu-c-advanced/2.1-section/2.1.1-GNU-C编译器扩展关键字-__attribute__.md) |

顺带记住一个常见混淆：**`restrict` 不是 attribute**——它是 C99 标准关键字，承诺指针无别名，低延迟代码常用；不写进 `__attribute__((...))` 里。辨析见 [2.1.1「别混淆」](../02-ch2-gnu-c-advanced/2.1-section/2.1.1-GNU-C编译器扩展关键字-__attribute__.md)。

### 语句表达式 + typeof（宏）

```c
#define min(a, b) ({ \
	typeof(a) _a = (a); \
	typeof(b) _b = (b); \
	_a < _b ? _a : _b; \
})
```

---

**优先级：** 标准 C → 本表左列 → 其余 GNU 扩展现查。  
**红线：** 内核驱动不用 C++；不用用户态 libc 套路。

---

## 代码自测

**题目 1：** 以下 GNU C 扩展在内核中的典型用途是什么？
```c
container_of(ptr, type, member)   // ?
__attribute__((section(".init")))    // ?
__attribute__((aligned(64)))         // ?
__attribute__((packed))              // ?
__builtin_expect(exp, c)             // ?
typeof(x)                            // ?
```
<details>
<summary>参考答案</summary>

- `container_of`：从结构体成员指针反推结构体指针，泛型链表核心
- `section(".init")`：将函数放入 .init 段，启动后释放节省内存
- `aligned(64)`：强制 Cache Line 对齐（64B），防止 false sharing
- `packed`：取消结构体填充，映射网络协议头/硬件寄存器
- `__builtin_expect`：分支预测提示，`likely()`/`unlikely()` 底层
- `typeof`：类型推导，宏中声明与参数同类型的变量

这些扩展是内核代码的"基础词汇"，不掌握无法读懂内核。

</details>
