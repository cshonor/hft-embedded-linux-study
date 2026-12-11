# Ch0 新手起步：内核调试第一课（零起点）

> 🟢 零起点 · 不需要写内核模块、不需要重编内核，只要会开终端

**这一章解决什么症状**：还没写过内核模块，但想知道「内核调试到底在调什么、为什么它比用户态调试吓人、屏幕上刷出来的那一屏 Oops 到底在说什么」。读完这一章，你再进 Ch1-Ch12 时不会满屏生词。

> 本章与 [03.6 用户态调试的 1.0 学前篇](../../03.6-userspace-debugging/symptom/chapter-01-methodology/notes/00-gcc-first-steps.md)
> 是同一条新手线的两半：那边管「用户态程序崩了怎么查」，这边管「内核崩了（或做坏事）怎么查」。

---

## 小节索引

| 小节 | 内容 | 笔记文件 |
|------|------|----------|
| 0.1 内核调试为什么难：与用户态调试的六个不同 | 对照表 + 每个不同的后果 | `notes/00-why-kernel-debug-is-hard.md` |
| 0.2 第一次看懂 dmesg：printk 与 Oops 骨架 | dmesg / printk 级别 / 一屏 Oops 逐行读 | `notes/01-first-dmesg-oops.md` |
| 0.3 术语速查表 + 新手学习路径 | 12 章怎么啃、三条路线 | `notes/02-glossary-path.md` |

---

## 三句话版本

1. **内核没有护栏**：用户态程序崩，死一个进程；内核代码崩，全系统陪葬（panic）——所以内核调试的功夫花在「崩之前」的观测手段上（printk / ftrace / kprobes）。
2. **Oops 是内核版的段错误报告**：用户态段错误给你一行 `Segmentation fault`，内核 Oops 给你**一整屏现场**（出错指令地址、寄存器、调用链）——学会读它就入门了一半。
3. **学习顺序：printk → 读 Oops → 再上工具**（ftrace / KASAN / KGDB）。不要一上来就装 KGDB。

## 与后续章节的衔接

- 0.2 的 Oops 骨架只是「认识」，逐字段精读在 [Ch7 Oops!](../chapter-07-oops/)
- printk 级别与动态调试的全貌在 [Ch3 printk](../chapter-03-printk/)
- 术语表里标了每个工具对应哪一章，哪里展开哪里查
