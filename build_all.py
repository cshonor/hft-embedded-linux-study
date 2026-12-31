# -*- coding: utf-8 -*-
"""通用 md → CFS 风格单文件 HTML 转换器
支持 chapter-XX-name/{README, notes/section-X.Y-*.md} 结构 + 独立 appendix-*.md。
跨书链接基于全局 section 编号（s-X-Y / app-X）解析到对应 html。
"""
import re, html as html_mod, os, shutil
from pathlib import Path
import markdown as md_lib

# ---------- 路径配置 ----------
SCRIPT = Path(__file__).resolve()
WORKSPACE = SCRIPT.parent  # build_all.py 所在目录（hft-reclone/）
REPO_GH = "https://github.com/cshonor/hft-embedded-linux-study/blob/main"
STYLE = (WORKSPACE / "cfs-style.css").read_text(encoding="utf-8")

def _nat_key(name):
    """自然排序：把字符串里的数字段当整数比较，修复 5.10 排在 5.2 前面的字典序问题。
    非数字段用 (1, str) 包一层避免 int 与 str 直接比较崩溃。"""
    return [(0, int(t)) if t.isdigit() else (1, t) for t in re.split(r"(\d+)", name)]

# 每本书：root 相对仓库根，out_dir 相对仓库根，title_zh、sub_zh 用于封面，group 用于顶层分组
GROUP_ORDER = [
    ("c-lang",  "C 语言"),
    ("digital", "数字逻辑 · 体系结构"),
    ("kernel",  "Linux 内核"),
    ("memory",  "内存管理"),
    ("sysprog", "系统编程 · 网络 API"),
    ("network", "网络协议 · 内核网络"),
    ("perf",    "性能分析 · eBPF"),
    ("hft",     "HFT · 量化 · 运动控制"),
    ("cpp",     "C++"),
    ("rust",    "Rust"),
    ("embed",   "嵌入式 · 驱动"),
    ("compiler","编译器 · 工具链"),
]

# 目录导航页遍历时跳过的目录：版本控制、构建产物、工具缓存
SKIP_DIRS = {".git", "target", "node_modules", ".vscode", ".idea", "__pycache__", ".workbuddy"}

def _b(root, title, sub, group):
    return dict(root=root, out=root + "/html", title_zh=title, sub_zh=sub, group=group)

BOOKS = [
    # ---- C 语言 ----
    _b("01-c-language/01-basics-syntax-and-types", "入门 · 语法与类型", "K&R《The C Programming Language》· 8 章 + 3 附录精读", "c-lang"),
    _b("01-c-language/02-advanced-pointers-and-memory", "进阶 · 指针与内存", "Kenneth Reek《Pointers on C》· 指针与 C 精读", "c-lang"),
    _b("01-c-language/03-expert-linking-and-memory", "提高 · 链接与内存", "van der Linden《Expert C Programming》· 只读 ch05–ch07", "c-lang"),
    _b("01-c-language/04-modern-c-standards", "规范 · 现代 C 标准", "Jens Gustedt《Modern C》· C99–C23 精读", "c-lang"),
    _b("01-c-language/05-embedded-kernel-practice", "实战 · 嵌入式与内核", "《嵌入式 C 语言自我修养》· 从编译链接到内核素养", "c-lang"),
    _b("01-c-language/06-reference-pitfalls", "参考 · 陷阱与缺陷", "Koenig《C Traps and Pitfalls》· C 陷阱与缺陷", "c-lang"),
    _b("01.5-cmake-build", "CMake 构建系统", "《CMake构建实战》+ Professional CMake · 任务节点式", "c-lang"),
    _b("01.7-platform-toolchain", "三条 C 工具链互译", "Windows/MSVC ↔ macOS/Xcode ↔ Linux/GNU：公共认知层 + 三条支线 + 平台边界；Mac 与 Pi 全程实测", "c-lang"),
    _b("01.8-shell-bash", "shell / bash 工作台语言", "薄模块：一页速查 + 坑点清单 + 73 个 .sh 注解语料；边用边学不做书式精读", "c-lang"),
    # ---- 数字逻辑 · 体系结构 ----
    _b("00-digital-logic-cpu", "数字逻辑与 CPU", "Digital Design 实践笔记 · RPi", "digital"),
    _b("02-computer-systems", "Computer Systems", "CSAPP · 深入理解计算机系统", "digital"),
    _b("15-computer-architecture", "Computer Architecture", "量化研究方法 · QCA 笔记", "digital"),
    _b("07-arm-architecture/aarch64-practice", "AArch64 实践", "ARM64 体系结构与汇编实践", "digital"),
    _b("07-arm-architecture/arm32-asm", "ARM32 汇编", "ARM 汇编语言与体系结构", "digital"),
    # ---- Linux 内核 ----
    _b("05-linux-kernel", "Linux Kernel Development", "Robert Love · LKD 3e 中文笔记", "kernel"),
    _b("05.5-modern-kernel", "现代内核特性", "scheduler / RCU / arm64 / PREEMPT_RT", "kernel"),
    _b("05.6-kernel-debugging", "内核调试", "Kaiwan N. Billimoria · Packt 2022《Linux Kernel Debugging》· KASAN/KGDB/Ftrace", "kernel"),
    _b("16-linux-kernel-deep", "Linux 内核深度", "Understanding the Linux Kernel · 深入解析", "kernel"),
    # ---- 内存管理 ----
    _b("06-linux-mm", "Linux 虚拟内存管理", "Mel Gorman ULVM + 附录 A–M 源码导读", "memory"),
    _b("06.5-modern-mm", "现代内存管理", "memblock / slub / maple tree / mglru / DAMON", "memory"),
    # ---- 系统编程 · 网络 API ----
    _b("03-linux-userspace-api", "Linux 用户态 API", "TLPI · Linux 系统编程接口", "sysprog"),
    _b("03.5-unix-network-api/1_BasicFoundation", "UNP · 卷1 基础篇", "Unix 网络编程 · 基本套接字", "sysprog"),
    _b("03.5-unix-network-api/2_AdvancedSkill", "UNP · 卷1 进阶篇", "Unix 网络编程 · 高级 IO 与线程", "sysprog"),
    _b("03.5-unix-network-api/3_DeepMaster", "UNP · 卷1 深化篇", "Unix 网络编程 · 原始套接字与广播", "sysprog"),
    _b("03.5-unix-network-api/4_ArchitectureDesign", "UNP · 卷1 设计篇", "Unix 网络编程 · SCTP 与架构设计", "sysprog"),
    _b("03.6-userspace-debugging", "用户态调试", "严琦/卢宪廷 · 清华社 2024《高效 C/C++ 调试》· book/ 按书 1-18 章逐小节笔记（84 篇） + symptom/ 7 章按症状速查（gdb/strace/valgrind/sanitizer/perf）", "sysprog"),
    # ---- 网络协议 · 内核网络 ----
    _b("11-tcpip-protocols", "TCP/IP 详解", "卷一 协议 · 中文笔记", "network"),
    _b("11.2-tcpip-implementation", "TCP/IP 卷二 · 实现", "Wright & Stevens · 4.4BSD/Net/3 · 31 章笔记", "network"),
    _b("11.5-wireshark-packet-analysis", "Wireshark 抓包分析", "包分析实践 · 全 13 章", "network"),
    _b("11.5-wireshark-packet-analysis/hft-scenarios", "抓包 · HFT 场景", "低延迟 TCP 延迟 / 卸载 / bypass 实战", "network"),
    _b("11.5-wireshark-packet-analysis/cheatsheet", "抓包 · 速查表", "安装验证与常用命令笔记", "network"),
    _b("12-kernel-networking", "Linux 内核网络", "深入理解 Linux 网络技术内幕", "network"),
    _b("12.5-modern-networking", "现代内核网络", "NAPI / XDP / eBPF / io_uring", "network"),
    _b("13-dpdk/01-Intro-Book", "DPDK 入门", "DPDK 应用基础 · 初阶", "network"),
    _b("13-dpdk/02-Advanced-Book", "DPDK 进阶", "DPDK 深入与性能调优", "network"),
    # ---- 性能分析 · eBPF ----
    _b("06.6-ebpf-foundation", "Learning eBPF", "O'Reilly · 入门到 verifier", "perf"),
    _b("06.6.5-systems-performance", "Systems Performance", "Brendan Gregg · 企业版中文笔记", "perf"),
    _b("06.7-bpf-observability", "BPF Performance Tools", "Brendan Gregg · 上下册笔记", "perf"),
    # ---- HFT · 量化 · 运动控制 ----
    _b("14-hft-engineering", "HFT 工程", "高频交易全栈工程笔记", "hft"),
    _b("19-markets-microstructure", "市场微观结构", "Harris · Trading and Exchanges", "hft"),
    _b("10-motion-control", "运动控制", "PID / IMU / 电机 / 飞控调度", "hft"),
    # ---- C++ ----
    _b("04-cpp/M0-entry-syntax/01-C++Primer", "入门 · 语法扫盲字典", "Lippman《C++ Primer 5e》· 新手只读 10 章（ch01–08 + ch12/13）", "cpp"),
    _b("04-cpp/M1-modern-cpp/01-Effective-Modern-C++", "门槛 · 现代 C++ 核心实践", "Meyers《Effective Modern C++》· C++11/14 42 条款 · 硬门槛", "cpp"),
    _b("04-cpp/M2-object-model/01-Cpp-Object-Model", "原理 · 对象内存布局", "Lippman《深度探索 C++ 对象模型》· 编译器实现视角 · 硬门槛", "cpp"),
    _b("04-cpp/M3-concurrency/01-Cpp-Concurrency", "原理 · 并发与内存模型", "Williams《C++ 并发编程实战》· Ch7 无锁结构 HFT 必读 · 硬门槛", "cpp"),
    _b("04-cpp/M4-cpp-network-programming", "实战 · 网络编程", "套接字 / epoll / 序列化 · muduo 预备", "cpp"),
    _b("04-cpp/M5-STL/01-Effective-STL", "规范 · STL 用法 50 条", "Meyers《Effective STL》· 写容器/缓冲区时查", "cpp"),
    _b("04-cpp/M5-STL/02-STL-Source-Analysis", "规范 · STL 源码剖析", "侯捷 · SGI STL 容器与算法源码 · 选读后补", "cpp"),
    _b("04-cpp/M6-Classic-Effective/01-Effective-C++", "规范 · 经典 55 条", "Meyers《Effective C++》· pre-C++11 · 按需查", "cpp"),
    _b("04-cpp/M6-Classic-Effective/02-More-Effective-C++", "规范 · 经典 35 条补遗", "Meyers《More Effective C++》· 按需查", "cpp"),
    _b("04-cpp/M7-advanced-standards/01-C++17-The-Complete-Guide", "进阶 · C++17 特性集", "Josuttis《C++17 - The Complete Guide》· 新手 8 章 · 用到再查", "cpp"),
    _b("04-cpp/M7-advanced-standards/02-C++20-The-Complete-Guide", "进阶 · C++20 四大件", "Josuttis《C++20 - The Complete Guide》· Concepts / Ranges / Coroutines / Modules · HFT 跑通后", "cpp"),
    # ---- Rust ----
    _b("17-rust-foundation/00-Book", "Rust · The Book", "The Rust Programming Language", "rust"),
    _b("17-rust-foundation/01-ER", "Rust · 扩展阅读", "Rust 生态与扩展索引", "rust"),
    _b("17-rust-foundation/02-RFR", "Rust · 引用与生命周期", "Rust for Rustaceans 方向", "rust"),
    _b("17-rust-foundation/03-DeepRustStdLib", "Rust · 标准库深入", "core / alloc / std 剖析", "rust"),
    _b("17-rust-foundation/04-Rust-Nomicon", "Rust · Nomicon", "不安全的 Rust 圣经", "rust"),
    _b("17-rust-foundation/05-Async-Concurrency-Network", "Rust · 异步与并发", "Async / Atomics / 网络", "rust"),
    _b("17-rust-foundation/06_Compilers-and-LLVM-Learning", "Rust · 编译器与 LLVM", "编译原理与 LLVM 学习", "rust"),
    _b("17-rust-foundation/07-Programming-WebAssembly-with-Rust", "Rust · WebAssembly", "Programming WebAssembly with Rust", "rust"),
    # ---- 嵌入式 · 驱动 ----
    _b("08-embedded-boot-build", "嵌入式构建", "点亮一块板：工具链 → 内核 → rootfs", "embed"),
    _b("09-device-drivers-dt", "Linux 设备驱动", "Pi 5 上跑通一个驱动 + 设备树", "embed"),
    # ---- 编译器 · 工具链（语言中立，服务 C / C++ / Rust / ARM 多条主线）----
    _b("20-compilers-llvm", "Compilers & LLVM", "C++ 造 C 编译器：前端 → IR → 后端", "compiler"),
]

# ---------- 通用结构识别 ----------
CH_NO_RE = re.compile(r"^(?:chapter|ch|Chapter)[-_]?(\d+)")
NUM_CH_RE = re.compile(r"^(\d+)[-_]")
def chapter_no(name):
    """章节目录/文件 → 章节号；非章节 → None。排除 00- 开头的非章节目录。"""
    m = CH_NO_RE.match(name)
    if m:
        return int(m.group(1))
    m = NUM_CH_RE.match(name)
    if m:
        n = int(m.group(1))
        return n if n > 0 else None
    return None

SEC_NO_RE = re.compile(r"^(?:section[-_])?(\d+(?:\.\d+)*(?:\.[xX]+)?)[-_.](.+)$")
SEC_NAME_RE = re.compile(r"^section[-_](.+)$")
SUBSEC_DIR_RE = re.compile(r"^\d+(?:\.\d+)*[-_]")
# Meyers 系列条款文件：item18-unique-ptr.md / item08a-nullptr的硬件路径.md
# （Effective Modern C++/STL/C++/More Effective C++ 四本共用此命名，2026-10-18 前从未入站）
ITEM_NO_RE = re.compile(r"^item(\d+)([a-z])?[-_].+$", re.I)

def section_no(stem):
    """小节文件名(stem) → (anchor, label, sortkey)；非小节 → (None, None, None)。

    支持 1–N 级编号（section-2.4-… / section-16.1.1-…）。2 级编号的 anchor
    （s-X-Y）与历史格式保持一致，不破坏既有站内链接；3 级及以上为 s-X-Y-Z。
    无编号的 section-* 文件按标题 slug 生成 anchor（s-slug）。
    """
    m = SEC_NO_RE.match(stem)
    if m:
        num = m.group(1)
        anchor = "s-" + num.replace(".", "-").lower()
        key = tuple(int(p) if p.isdigit() else 999 for p in num.split("."))
        return anchor, num, key
    m = SEC_NAME_RE.match(stem)
    if m:
        slug = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]+", "-", m.group(1)).strip("-").lower()
        if slug:
            # 无编号小节排在编号小节之后（key 用大数保证稳定）
            return "s-" + slug, m.group(1), (99, 99, 99)
    m = ITEM_NO_RE.match(stem)
    if m:
        n = int(m.group(1))
        suf = (m.group(2) or "").lower()
        # key 用 3 元组；item08a 紧跟 item08 之后
        return f"s-item{n:02d}{suf}", f"Item {n}{suf}", (n, ord(suf) if suf else 0, 0)
    return None, None, None

def collect_sections(chapter_dir):
    """收集章节下的所有小节：优先 notes/，然后顶层平铺 md，最后子目录收纳的 md。
    返回 [(anchor, label, md_path)]。子目录结构如 7.2-function-declarations/7.2-函数声明.md，
    修复前只扫顶层导致这类小节从未进入章节页（全站 146+ 节缺失）。"""
    found = []
    notes_dir = chapter_dir / "notes"
    if notes_dir.is_dir():
        for f in sorted(notes_dir.glob("*.md")):
            anchor, label, key = section_no(f.stem)
            if anchor:
                found.append((anchor, label, key, f))
    for f in sorted(chapter_dir.glob("*.md")):
        if f.name.upper() == "README.MD":
            continue
        anchor, label, key = section_no(f.stem)
        if anchor:
            found.append((anchor, label, key, f))
    # 子目录收纳的小节：只认「编号目录」（如 7.2-function-declarations/）下的编号 md，
    # 避免把章节内克隆的第三方仓库/杂项目录卷进来（如 04_Learn-LLVM-17 里的 GBK 文件）。
    # 顶层/notes 已收过的由锚点去重兜底（stable sort 下 notes > 顶层 > 子目录优先）
    for f in sorted(chapter_dir.rglob("*.md")):
        if f.parent == chapter_dir or notes_dir in f.parents:
            continue
        if f.name.upper() == "README.MD":
            continue
        rel = f.relative_to(chapter_dir)
        if not any(SUBSEC_DIR_RE.match(part) for part in rel.parts[:-1]):
            continue
        anchor, label, key = section_no(f.stem)
        if anchor:
            found.append((anchor, label, key, f))
    seen, uniq = set(), []
    for anchor, label, key, f in sorted(found, key=lambda x: x[2]):
        if anchor in seen:
            continue
        seen.add(anchor)
        uniq.append((anchor, label, f))
    return uniq

def collect_appendices(root):
    """收集附录（文件或目录）。返回 [(letter, path)]。"""
    apps = []
    for entry in sorted(root.iterdir(), key=lambda x: x.name):
        if entry.name.upper() in ("README.MD", "BOOK-SUMMARY.MD", "BOOK-TOC.MD"):
            continue
        m = re.match(r"^appendix[-_]?([A-Za-z])", entry.name)
        if m and (entry.is_file() or entry.is_dir()):
            apps.append((m.group(1).upper(), entry))
    return apps

# ---------- 工具 ----------
def numkey(name):
    m = re.match(r"^(?:([A-Z])\.)?(\d+(?:\.\d+)*)", name)
    if not m:
        return (9, 9, 9)
    return tuple(int(x) for x in m.group(2).split("."))

# ---------- 全局锚点索引（按书分桶，避免同号 section 冲突）----------
# book_root -> { anchor: html_filename_relative_to_book_html_dir }
BOOK_ANCHORS = {}
BOOK_ROOTS = sorted([b["root"] for b in BOOKS], key=lambda r: -len(r))  # 长前缀优先匹配

def register_book_anchors(book):
    """扫描一本书的章节/附录/小节，登记到该书的锚点桶。返回章节与附录清单。"""
    root = WORKSPACE / book["root"]
    chapters, appendices = [], []
    book_map = {}

    # 章节目录（支持 chapter-NN / chapterNN / chNN / ChapterNN_ / NN- 数字前缀）
    ch_dirs = []
    for d in root.iterdir():
        if d.is_dir():
            no = chapter_no(d.name)
            if no is not None:
                ch_dirs.append((no, d))
    ch_dirs.sort(key=lambda x: x[0])
    if not ch_dirs:
        # 单章书：整本书作为一个章节
        ch_dirs = [(1, root)]

    for chno, d in ch_dirs:
        secs = collect_sections(d)
        book_map[f"ch-{chno}"] = f"chapter-{chno:02d}.html"
        for anchor, _label, _f in secs:
            book_map[anchor] = f"chapter-{chno:02d}.html"
        chapters.append((chno, d, secs))

    for letter, p in collect_appendices(root):
        book_map[f"app-{letter}"] = f"appendix-{letter}.html"
        appendices.append((letter, p))

    BOOK_ANCHORS[book["root"]] = book_map
    return chapters, appendices

# ---------- md 预处理 / 还原 ----------
def preprocess(text):
    text = re.sub(r"<details>\s*", "\n\n@@D@@\n\n", text)
    text = re.sub(r"<summary>(.*?)</summary>[ \t]*\n?", r"@@S@@\1@@ES@@\n\n", text, flags=re.S)
    text = re.sub(r"</details>\s*", "\n\n@@ED@@\n\n", text)
    return text

def restore_details(body):
    body = re.sub(r"<p>\s*@@D@@\s*</p>", "<details>", body)
    body = re.sub(r"<p>\s*@@ED@@\s*</p>", "</details>", body)
    body = re.sub(r"<p>\s*@@S@@(.*?)@@ES@@\s*</p>", r"<summary>\1</summary>", body, flags=re.S)
    body = body.replace("@@D@@", "<details>").replace("@@ED@@", "</details>")
    body = re.sub(r"@@S@@(.*?)@@ES@@", r"<summary>\1</summary>", body, flags=re.S)
    body = re.sub(r"<p>\s*(</?details>|</?summary>)\s*</p>", r"\1", body)
    return body

LANG_LABEL = {"c": "C", "sh": "shell", "bash": "shell", "shell": "shell", "asm": "asm",
              "text": "text", "": "code", "plaintext": "text", "console": "shell", "makefile": "make",
              "python": "py", "py": "py", "go": "go", "rust": "rust", "yaml": "yaml", "json": "json"}

# ---------- 链接改写 ----------
def rewrite_links(body, cur_html_rel):
    """cur_html_rel：当前页相对仓库根的路径，如 '05-linux-kernel/html/chapter-04.html'"""
    def rel_from_cur(target_rel_repo):
        """target_rel_repo 形如 '05-linux-kernel/html/chapter-03.html'（仓库根相对）"""
        cur_dir = (WORKSPACE / cur_html_rel).parent
        target = WORKSPACE / target_rel_repo
        return os.path.relpath(target, cur_dir).replace("\\", "/")

    # 当前页所在 book（最长前缀匹配）
    cur_book_root = ""
    for r in BOOK_ROOTS:
        if cur_html_rel == r + "/html" or cur_html_rel.startswith(r + "/html/"):
            cur_book_root = r
            break
    cur_book_anchors = BOOK_ANCHORS.get(cur_book_root, {})

    # 章内 section 缓存
    cur_html_name = Path(cur_html_rel).name
    m_cur = re.match(r"chapter-(\d+)", cur_html_name)
    cur_chno = int(m_cur.group(1)) if m_cur else None
    intra_sections = set()
    if cur_chno is not None:
        for k, v in cur_book_anchors.items():
            if k.startswith("s-") and v == cur_html_name:
                intra_sections.add(k)

    def resolve_target(repo_rel):
        """根据 repo_rel 解析出 (target_book_root, anchor_in_book, target_html_path_from_book_html_dir)"""
        # 1) 找最长的已知 book_root 前缀
        for r in BOOK_ROOTS:
            if repo_rel == r or repo_rel.startswith(r + "/"):
                tail = repo_rel[len(r)+1:] if repo_rel != r else ""
                # tail 形如 "chapter-02-hello-world/notes/section-2-..." 或 "chapter-02/"
                return r, tail
        # 2) 无前缀 → 当前书
        return cur_book_root, repo_rel

    def anchor_from_tail(tail, anchors_map):
        """在 tail 里找 section/chapter/appendix 锚点（支持 notes/ 与平铺命名、1–N 级编号）。"""
        m_sec = re.search(r"(?:notes/)?(?:section[-_])?(\d+(?:\.\d+)*(?:\.[xX]+)?)[-_.][^/]*$", tail)
        if m_sec:
            a = "s-" + m_sec.group(1).replace(".", "-").lower()
            if a in anchors_map:
                return a
        m_ch = re.search(r"(?:chapter|ch|Chapter)[-_]?(\d+)", tail, re.I)
        if m_ch:
            a = f"ch-{int(m_ch.group(1))}"
            if a in anchors_map:
                return a
        m_app = re.search(r"appendix[-_]?([A-Za-z])", tail)
        if m_app:
            a = f"app-{m_app.group(1).upper()}"
            if a in anchors_map:
                return a
        return None

    def repl(m):
        label, url = m.group(2), m.group(1)
        if url.startswith(("http://", "https://", "#", "mailto:")):
            return m.group(0)
        if "#" in url and not url.startswith("#"):
            path_part, frag = url.split("#", 1)
        else:
            path_part, frag = url, None
        if not path_part:
            return m.group(0)
        norm = re.sub(r"^\./", "", path_part).replace("\\", "/")
        repo_rel = re.sub(r"^(\.\./)+", "", norm)

        # 1) 章内裸 section 引用（无 chapter 前缀，且指向当前章）
        #    ⚠️ 必须先确认 repo_rel 不属于别的书：跨书链接形如 "../../../05-linux-kernel/…"，
        #       剥掉 ../ 后以数字目录名开头，"05-linux-kernel" 的 "05" 会被下面的正则误判成
        #       章内小节号；若当前页恰好存在同名 anchor（如 05-task-list-vs-runqueue.md → s-05），
        #       就会生成同页锚点 href="#s-05"，把跨书链接静默指向本页无关小节。
        m_sec_bare = re.match(r"(?:section[-_])?(\d+(?:\.\d+|[xX]+)?)[-_]", repo_rel)
        if m_sec_bare and cur_chno is not None:
            anchor = "s-" + m_sec_bare.group(1).replace(".", "-").lower()
            if anchor in intra_sections and resolve_target(repo_rel)[0] == cur_book_root:
                return f'<a href="#{anchor}">{label}</a>'

        # 2) README.md 引用 → 目标章 #intro
        if repo_rel.endswith("README.md"):
            m_ch = re.search(r"(?:chapter|ch|Chapter)[-_]?(\d+)", repo_rel, re.I)
            tgt_book, _ = resolve_target(repo_rel)
            if m_ch:
                a = f"ch-{int(m_ch.group(1))}"
                if a in BOOK_ANCHORS.get(tgt_book, {}):
                    if tgt_book == cur_book_root and int(m_ch.group(1)) == cur_chno:
                        return f'<a href="#intro">{label}</a>'
                    repo_html_path = f"{tgt_book}/html/{BOOK_ANCHORS[tgt_book][a]}"
                    return f'<a href="{rel_from_cur(repo_html_path)}#intro">{label}</a>'
            elif cur_chno is not None and tgt_book == cur_book_root:
                return f'<a href="#intro">{label}</a>'

        # 3) 解析目标书 + 锚点
        target_book, tail = resolve_target(repo_rel)
        target_anchors = BOOK_ANCHORS.get(target_book, {})
        anchor = anchor_from_tail(tail, target_anchors) if tail else None
        if anchor and anchor in target_anchors:
            html_file = target_anchors[anchor]
            repo_html_path = f"{target_book}/html/{html_file}"
            href = rel_from_cur(repo_html_path) + f"#{anchor}"
            return f'<a href="{href}">{label}</a>'

        # 4) 已知书 root（无 tail 或 README）→ 该书封面
        if target_book in BOOK_ANCHORS and (not tail or tail == "README.md"):
            idx = f"{target_book}/html/index.html"
            if (WORKSPACE / target_book / "html" / "index.html").exists():
                return f'<a href="{rel_from_cur(idx)}">{label}</a>'
            return f'<a href="{REPO_GH}/{repo_rel}">{label}</a>'

        # 5) 兜底：GitHub
        return f'<a href="{REPO_GH}/{repo_rel}">{label}</a>'
    return re.sub(r'<a href="([^"]+)">(.*?)</a>', repl, body, flags=re.S)

def convert_body(md_text, cur_html_rel):
    text = preprocess(md_text)
    body = md_lib.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    def repl_pre(m):
        cls = m.group(1)
        lang = cls.replace("language-", "") if cls else ""
        label = LANG_LABEL.get(lang, lang or "code")
        return f'<pre class="code" data-label="{label}"><code>'
    body = re.sub(r'<pre><code(?: class="(language-[^"]*)")?>', repl_pre, body)
    body = re.sub(r"<code>", '<code class="c">', body)
    body = re.sub(r"(<table>)", r'<div class="tbl-wrap">\1', body)
    body = re.sub(r"(</table>)", r"\1</div>", body)
    body = restore_details(body)
    body = rewrite_links(body, cur_html_rel)
    return body

# ---------- 单个 section 渲染 ----------
def render_section(sec_path, anchor, sec_label="", cur_html_rel=""):
    text = sec_path.read_text(encoding="utf-8")
    lines = text.split("\n")
    title_m = re.match(r"^#\s+(.*)$", lines[0])
    title = title_m.group(1).strip() if title_m else sec_path.stem
    mm = re.match(r"^(\d+(?:\.\d+|\.x)?)\s*[-_:：]?\s*(.*)$", title)
    sec_no, sec_title = (mm.group(1), mm.group(2).strip()) if mm else (sec_label, title)
    rest = "\n".join(lines[1:])
    body = convert_body(rest, cur_html_rel)
    body = re.sub(r"^<h3([^>]*)>", r'<h3 class="sub"\1>', body)
    no_html = f'<div class="sec-no">{html_mod.escape(sec_no)}</div>' if sec_no else ""
    h = f'<h2>{html_mod.escape(sec_title or title)}</h2>'
    return f'      <section class="section" id="{anchor}">\n        <div class="sec-head">{no_html}{h}</div>\n{body}\n      </section>'

# ---------- README 解析 ----------
def render_readme(chapter_dir, cur_html_rel):
    p = chapter_dir / "README.md"
    if not p.exists():
        return None, None, "", ""
    text = p.read_text(encoding="utf-8")
    title = ""
    for ln in text.split("\n")[:6]:
        m = re.match(r"^#\s+(.*)$", ln)
        if m:
            title = m.group(1).strip()
            break
    blocks = re.split(r"\n(?=## )", text)
    intro_blocks, quiz_block = [], None
    for b in blocks:
        head = b.split("\n", 1)[0]
        if head.startswith("## 章节自测") or head.startswith("## 自测") or "自测" in head:
            quiz_block = b
        elif head.startswith("## 小节") or head.startswith("## 目录"):
            continue
        elif head.startswith("# "):
            # 标题块：只丢标题行本身（页面标题由 page() 单独渲染），
            # 保留标题行以下的内容——否则章首的导读/提示横幅会被静默丢弃。
            rest = b.split("\n", 1)[1] if "\n" in b else ""
            if rest.strip():
                intro_blocks.append(rest)
        else:
            intro_blocks.append(b)
    intro_html = convert_body("\n".join(intro_blocks), cur_html_rel) if intro_blocks else ""
    quiz_html = ""
    if quiz_block:
        qbody = "\n".join(quiz_block.split("\n")[1:])
        qhtml = convert_body(qbody, cur_html_rel)
        def qa_repl(m):
            return f'<div class="qa"><div class="qa-q"><span class="qid">{m.group(1)}</span>{m.group(2)}</div><div class="qa-a">'
        qhtml = re.sub(r"<h3>(Q\d+):?\s*(.*?)</h3>", qa_repl, qhtml)
        parts = re.split(r'(<div class="qa">)', qhtml)
        rebuilt, buf = [], ""
        for part in parts:
            if part == '<div class="qa">':
                if buf:
                    rebuilt.append(buf + "</div></div>")
                buf = part
            else:
                buf += part
        if buf:
            rebuilt.append(buf + "</div></div>")
        qhtml = "".join(rebuilt)
        quiz_html = f'      <section class="section" id="quiz">\n        <div class="sec-head"><div class="sec-no">★</div><h2>章节自测</h2></div>\n{qhtml}\n      </section>'
    return title, None, intro_html, quiz_html

# ---------- 页面骨架 ----------
EXTRA_CSS = """
.section h3.sub{font-family:var(--font-display);font-size:20px;font-weight:600;letter-spacing:-.01em;color:var(--paper);margin:44px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--line)}
.section h4{font-family:var(--font-display);font-size:16.5px;font-weight:600;color:var(--paper);margin:32px 0 10px}
.section h5{font-family:var(--font-mono);font-size:12.5px;letter-spacing:.08em;color:var(--red);text-transform:uppercase;margin:28px 0 8px}
.section .lead{color:var(--muted);font-size:16.5px;margin-bottom:22px}
.section p{margin:14px 0}
.section ul,.section ol{margin:14px 0 14px 4px;padding-left:22px}
.section li{margin:6px 0}
.section ul ul{margin:6px 0}
details{border:1px solid var(--line);border-radius:10px;background:var(--ink-2);margin:14px 0;overflow:hidden}
details summary{cursor:pointer;list-style:none;padding:11px 16px;font-family:var(--font-mono);font-size:12.5px;color:var(--red);letter-spacing:.06em;user-select:none}
details summary::-webkit-details-marker{display:none}
details summary::before{content:"▸ ";color:var(--red)}
details[open] summary::before{content:"▾ "}
details summary:hover{background:var(--ink-3)}
details > *:not(summary){margin:0 16px}
details p, details li{margin:10px 0;color:var(--paper)}
details .code{margin:12px 16px}
details .tbl-wrap{margin:12px 16px}
details blockquote{margin:12px 16px}
hr{border:none;border-top:1px solid var(--line);margin:34px 0}
.section a code.c{color:var(--red)}
.meta span.hft{border-color:var(--red-dim);color:var(--red)}
.nav a .n{min-width:2.6em}
"""

def page(ch_title, ch_sub, sections_html, quiz_html, nav_items, book_nav, stats, css_extra=""):
    toc = "\n".join(
        f'          <a href="#{a}"><span class="n">{n}</span>{t}</a>' for a, n, t in nav_items
    )
    meta = (
        f'<span>book <b>{html_mod.escape(stats["book"])}</b></span>'
        f'<span>chapter <b>{html_mod.escape(stats["no"])}</b></span>'
        f'<span>sections <b>{stats["secs"]}</b></span>'
        f'<span>quiz <b>{stats["quiz"]}</b></span>'
        f'<span class="hft">hft-embedded-linux-study</span>'
    )
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html_mod.escape(ch_title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet">
<style>
{STYLE}
{EXTRA_CSS}
{css_extra}
</style>
</head>
<body>
<div id="progress"></div>
<div class="layout">
  <aside class="sidebar">
    <div class="brand">
      <div class="dot"></div>
      <div>
        <strong>{html_mod.escape(stats["book"])}</strong>
        <small>hft-embedded-linux-study</small>
      </div>
    </div>
    <div class="nav-label">本章</div>
    <nav class="nav">
{toc}
    </nav>
    <div class="nav-label">全书</div>
    <nav class="nav">
{book_nav}
    </nav>
  </aside>

  <main class="main">
    <header class="hero">
      <div class="hero-grid"></div>
      <div class="content" style="grid-template-columns:1fr">
        <div>
          <div class="eyebrow">{html_mod.escape(ch_sub)}</div>
          <h1>{html_mod.escape(ch_title)}</h1>
          <div class="meta">
{meta}
          </div>
        </div>
      </div>
    </header>

{sections_html}

{quiz_html}

    <footer class="footer">
      <div class="content">
        <p>Generated from <code class="c">{html_mod.escape(stats["from"])}</code> · hft-embedded-linux-study</p>
      </div>
    </footer>
  </main>
</div>
<script>
(function(){{
  var bar=document.getElementById('progress');
  function onScroll(){{
    var h=document.documentElement;
    var max=h.scrollHeight-h.clientHeight;
    bar.style.width=(max>0?(h.scrollTop/max)*100:0)+'%';
  }}
  document.addEventListener('scroll',onScroll,{{passive:true}});
  onScroll();
  var links=document.querySelectorAll('.sidebar .nav a[href^="#"]');
  var map={{}};
  links.forEach(function(a){{var id=a.getAttribute('href').slice(1);map[id]=a;}});
  var secs=Array.prototype.map.call(document.querySelectorAll('main [id]'),function(el){{return el.id;}});
  var obs=new IntersectionObserver(function(entries){{
    entries.forEach(function(e){{
      if(e.isIntersecting&&map[e.target.id]){{
        links.forEach(function(a){{a.classList.remove('active');}});
        map[e.target.id].classList.add('active');
      }}
    }});
  }},{{rootMargin:'-20% 0px -70% 0px',threshold:0}});
  secs.forEach(function(id){{var el=document.getElementById(id);if(el)obs.observe(el);}});
}})();
</script>
</body>
</html>
"""

# ---------- 构建一本书的所有页 ----------
def build_chapter(book, chno, chapter_dir, secs, book_nav, all_books_nav):
    html_file = f"{book['out']}/chapter-{chno:02d}.html"
    cur_rel = html_file
    nav_items, sections_html = [], []
    for anchor, label, sec_path in secs:
        sections_html.append(render_section(sec_path, anchor, label, cur_rel))
        text = sec_path.read_text(encoding="utf-8")
        first = text.split("\n", 1)[0]
        mm = re.match(r"^#\s+(?:[Ii]tem\s*|条款\s*)?(\d+(?:\.\d+)*)\s*[:：]?\s*(.*)$", first)
        if mm:
            no, t = mm.group(1), mm.group(2).strip()
        else:
            no, t = label or "", sec_path.stem
        nav_items.append((anchor, no, t))
    title, _, intro_html, quiz_html = render_readme(chapter_dir, cur_rel)
    if not title:
        title = f"Ch {chno} · {chapter_dir.name}"
    if intro_html and intro_html.strip():
        intro_section = f'      <section class="section" id="intro">\n        <div class="sec-head"><div class="sec-no">00</div><h2>导读</h2></div>\n{intro_html}\n      </section>'
        sections_html.insert(0, intro_section)
        nav_items.insert(0, ("intro", "00", "导读"))
    if quiz_html:
        nav_items.append(("quiz", "★", "章节自测"))
    stats = {"book": " · ".join(book["root"].split("/")[-2:]),
             "no": f"Ch {chno}",
             "secs": len(nav_items) - (1 if quiz_html else 0),
             "quiz": "yes" if quiz_html else "—",
             "from": chapter_dir.relative_to(WORKSPACE).as_posix()}
    return page(title, book["sub_zh"], "\n".join(sections_html), quiz_html or "", nav_items, book_nav, stats)

def build_appendix(book, letter, app_path, book_nav):
    html_file = f"{book['out']}/appendix-{letter}.html"
    cur_rel = html_file
    if app_path.is_file():
        files = [app_path]
    else:
        files = sorted(app_path.glob("*.md"))
    if not files:
        return None
    # 整页标题：README 或第一个文件标题或目录名
    title = f"Appendix {letter} · {app_path.stem}"
    for probe in (app_path / "README.md", files[0]) if app_path.is_dir() else (files[0],):
        if probe.is_file():
            for ln in probe.read_text(encoding="utf-8").split("\n")[:6]:
                m = re.match(r"^#\s+(.*)$", ln)
                if m:
                    title = m.group(1).strip()
                    break
            if title != f"Appendix {letter} · {app_path.stem}":
                break
    sections_html, nav_items = [], []
    for i, f in enumerate(files, 1):
        text = f.read_text(encoding="utf-8")
        lines = text.split("\n")
        t = f.stem
        for ln in lines[:6]:
            m = re.match(r"^#\s+(.*)$", ln)
            if m:
                t = m.group(1).strip()
                break
        body = convert_body("\n".join(lines[1:]), cur_rel)
        body = re.sub(r"^<h3([^>]*)>", r'<h3 class="sub"\1>', body)
        anchor = f"app-{letter.lower()}" if len(files) == 1 else f"app-{letter.lower()}-{i}"
        sections_html.append(
            f'      <section class="section" id="{anchor}">\n'
            f'        <div class="sec-head"><div class="sec-no">{letter}{"" if len(files)==1 else f".{i}"}</div><h2>{html_mod.escape(t)}</h2></div>\n'
            f'{body}\n      </section>'
        )
        nav_items.append((anchor, letter if len(files) == 1 else f"{letter}.{i}", t))
    stats = {"book": " · ".join(book["root"].split("/")[-2:]),
             "no": f"App {letter}",
             "secs": len(nav_items),
             "quiz": "—",
             "from": app_path.relative_to(WORKSPACE).as_posix()}
    return page(title, book["sub_zh"], "\n".join(sections_html), "", nav_items, book_nav, stats)

def build_book(book, chapters, appendices):
    """生成一本书的所有页 + 封面 index.html。返回页数。"""
    book_root = WORKSPACE / book["root"]
    out_dir = WORKSPACE / book["out"]
    out_dir.mkdir(parents=True, exist_ok=True)
    # 书内导航：本章文件 + 其它本文件
    all_pages = []
    for chno, _, _ in chapters:
        all_pages.append((chno, f"chapter-{chno:02d}.html"))
    for letter, _ in appendices:
        all_pages.append((letter, f"appendix-{letter}.html"))
    book_nav = "\n".join(
        f'          <a href="{h}#intro"><span class="n">{str(n).zfill(2) if isinstance(n,int) else n}</span>{html_mod.escape(book.get("chapter_titles",{}).get(n, h))}</a>'
        for n, h in all_pages
    )
    n = 0
    for chno, chapter_dir, secs in chapters:
        html = build_chapter(book, chno, chapter_dir, secs, book_nav, None)
        _write_if_changed(out_dir / f"chapter-{chno:02d}.html", html)
        n += 1
    for letter, app_path in appendices:
        html = build_appendix(book, letter, app_path, book_nav)
        if html is None:
            continue
        _write_if_changed(out_dir / f"appendix-{letter}.html", html)
        n += 1
    # 图片等资源：book/**/assets/* → html/assets/，与 md 里的相对路径引用对应
    for adir in book_root.rglob("assets"):
        if adir.is_dir():
            dest = out_dir / "assets"
            dest.mkdir(exist_ok=True)
            for f in adir.iterdir():
                if not f.is_file():
                    continue
                d = dest / f.name
                # 内容相同就跳过：避免重复拷贝，也绕开文件被预览占用导致的写失败
                if d.exists() and d.read_bytes() == f.read_bytes():
                    continue
                try:
                    shutil.copy2(f, d)
                except PermissionError:
                    print(f"  ! assets 拷贝跳过（文件被占用）: {d}")
    return n, all_pages

# ---------- 顶层封面（跨全部书，按领域分组） ----------
def build_top_index(book_meta):
    """生成顶层封面（html/index.html + 根 index.html）—— 全部书封面，按领域分组。
    根 index.html 直接渲染完整封面，替代 meta-refresh 跳转页，打开 Pages 根路径即见内容。"""
    # book_meta: (book, chapters, appendices) 与 BOOKS 顺序一致
    per_book = {}
    chapters_total = 0
    for book, chapters, appendices in book_meta:
        per_book[book["root"]] = (len(chapters), len(appendices))
        chapters_total += len(chapters)

    def render(top_idx_dir):
        by_group = {}
        total_pages = 0
        idx = 0
        for book in BOOKS:
            nch, napp = per_book.get(book["root"], (0, 0))
            total_pages += nch + napp
            root = WORKSPACE / book["root"]
            meta = f"{nch} 章" + (f" + {napp} 附录" if napp else "")
            href = os.path.relpath(root / "html" / "index.html", top_idx_dir).replace("\\", "/")
            idx += 1
            card = (f'      <a class="book-card" href="{href}">'
                    f'<div class="sec-no">{idx:02d}</div>'
                    f'<h2>{html_mod.escape(book["title_zh"])}</h2>'
                    f'<p class="lead">{html_mod.escape(book["sub_zh"])} · {meta}</p>'
                    f'<code class="c">{book["root"]}</code>'
                    f'</a>')
            by_group.setdefault(book["group"], []).append(card)
        sections = []
        for gkey, gname in GROUP_ORDER:
            cards = by_group.get(gkey)
            if not cards:
                continue
            sections.append(
                f'<div class="grp"><h2 class="grp-title"><span class="gdot"></span>{gname}</h2>\n'
                + "\n".join(cards) + "\n</div>"
            )
        grid = "\n".join(sections)
        out = top_idx_dir / "index.html"
        out.parent.mkdir(exist_ok=True)
        return total_pages, grid

    total_pages, grid = render(WORKSPACE / "html")
    _, grid_root = render(WORKSPACE)
    for top_idx_dir, g in ((WORKSPACE / "html", grid), (WORKSPACE, grid_root)):
        out = top_idx_dir / "index.html"
        css_extra = """
.grp{margin:34px 0 6px}
.grp-title{font-family:var(--font-display);font-size:15px;font-weight:600;letter-spacing:.08em;color:var(--red);text-transform:uppercase;display:flex;align-items:center;gap:10px;margin:0 0 6px;border-bottom:1px solid var(--line);padding-bottom:10px}
.grp-title .gdot{width:9px;height:9px;border-radius:50%;background:var(--red);flex:0 0 auto}
.book-card{display:block;padding:24px 28px;border:1px solid var(--line);border-radius:12px;background:var(--ink-2);text-decoration:none;color:var(--paper);transition:all .15s;margin:10px 0}
.book-card:hover{border-color:var(--red);background:var(--ink-3);transform:translateX(4px)}
.book-card h2{font-family:var(--font-display);font-size:22px;font-weight:600;margin:8px 0 4px;color:var(--paper)}
.book-card .lead{color:var(--muted);font-size:14px;margin:0 0 10px}
.book-card .sec-no{color:var(--red);font-family:var(--font-mono);font-size:13px;letter-spacing:.06em}
"""
        body = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>hft-embedded-linux-study · 笔记阅读版</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet">
<style>{STYLE}{EXTRA_CSS}{css_extra}</style>
</head>
<body>
<div id="progress"></div>
<div class="layout">
  <main class="main">
    <header class="hero">
      <div class="hero-grid"></div>
      <div class="content" style="grid-template-columns:1fr">
        <div>
          <div class="eyebrow">hft-embedded-linux-study</div>
          <h1>Notes<br><span class="accent">Reading Edition</span></h1>
          <p class="sub">HFT / 嵌入式 Linux / C / 内核 / 内存 / 性能 / eBPF — 全套逐章精读笔记，每章一单文件 HTML。</p>
          <div class="meta">
            <span>books <b>{len(BOOKS)}</b></span>
            <span>chapters <b>{chapters_total}</b></span>
            <span>pages <b>{total_pages}</b></span>
            <span class="hft">github.com/cshonor</span>
          </div>
        </div>
      </div>
    </header>
    <div class="content">
{g}
    </div>
  </main>
</div>
</body></html>"""
        _write_if_changed(out, body)
    return len(BOOKS)

# ---------- 每本书封面 index.html ----------
def build_book_index(book, n_pages, all_pages):
    out_dir = WORKSPACE / book["out"]
    cards = []
    chapter_titles = build_chapter_titles(book)
    for n, h in all_pages:
        is_ch = isinstance(n, int)
        title = chapter_titles.get(n, h)
        no_str = f"{n:02d}" if is_ch else str(n)
        cards.append(
            f'      <a class="book-card" href="{h}">'
            f'<div class="sec-no">{no_str}</div>'
            f'<h2>{html_mod.escape(title)}</h2>'
            f'<p class="lead">{h}</p>'
            f'</a>'
        )
    grid = "\n".join(cards)
    css_extra = """
.book-card{display:block;padding:18px 22px;border:1px solid var(--line);border-radius:10px;background:var(--ink-2);text-decoration:none;color:var(--paper);transition:all .15s;margin:8px 0}
.book-card:hover{border-color:var(--red);background:var(--ink-3);transform:translateX(4px)}
.book-card h2{font-family:var(--font-display);font-size:18px;font-weight:600;margin:6px 0 2px;color:var(--paper)}
.book-card .lead{color:var(--muted);font-family:var(--font-mono);font-size:12px;margin:0}
.book-card .sec-no{color:var(--red);font-family:var(--font-mono);font-size:12px;letter-spacing:.06em}
"""
    top_idx_rel = os.path.relpath(WORKSPACE / "html" / "index.html", out_dir).replace("\\", "/")
    body = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html_mod.escape(book["title_zh"])}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet">
<style>{STYLE}{EXTRA_CSS}{css_extra}</style>
</head>
<body>
<div id="progress"></div>
<div class="layout">
  <main class="main">
    <header class="hero">
      <div class="hero-grid"></div>
      <div class="content" style="grid-template-columns:1fr">
        <div>
          <div class="eyebrow">{html_mod.escape(book["sub_zh"])}</div>
          <h1>{html_mod.escape(book["title_zh"])}</h1>
          <p class="sub">{n_pages} 份单文件 HTML · 全部章节聚合，离线可读。</p>
          <div class="meta">
            <span>book <b>{html_mod.escape(book["root"])}</b></span>
            <span>pages <b>{n_pages}</b></span>
            <span class="hft">hft-embedded-linux-study</span>
          </div>
        </div>
      </div>
    </header>
    <div class="content">
{grid}
    </div>
    <footer class="footer"><div class="content"><p><a href="{top_idx_rel}"><code class="c">← 全套笔记总目录</code></a></p></div></footer>
  </main>
</div>
</body></html>"""
    _write_if_changed(out_dir / "index.html", body)

def build_chapter_titles(book):
    """从 README 头一行解析章节标题，作为封面卡片的副标题。"""
    titles = {}
    root = WORKSPACE / book["root"]
    ch_dirs = []
    for d in root.iterdir():
        if d.is_dir():
            no = chapter_no(d.name)
            if no is not None:
                ch_dirs.append((no, d))
    ch_dirs.sort(key=lambda x: x[0])
    if not ch_dirs:
        ch_dirs = [(1, root)]
    for chno, d in ch_dirs:
        rd = d / "README.md"
        title = d.name if d != root else book["title_zh"]
        if rd.exists():
            for ln in rd.read_text(encoding="utf-8").split("\n")[:6]:
                mm = re.match(r"^#\s+(.*)$", ln)
                if mm:
                    title = mm.group(1).strip()
                    # 去掉序号前缀 Ch X · 或 第 X 章
                    title = re.sub(r"^(Ch\s*\d+\s*[·\-:：]\s*|第\s*\d+\s*章\s*[·\-:：]?\s*)", "", title)
                    break
        titles[chno] = title
    for letter, p in collect_appendices(root):
        title = p.name
        src = p if p.is_file() else (p / "README.md" if (p / "README.md").exists() else None)
        if src is not None and src.is_file():
            for ln in src.read_text(encoding="utf-8").split("\n")[:6]:
                mm = re.match(r"^#\s+(.*)$", ln)
                if mm:
                    title = mm.group(1).strip()
                    title = re.sub(r"^附录\s*[A-Z]\s*[·\-:：]?\s*", "", title)
                    break
        titles[letter] = title
    return titles

# ---------- main ----------
DIR_CSS = """
body{background:var(--ink);color:var(--paper);font-family:var(--font-mono);margin:0}
.dirwrap{max-width:880px;margin:0 auto;padding:34px 20px 70px}
.crumbs{font-size:13px;color:var(--muted);margin-bottom:20px;line-height:1.7;word-break:break-all}
.crumbs a{color:var(--red);text-decoration:none}
.crumbs a:hover{text-decoration:underline}
h1{font-family:var(--font-display);font-size:26px;font-weight:700;margin:0 0 6px}
.dsub{color:var(--muted);font-size:13px;margin:0 0 22px}
.dirlist{border:1px solid var(--line);border-radius:12px;background:var(--ink-2);overflow:hidden}
.frow{display:flex;align-items:center;gap:12px;padding:11px 18px;border-bottom:1px solid var(--line);text-decoration:none;color:var(--paper);font-size:14px;transition:background .12s}
.frow:last-child{border-bottom:none}
.frow:hover{background:var(--ink-3)}
.frow.book .fname{color:var(--red)}
.fname{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fnote{color:var(--muted);font-size:12px;white-space:nowrap}
.fico{width:22px;text-align:center;flex:none}
.gen{color:var(--muted);font-size:11px;margin-top:18px}
@media(max-width:640px){.fnote{display:none}}
"""

FILE_ICONS = {".md": "📄", ".py": "🐍", ".css": "🎨", ".html": "🌐", ".png": "🖼", ".jpg": "🖼", ".jpeg": "🖼",
              ".gif": "🖼", ".svg": "🖼", ".pdf": "📕", ".json": "🔧", ".txt": "📃", ".sh": "⚙"}


DIR_GEN_MARK = "目录导航页由 build_all.py 自动生成"


def _u(name):
    """最小 URL 转义：只处理 href 中会破坏语义的字符，中文保持原样。"""
    return (name.replace("%", "%25").replace("#", "%23")
                .replace(" ", "%20").replace("?", "%3F"))


def _write_retry(path, text, tries=40):
    """写入文件，容忍杀软/同步盘瞬时锁（PermissionError 时删除重写/换名替换）。
    锁通常数秒~数十秒释放，默认 40 次、退避 1→5s（约 3 分钟内持续重试）。"""
    import time
    for i in range(tries):
        try:
            path.write_text(text, encoding="utf-8")
            return
        except PermissionError:
            try:
                if path.exists():
                    os.remove(path)  # 删除被锁文件后重写
                    path.write_text(text, encoding="utf-8")
                    return
            except OSError:
                pass
            tmp = path.with_suffix(path.suffix + f".tmp{i}")
            try:
                tmp.write_text(text, encoding="utf-8")
                os.replace(tmp, path)
                return
            except OSError:
                if tmp.exists():
                    try: os.remove(tmp)
                    except OSError: pass
            if i == tries - 1:
                raise
            time.sleep(min(1.0 * (i + 1), 5.0))


def _write_if_changed(path, text):
    """内容未变则跳过写入（既是抗杀软写锁的正解，也让增量重跑从分钟级降到秒级）。"""
    try:
        if path.exists() and path.read_text(encoding="utf-8") == text:
            return
    except OSError:
        pass  # 读失败（锁）也继续走重试写入
    _write_retry(path, text)


def build_dir_indexes():
    """为所有没有 index.html 的文件夹生成目录导航页 —— 全站按文件夹逐级浏览。"""
    roots = {b["root"]: b for b in BOOKS}
    root_idx = WORKSPACE / "index.html"
    css_path = WORKSPACE / "cfs-style.css"
    cover_dirs = {WORKSPACE, WORKSPACE / "html"} | {WORKSPACE / b["root"] / "html" for b in BOOKS}
    count = 0
    for dirpath, dirnames, filenames in os.walk(WORKSPACE):
        # 排除版本控制与构建产物目录 —— 否则 cargo 的 target/ 会被逐级生成
        # 上千个 index.html（构建产物里再生成构建产物），既拖慢 build 又污染磁盘。
        dirnames[:] = sorted((d for d in dirnames if d not in SKIP_DIRS), key=_nat_key)
        d = Path(dirpath)
        if d in cover_dirs:
            continue  # 封面页所在目录跳过（封面不覆盖）
        rel = d.relative_to(WORKSPACE)
        rel_posix = rel.as_posix()
        name = rel_posix if rel_posix != "." else str(WORKSPACE.name)
        # 面包屑：根 → 各级父目录
        crumbs = [f'<a href="{os.path.relpath(root_idx, d).replace(os.sep, "/")}">🏠 hft-embedded-linux-study</a>']
        acc = ""
        for seg in rel.parts:
            acc = f"{acc}/{seg}" if acc else seg
            parent = WORKSPACE / acc
            if (parent / "index.html").exists():
                href = os.path.relpath(parent / "index.html", d).replace(os.sep, "/")
                crumbs.append(f' / <a href="{href}">{seg}</a>')
            else:
                crumbs.append(f" / {seg}")
        # 子目录条目
        rows = []
        for sub in dirnames:
            sp = d / sub
            sub_rel = f"{rel_posix}/{sub}" if rel_posix != "." else sub
            cover = sp / "html" / "index.html"
            if sub_rel in roots:
                book = roots[sub_rel]
                href = _u(os.path.relpath(cover, d).replace(os.sep, "/"))
                rows.append(
                    f'<a class="frow book" href="{href}"><span class="fico">📖</span>'
                    f'<span class="fname">{html_mod.escape(book["title_zh"])}</span>'
                    f'<span class="fnote">{html_mod.escape(sub)} · HTML 阅读版</span></a>')
            elif cover.exists():
                href = _u(os.path.relpath(cover, d).replace(os.sep, "/"))
                rows.append(
                    f'<a class="frow book" href="{href}"><span class="fico">📖</span>'
                    f'<span class="fname">{html_mod.escape(sub)}</span>'
                    f'<span class="fnote">HTML 阅读版</span></a>')
            else:
                n_items = sum(1 for x in sp.iterdir()
                              if not (x.is_file() and ".tmp" in x.name))
                rows.append(
                    f'<a class="frow" href="{_u(sub)}/"><span class="fico">📁</span>'
                    f'<span class="fname">{html_mod.escape(sub)}</span>'
                    f'<span class="fnote">{n_items} 项</span></a>')
        # 文件条目
        for f in sorted(filenames, key=_nat_key):
            if f.startswith(".") or f == "index.html" or ".tmp" in f:
                continue
            icon = FILE_ICONS.get(Path(f).suffix.lower(), "📄")
            rows.append(
                f'<a class="frow" href="{_u(f)}"><span class="fico">{icon}</span>'
                f'<span class="fname">{html_mod.escape(f)}</span></a>')
        body = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html_mod.escape(name)} · 目录</title>
<link rel="stylesheet" href="{os.path.relpath(css_path, d).replace(os.sep, "/")}">
<style>{DIR_CSS}</style>
</head>
<body>
<div class="dirwrap">
  <nav class="crumbs">{''.join(crumbs)}</nav>
  <h1>📁 {html_mod.escape(name)}</h1>
  <p class="dsub">{len(dirnames)} 个子目录 · {len(rows) - len(dirnames)} 个文件</p>
  <div class="dirlist">
{chr(10).join('  ' + r for r in rows) if rows else '  <div class="frow"><span class="fico">—</span><span class="fname">空目录</span></div>'}
  </div>
  <p class="gen">目录导航页由 build_all.py 自动生成</p>
</div>
</body>
</html>"""
        _write_if_changed(d / "index.html", body)
        count += 1
    return count


def main():
    # 1. 注册全局锚点（依赖全部书，但 books 间无交叉）
    book_meta = []  # (book, chapters, appendices, all_pages)
    for book in BOOKS:
        chapters, appendices = register_book_anchors(book)
        book_meta.append((book, chapters, appendices))

    # 2. 重新生成（先建章节需要先有锚点）
    total = 0
    for book, chapters, appendices in book_meta:
        # 把 chapter titles 注入到 book dict（封面用）
        book["chapter_titles"] = build_chapter_titles(book)
        n, all_pages = build_book(book, chapters, appendices)
        build_book_index(book, n, all_pages)
        total += n
        print(f"[{book['root']}] {n} 页")
    nb = build_top_index(book_meta)
    nd = build_dir_indexes()
    print(f"\n总计 {total} 章/附录页 + {nb} 本书封面 + 1 顶层封面 + {nd} 个文件夹目录页")

if __name__ == "__main__":
    main()
