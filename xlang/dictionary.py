"""The user-facing X language dictionary shown by X Studio.

This module is deliberately data-first: every entry is reviewable in tests and
the Tk window is only a view.  Beta entries describe what the compiler in this
repository accepts today; reference entries describe a documented boundary or
an Aster-defined feature that this Beta does not implement yet.
"""
from __future__ import annotations

from dataclasses import dataclass
from textwrap import dedent

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk


READY = "ready"
REFERENCE = "reference"
STATUS_LABEL = {
    READY: "本版已实现",
    REFERENCE: "定义已登记 · 本版尚未实现",
}


def _block(text: str) -> str:
    return dedent(text).strip("\n")


@dataclass(frozen=True, slots=True)
class DictEntry:
    key: str
    title: str
    category: str
    status: str
    tagline: str
    summary: str
    syntax: tuple[str, ...] = ()
    example: str = ""
    notes: tuple[str, ...] = ()
    example_file: str = ""

    @property
    def initial(self) -> str:
        """ASCII first letter used for the stacked dictionary index."""
        first = self.key[:1].upper()
        return first if "A" <= first <= "Z" else "#"

    def search_text(self) -> str:
        parts = [
            self.key,
            self.title,
            self.category,
            self.tagline,
            self.summary,
            *self.syntax,
            self.example,
            self.example_file,
            *self.notes,
        ]
        return "\n".join(parts).casefold()


def _entry(
    key: str,
    title: str,
    category: str,
    status: str,
    tagline: str,
    summary: str,
    *,
    syntax: tuple[str, ...] = (),
    example: str = "",
    notes: tuple[str, ...] = (),
    example_file: str = "",
) -> DictEntry:
    return DictEntry(
        key=key,
        title=title,
        category=category,
        status=status,
        tagline=tagline,
        summary=summary,
        # Syntax snippets carry meaningful block indentation (for example a
        # ``break`` nested under ``if``).  They are already written as
        # individual string literals, so ``dedent`` on every line would erase
        # that structure.  Only trim surrounding blank lines here; multi-line
        # runnable examples still use ``_block`` above and keep their shared
        # indentation removed.
        syntax=tuple(line.strip("\n") for line in syntax),
        example=_block(example) if example else "",
        notes=notes,
        example_file=example_file,
    )


DICTIONARY_ENTRIES: tuple[DictEntry, ...] = (
    _entry(
        "start", "快速开始 · 第一个 X 程序", "入门", READY,
        "有头 · 变量 · 函数 · printif",
        "X v0.1.1 Beta 是一个可编译、可运行、带原生窗口的工程小切片。"
        "下面这段程序可以直接放进 X Studio，按 F5 编译运行。",
        example=r"""
            #xiflook<>
            dif add（int/int……）：
                add=a+b+……
            answer = add(1, 2, 3)
            printif("1 + 2 + 3 = " + str(answer))
        """,
        example_file="hello.x",
        notes=(
            "F5 编译并运行；Ctrl+B 生成 EXE；F6 查看结构化 IR。",
            "在右下面板的「命令」栏输入 /? 或 help，再按 Enter，就能重新调出本字典。",
            "当前是 Beta 小切片，不是完整 X：未实现的语言保留字不会自动生效。",
        ),
    ),
    _entry(
        "program", "程序结构、注释与缩进", "入门", READY,
        "UTF-8 · 有头/无头 · 显式 X 源库 · 冒号块 · 四空格缩进",
        "一个 .x 源文件由可选的模式头、顶层赋值、函数定义、分支/循环与调用组成。"
        "当前有头与无头共用已接通的最小核心。X-0.1.3 使用 X 风格 #xiflook<...> "
        "头即为有头模式，不用即无头模式；C 头 #include 已不能再编译 X。"
        "空头默认装载 astdio.xh；纯 X 源库必须在头中显式写出。"
        "推荐聚合开发头 #xiflook<xlkf.xh>，会自动按序引入 xdif.xh 与 xalg.xh 并去重；"
        "也可保留低层写法 #xiflook<xdif.xh> 或 #xiflook<xdif.xh, xalg.xh>，"
        "其中 xalg.xh 单独显式写出仍会因缺 xdif.xh 报错。",
        syntax=(
            "#xiflook<...>   ← X 头：有头模式；尖括号可留空，默认 astdio.xh",
            "#xiflook<xlkf.xh>   ← 推荐：开发头聚合器自动引入 xdif.xh、xalg.xh",
            "#xiflook<xdif.xh>   ← 显式装载纯 X 源库 xdif.xh",
            "#xiflook<xdif.xh, xalg.xh>   ← 低层显式写法，两个子库都必须写出",
            "#include<...>   ← 已禁用：这是 C 文件头，不再定义 X 有头模式",
            "（不用 X 头即无头模式，也默认包含 astdio.xh）",
            "## 从双井号到行尾是单行注释（推荐）",
            "# 单个井号开始多行注释，遇到下一个 # 结束",
            "# 可以跨行书写；没有闭合的单个 # 会报 XV1004。",
            "语句",
            "ifs 条件:",
            "    缩进的语句",
        ),
        example=r"""
            #xiflook<>
            ## 这一行是单行注释
            # 这是多行注释的第一行
               它和下一行都会被忽略。
            #
            message = "你好，X"
            printif(message)
        """,
        notes=(
            "源文件使用 UTF-8；允许带 BOM 的 UTF-8。",
            "X-0.1.3：空 X 头默认 astdio.xh；其他 X 库必须填写明确文件名。目前可用 xdif.xh、xalg.xh 两个纯 X dif 实验源库，以及聚合开发头 xlkf.xh；推荐直接写 #xiflook<xlkf.xh>，它会自动按 xdif.xh→xalg.xh 引入并去重。低层直接写 xalg.xh 时仍须同时写 xdif.xh，不自动加载；xlkf.xh 本身没有函数体。它们不是动态库或自动 ABI；其他未注册库名报 XV1013，C 头 #include 报 XV1010。",
            "代码块用冒号结尾，块内用空格缩进（推荐每级 4 个空格）。不接受制表符缩进。",
            "圆括号、逗号、冒号可写半角 ( , : ，也可用 X 示例里的全角 （ ， ：。",
        ),
    ),
    _entry(
        "int", "int · 有界整数", "类型", READY,
        "int 闭区间 ±2^32 · 默认原生已实测 · 整数与浮点均有原生支持",
        "X-0.1.5 的默认原生 native-x64 后端已实测 int：按闭区间 [-2^32, +2^32] 执行，"
        "字面量和超极限赋值检查范围；普通 + - * 与一元负号按 2L+1 闭环取模，不借用宿主整数溢出。"
        "loint（±2^64）也已接通默认原生；float、floats、double（±2^32）同样由默认 native-x64 直接生成机器码，"
        "不需要显式 cpp 诊断后端，也不会调用 GCC、C++ 运行时或 CPython。",
        syntax=(
            "十进制整数：0、5、4294967296、-4294967296",
            "int 范围：[-2^32, +2^32] = [-4294967296, +4294967296]",
            "默认原生可用：int 字面量、int 算术、int(...)、str(int)",
            "默认原生已接通：loint ±2^64；混合 int/loint 只可比较，算术要同型",
            "默认原生已接通：float/floats/double ±2^32；跨数值类型可比较，算术要同型",
            "默认原生转换：float(x) · floats(x) · double(x)",
            "默认原生浮点输出固定两位小数；与显式 cpp 对照的舍入边界已实测一致",
        ),
        example=r"""
            #xiflook<>
            high = 4294967296
            low = -4294967296
            total = high + low
            printif(total)
        """,
        notes=(
            "普通 int 字面量超出 ±2^32：编译期诊断 XV3101 会提示改用 loint(...) 或显式转换。",
            "上述错误提示只说明前端接受该写法；loint 与浮点均已接通默认原生。"
            "X Studio 不会回退 C++：原生暂不支持的表面会报 XNAT9001 且不产生产物。",
            "裸大整数不自动升级为 loint；显式转换结果仍受目标类型范围检查。",
            "X-0.1.5 普通 + - * 与一元负号在闭区间首尾环回：例如 4294967296 + 1 → -4294967296，-4294967296 - 1 → 4294967296。",
            "旧式 sum 含首两项初始化后逐项普通相加，每一步按同一 int 闭环；至少 2 个 int 实参，不设 16 个人为上界。",
            "除零、取模零仍运行期报错；超极限变量赋值仍是单独的报错例外，不与普通表达式闭环混同。",
            "默认原生当前已接通 int、loint、float、floats、double，并另接通 list 容器；andifs 等仍有未实现项，不能称完整原始库。",
        ),
    ),
    _entry(
        "loint", "loint · 宽范围有界整数", "类型", READY,
        "loint 闭区间 ±2^64 · 默认原生已实测",
        "X-0.1.5 的默认原生 native-x64 后端已实测 loint：按闭区间 [-2^64, +2^64] 执行，"
        "普通 + - * 与一元负号按 2L+1 闭环取模；转换和打印仍检查各自可表示范围。"
        "loint 和 int 是不同类型：可互相比较，但算术要同型；跨型用 loint(...) 或 int(...) 显式转换。",
        syntax=(
            "loint(值)       ← 显式转换；实参须为 int 或 loint",
            "loint 范围：[-2^64, +2^64] = [-18446744073709551616, +18446744073709551616]",
        "默认原生可用：loint 字面量/转换、+ - * / %、一元负号、比较、printif、str(loint)",
        "loint 与 float/floats/double 可相互比较；loint→浮点超出 ±2^32 时报 XRT04",
            "int(loint 表达式)  ← 超出 int 的 ±2^32 时报 XRT04",
            "printif(loint(1) + loint(2))",
        ),
        example=r"""
            #xiflook<>
            wide = loint(18446744073709551616)
            printif(wide - loint(1))
            printif(str(-wide))
            printif(int(loint(4294967296)))
        """,
        notes=(
            "loint 的最大值和最小值都可表示；在这个闭区间内，一元负号对两者都仍合法。",
            "loint 与 int 的 == != < <= > >= 比较已实测；加减乘除及取模两边须同为 loint，混合算术会类型报错。",
            "除零、取模零或缩窄到 int 越界仍会运行期报错停止；普通加减乘溢出不再报 XRT04，而是环回。",
            "printif/str 输出 loint 的最短有符号十进制，范围可超过 64 位有符号整数。",
            "当前 native 的 loint 值与文本缓冲区使用编译产物内 arena，不逐次回收；大量中间值或递归可能耗尽并报 XNAT01。",
        ),
    ),
    _entry(
        "float", "float · 有界单精度浮点", "类型", READY,
        "binary32 · 闭区间 ±2^32 · 默认原生已实测",
        "X-0.1.5 的 float 是 IEEE-754 binary32 有界浮点类型，范围 [-2^32, +2^32]。"
        "默认原生 native-x64 后端直接生成 SSE 指令，不调用宿主浮点库。"
        "float、floats、double 是不同类型：可跨数值类型比较，但算术两边须同型；"
        "int/loint 转 float 超出 ±2^32 会运行期报 XRT04。",
        syntax=(
            "float(1.25)       ← 显式构造；也可用 float(数值表达式)",
            "带小数点/十进制指数的普通字面量默认是 float",
            "同型 + - * / 与一元负号；float / float(0.0) 会运行期报错",
            "int(float(-2.6)) → -2     ← 向零截断",
            "printif(float(1.0) / float(3.0)) → 0.33",
        ),
        example=r"""
            #xiflook<>
            a = float(1.25)
            printif(a * 2.0)
            printif(float(1.0) / float(3.0))
            printif(int(float(-2.6)))
        """,
        notes=(
            "float 的可见数值固定两位小数（四舍五入参照已实测口径），例如 1.065 可显示为 1.07；不是宿主文本。",
            "显式 int(float(表达式)) 或 loint(float(表达式)) 向零截断一次，例如 15.6→15、-2.6→-2。",
            "float 的运算结果越出 ±2^32 或除零会运行期报错，不回绕、不隐式升级为 floats/double。",
            "binary32 的舍入/宽度与 binary64 不同；需要双精度请显式用 floats(...) 或 double(...)。",
        ),
    ),
    _entry(
        "floats", "floats · 有界双精度浮点", "类型", READY,
        "binary64 · 闭区间 ±2^32 · 默认原生已实测",
        "X-0.1.5 的 floats 是 IEEE-754 binary64 有界浮点类型，范围 [-2^32, +2^32]。"
        "它由默认原生 x64 后端直接生成机器码；与 float 一样参与有界算术、比较、"
        "向零截断的整数转换和两位小数输出。floats 与 double 都使用 binary64，"
        "但保留为不同类型标签；同型算术，跨型比较。",
        syntax=(
            "floats(2.25)      ← 显式构造 binary64；也可 floats(数值表达式)",
            "floats(1.065) → 1.06   ← 按 binary64 数值与已实测舍入显示",
            "floats(-1.25) + floats(0.5) → -0.75",
            "floats(4294967296)  ← 闭区间的上端点可表示",
            "loint(floats(-15.6)) → -15   ← 向零截断",
        ),
        example=r"""
            #xiflook<>
            a = floats(2.25)
            printif(a + floats(0.5))
            printif(str(floats(-1.25)))
            printif(loint(floats(-15.6)))
        """,
        notes=(
            "floats 是显式双精度入口；不要与 float（单精度）或旧历史名 dabou（已更名/停用）混用。",
            "binary64 与 binary32 的舍入可能不同，例如 floats(1.065) 显示 1.06，而 float(1.065) 显示 1.07。",
            "普通 + - * / 与一元负号须同型；越界、除零会运行期报错，不自动转换为 double。",
            "str(floats(...)) 得到两位小数的文本；printif(str(数值文本)) 不再额外加引号。",
        ),
    ),
    _entry(
        "double", "double · 标准名双精度浮点", "类型", READY,
        "binary64 · 闭区间 ±2^32 · 默认原生已实测",
        "X-0.1.5 按 Aster 指示把旧关键字 dabou 更名为标准英文 double。"
        "double 是独立的 binary64 有界浮点类型（±2^32），与 floats 同宽度但类型标签不同；"
        "默认原生直接编码，支持同型算术、比较、显式转换和两位小数显示。",
        syntax=(
            "double(3.5)        ← 推荐新标准名；旧 dabou(...) 不再接受",
            "double(-7.0) / double(2.0) → -3.50",
            "double(0.335) → 0.34；double(2.675) → 2.67",
            "int(double(-2.6)) → -2   ← 向零截断",
            "dabou(...)         ← 历史名，已更名/停用，不是别名",
        ),
        example=r"""
            #xiflook<>
            printif(double(0.335))
            printif(double(-7.0) / double(2.0))
            printif(int(double(-2.6)))
        """,
        notes=(
            "double 用于承接标准英文命名；当前保留 floats 作为既有显式入口，但二者是不同类型标签，不是别名。",
            "旧 dabou 只作为历史资料保留，不再注册为关键字或转换函数；使用会报未知调用，不悄悄映射。",
            "double 不改变 float/floats 的有界范围或已实测舍入输出；不表示所有双精度函数/库已实现。",
            "binary64 表示不适用于整数无限精度；越界、除零运行期报错。",
        ),
    ),
    _entry(
        "bool", "bool · 布尔真假", "类型", READY,
        "比较/逻辑结果 · true/false · 默认原生已实测",
        "X-0.1.5 的 bool 有 true/True 与 false/False 两组布尔字面量，仅首字母大小写可选；"
        "比较式和逻辑运算的结果是 bool，可作为 if/elif/ifs/while 条件。"
        "条件只接受布尔结果，整数 0/1 不自动当成真假；布尔不是整数 1/0。",
        syntax=(
            "flag = True；other = false  ← 直接字面量首字母大小写可保留",
            "printif(True) → True；printif(false) → false",
            "printif(1 < 2) → True      ← 计算所得默认首字母大写",
            "printif(str(True)) → \"True\"（双引号属于可见输出）",
            "if flag: ...；while flag: ...  ← 仅接受 bool 条件",
        ),
        example=r"""
            #xiflook<>
            flag = True
            count = 0
            while flag:
                count = count + 1
                if count == 2:
                    flag = False
            printif(flag)
            printif(str(flag))
            printif(count < 3)
        """,
        notes=(
            "只有 true/True、false/False 这四种拼写；tRue 等混合大小写不是合法字面量，普通赋值也不能把整数自动变成 bool。",
            "printif 的直接布尔字面量保留传入的大小写；比较、逻辑结果、存入变量或函数返回后再显示用 True/False。",
            "str(bool) 得到文本 True/False；printif(str(bool)) 显示带双引号的 \"True\"/\"False\"（字面量来源保留大小写）。",
            "支持逻辑运算符 &&/||/! 与 and/or/not；逻辑与比较产生的都是 bool，与位/链接运算符不同。",
        ),
    ),
    _entry(
        "str", "str · 文本与转义", "类型", READY,
        "字符串字面量 · 拼接 · == / !=",
        "str 表示文本。可以用单引号或双引号写单行文本，或用三引号写跨行文本；用 + 拼接两个 str，"
        "或用 str(表达式) 把 int、loint、float、floats、double、bool、str、list 转成文本。"
        "默认原生后端已实测这些转换；数值输出遵循各类型口径，浮点 str 输出固定两位小数。",
        syntax=(
            '"你好"    \'X\'',
            '"""第一行\n第二行"""',
            '"左" + "右"         ← 拼接',
            '"a\\nb"              ← 常用转义',
        ),
        example=r"""
            #xiflook<>
            name = "Aster"
            printif("你好，" + name + "！")
            printif("第一行\n第二行\t完成")
            ifs name == "Aster":
                printif("文本相等")
        """,
        notes=(
            r"可用的转义：\\、\'、\"、\n、\r、\t、\uXXXX。",
            "单/双引号字面量必须在本行闭合；三单/三双引号可跨行，正文换行按 LF 保存，转义规则相同。",
            "str 只支持 + 拼接与 == / != 比较，不支持 - * / % 或大小排序。",
            "str 的整数输出为最短十进制，负数带一个 -；浮点输出固定两位小数，两条路径默认原生均已实测。",
        ),
    ),
    _entry(
        "len", "len · 文本码点数与列表长度", "内建函数", READY,
        "len(str) 码点数 · len(list) 元素数 · 默认原生已实测",
        "len(str) 返回文本的 Unicode 码点数，也就是 Unicode 标量值个数；"
        "len(list) 返回列表当前元素个数（int，范围为 0..len）。"
        "它不数 UTF-8 字节、UTF-16 码元、字素簇或显示宽度；"
        "空串为 0，中文、emoji 和带重音字符各按码点数计。",
        syntax=(
            "len(str表达式) -> int",
            "len(list表达式) -> int",
            r'len("你好")          ← 2，不是 6 个 UTF-8 字节',
            r'len("😀")            ← 1，不是 4 个字节或 2 个 UTF-16 码元',
            "len([1, \"a\"])        ← 2，按当前元素个数",
        ),
        example=r"""
            #xiflook<>
            printif(len("你好"))
            printif(len("A😀中"))
            printif(len("e\u0301"))
        """,
        notes=(
            "len(str) 默认原生与显式 cpp 均已实测；len(list) 默认原生已实测，显式 cpp 对照尚未接通列表。",
            "只接受一个 str 或 list 参数；len()、len(a, b) 报 XV3217，其他类型报 XV3218。",
            "len(list) 与列表本身目前都只是前瞻切片；没有切片、所有权释放或完整容器方法，不能称完整 len 或完整原始库。",
            "按 Unicode 码点数计数，不做规范化、不合并组合字符，也不按字素簇计数。",
        ),
    ),
    _entry(
        "list", "list · 异构列表", "类型", READY,
        "默认原生前瞻切片 · 字面量 · 索引 · append · 打印",
        "list 表示有序的异构动态列表。字面量写作 [值, …]，空列表为 []；"
        "元素可以混合 int、loint、float、floats、double、str 与其他 list。"
        "列表字面量中嵌套已有列表必须写 a.lst，裸 a 只用于普通表达式位置。"
        "元素读取的静态类型是动态值 ANY，可显示、复制或再装入容器，不能直接参与算术。",
        syntax=(
            "a = [1, \"two\", 2.5]",
            "printif(a)              ← [1, \"two\", 2.50]",
            "printif(len(a))          ← 3",
            "printif(a[0]) · printif(a[-1])",
            "a[1] = \"TWO\"",
            "a.append(9)              ← 原地追加，无返回值",
            "outer = [a.lst, \"end\"]   ← 嵌套列表须用 .lst",
        ),
        example=r'''
            a = [1, "two", 2.5]
            printif(a)
            printif(len(a))
            a.append(9)
            a[-1] = 3
            b = a.lst
            outer = [b.lst]
            printif(outer)
            printif(str(a))
        ''',
        notes=(
            "默认 native-x64 已实测；显式 cpp 诊断后端尚未接通 list。",
            "当前实现：字面量、动态显示（字符串带双引号并转义）、按索引读取与赋值（负索引从末尾计）、append、len、str(list) 和 .lst 嵌套标记。",
            "索引越界在运行期报 XNAT05 并以 4 停止；[1] 的越界索引包括 ±2 等。静态非 int 索引报 XV3219。",
            "列表是共享的动态对象，赋值或 .lst 传递别名；append 扩容后旧别名看到新长度。没有引用计数释放，当前 arena 不回收。",
            "这是 X-0.1.5 前瞻的初始切片，不是完整 list：未实现切片、其它容器方法、索引区间检查之外的完整边界、循环自引用保护与完整内存压力验证。",
        ),
    ),
    _entry(
        "variables", "变量与赋值", "类型", READY,
        "首次赋值确定类型 · = / <== / ==> · 箭头指向接收变量",
        "普通变量用 = 赋值；<== 与 ==> 是方向赋值的两种拼写，箭头必须指向接收的普通变量。"
        "第一次赋值会创建变量并固定类型为 int、loint、float、floats、double、bool、str 或 list，"
        "之后再赋另一种类型的值会产生类型诊断；三种赋值写法的类型与作用域规则相同。",
        syntax=(
            "名称 = 表达式",
            "名称 <== 表达式     ← 箭头指向左侧接收变量",
            "表达式 ==> 名称     ← 箭头指向右侧接收变量",
            "counter = counter + 1",
            'items = [1, "two"]   ← 列表也是变量类型；默认原生已实测',
        ),
        example=r"""
            count = 0
            count = count + 1
            label = "count="
            printif(label + str(count))
        """,
        notes=(
            "<== 与 ==> 必须在箭头方向写一个普通变量名，不能把表达式或函数作为接收方；a <== 1+1 与 1+1 ==> a 等价于 a = 1+1。",
            "反向箭头是赋值：1+1 <== a、a ==> 1+1、接收方不是普通变量都会报 XV2001。",
            "a === b 是已确认的恒等比较入口，按普通相等处理并返回 bool，不是 JavaScript 式严格类型检查；见“运算、优先级与比较”。",
            "控制块（ifs/while）里首次创建的局部变量不会泄漏到外层；外层已有变量可在块内更新。",
            "变量名由字母、数字、下划线组成，不以数字开头。",
            "名称不能是语言保留字（如 dif、ifs、while、printif、uibox、int、str 等）。",
        ),
    ),
    _entry(
        "operators", "运算、优先级与比较", "表达式", READY,
        "算术 + - * / % · 比较 == === != < <= > >= · 固定字面量 ^//",
        "Beta 已接入 int/loint 及 float/floats/double 同型算术、str 拼接和条件比较。乘、除、取模先于加、减；"
        "一元负号与括号改变计算顺序。",
        syntax=(
            "+  -  *  /  %",
            "-表达式         ← 一元负号",
            "( 表达式 )       ← 分组",
            "比较：== === != < <= > >=（用于条件）",
        ),
        example=r"""
            #xiflook<>
            printif(2 + 3 * 4)
            printif((2 + 3) * 3)
            printif(16 / 3)
            printif(16 % 3)
            printif(-(2 + 3))
        """,
        notes=(
            "算术只用于同型 int、loint、float、floats 或 double；+ 也可用于两个 str（拼接）。",
            "整数除数为零或取模除数为零、浮点除数为 ±0、浮点结果超出闭区间 ±2^32 都会运行期报错并停止。",
            "比较结果是 bool，可用于 if/ifs、elif、while 条件，也可存入 bool 变量、用 printif 或 str 显示；str 只允许 == 与 !=。",
            "=== 是恒等比较的已确认拼写，本版与 == 共用普通相等语义（不是 JavaScript 严格相等）；可同样用于条件与存入 bool。",
            "布尔字面量支持 true、True、false、False 四种拼写；混写为 TRUE、TrUe 等会报 XV3206。直接 printif(true) 保留源码拼写，变量与计算所得 bool 规范显示为 True/False。",
            "^// 是无参数固定字面量 √2（不是通用开方或按位运算符）：默认取 float/binary32，写 floats(^//) 或 double(^//) 可保留 binary64 精度。",
            "逻辑运算（logical；有头 && || !，无头 and or not）另见“逻辑运算”条目；两套拼写按模式隔离。",
        ),
    ),
    _entry(
        "json.valid", "json.valid · 严格 JSON 语法验证", "通用 JSON", READY,
        "额外内建（不计入 astdio.xh 导出）· str -> bool · 默认原生 x64",
        "json.valid(text) 在递归深度上限内判断一个 str 是否符合 RFC 8259 JSON 文本语法，"
        "返回 bool。它是通用 JSON 能力的原生首片，不是 X 风化接口，也不是 astdio.xh 的导出函数；"
        "它本身不解析成对象树、不提供字段取值、文件读写或网络请求；字符串序列化另见 json.stringify。",
        syntax=(
            'json.valid("{\\"a\\":[1,true,null]}")   ← True',
            'json.valid("[1,2,]")                    ← False',
            'json.valid("{1:2}")                     ← False，对象键必须是字符串',
            'json.valid("\\"\\u4f60\\u597d\\"")        ← True，只验证转义语法，不解码',
        ),
        example=r'''
            good = "{\"name\":\"Aster\",\"items\":[1,2,true,null]}"
            bad = "{\"name\":\"Aster\",}"
            printif(json.valid(good))
            printif(json.valid(bad))
            printif(json.valid("  \"escaped\\n\\u4f60\\u597d\"  "))
        ''',
        notes=(
            "默认原生 native-x64 直接实现严格递归下降语法验证；显式 cpp 诊断后端暂未接通 json.valid。",
            "接受实现深度上限内的 RFC JSON 文本，只允许外围 RFC 空白（空格、tab、LF、CR）；拒绝尾逗号、注释、单引号、NaN/Infinity、前导零、非法转义及裸控制字符。",
            "字符串中的 \\uXXXX 只验证四位十六进制转义语法，不解码、也不检查高/低代理是否配对；例如 \\uD800 与 \\uDC00 单独转义均可得到 True。原始输入 str 仍须是严格 UTF-8。",
            "递归深度上限为 1024：每个值按所在容器深度检查，深度达到 1024 的值返回 False（因此含标量的 1023 层数组为 True、1024 层为 False；1024 层空数组为 True）。这是有意的资源边界，不承诺无限嵌套；超限不会导致原生栈溢出。",
            "json.valid 是额外的原生通用 JSON 入口，不占 astdio.xh 的 17 项导出；它不是完整标准库，更不表示完整 JSON 已导入或三语言协作独立化完成。",
        ),
    ),
    _entry(
        "json.stringify", "json.stringify · JSON 字符串字面量序列化", "通用 JSON", READY,
        "额外内建（不计入 astdio.xh 导出）· str -> str · 默认原生 x64",
        "json.stringify(text) 把 X str 编码为一个带外围双引号的 RFC 8259 JSON 字符串字面量，"
        "返回新的 str。它是通用 JSON 的字符串序列化首片，不是 X 风化接口，也不是 astdio.xh 的导出函数；"
        "只序列化 str，不把 int/list 等值自动转成 JSON，不解析文本、对象树或文件。",
        syntax=(
            'json.stringify("Aster")             ← 得到带双引号的 "Aster"',
            'json.stringify("a\\"b\\n中")         ← 引号、反斜杠、控制字节被转义',
            'json.valid(json.stringify("x\\t中")) ← True，输出可回送语法验证',
        ),
        example=r'''
            original = "Aster\t\"X\"\n中文"
            encoded = json.stringify(original)
            printif(encoded)
            printif(json.valid(encoded))
            printif(json.stringify(""))
        ''',
        notes=(
            "默认原生 native-x64 以自有 x64 机器码扫描两遍并写入产物 arena；不调用 Python、GCC、C 库或宿主 JSON 库。显式 cpp 诊断后端暂未接通 json.stringify。",
            "接口只接受一个 str 并返回 str。输出总由双引号包围；双引号与反斜杠写作 \\\" 与 \\\\，退格/换页/换行/回车/制表写作 \\b \\f \\n \\r \\t，其余 U+0000–U+001F 写作小写 \\u00xx；斜杠 / 不转义。",
            "严格合法的 UTF-8 非 ASCII 字符按原字节复制，不强制 ASCII；U+007F、U+2028、U+2029 也保持原字符。输入 str 不被修改，结果总是新的 str；这是字符串字面量序列化，不是把任意 X 值转成 JSON 的通用编码器。",
            "输出较大时由固定原生 arena 实际容量限制；无法分配时按 XNAT01 输出错误并以 4 停止。没有 pretty-print、解析树、字段访问、对象/数组/list 序列化或 JSON 文件 I/O。",
            "json.stringify 与 json.valid 都是额外原生通用 JSON 入口，不占 astdio.xh 的 17 项导出；它们不是完整 JSON 导入，更不表示完整标准库或三语言协作独立化完成。",
        ),
    ),
    _entry(
        "json.decode_string", "json.decode_string · JSON 字符串字面量解码", "通用 JSON", READY,
        "额外内建（不计入 astdio.xh 导出）· str -> str · 默认原生 x64",
        "json.decode_string(text) 把恰好一个 RFC 8259 JSON 字符串字面量解码为新的 X str；"
        "可有一个字符串外围的 JSON 空白。它是通用 JSON 解析的字符串词法首片，"
        "不是 X 风化接口，也不是 astdio.xh 导出；尚未提供对象、数组、数字等完整解析。",
        syntax=(
            'json.decode_string("\\"hello\\"")            ← hello',
            'json.decode_string(" \\"a\\\\n\\\\u4e2d\\" ") ← 实际换行与“中”',
            'json.decode_string("\\"\\\\uD83D\\\\uDE00\\"") ← 😀（代理对合成 UTF-8）',
        ),
        example=r'''
            encoded = "\"Aster\\t\\u4e2d\\uD83D\\uDE00\""
            decoded = json.decode_string(encoded)
            printif(decoded)
            printif(len(decoded))
            printif(json.stringify(decoded))
        ''',
        notes=(
            "默认原生 native-x64 直接扫描输入字节并在自有 arena 分配结果，不调用 Python、GCC、C 库或宿主 JSON 库；显式 cpp 诊断后端暂未接通。",
            "接受恰好一个 JSON 字符串并由可选外围空白（空格、tab、LF、CR）包围；普通 UTF-8 字节原样复制，反转义双引号、反斜杠、斜杠、退格、换页、换行、回车、制表。\\uXXXX 按 Unicode 标量编码为 UTF-8；高代理必须紧跟低代理 \\uXXXX 并合并为同一个码点，孤立或错配代理一律拒绝。\\u0000 可产生含 NUL 的长度计数 str。",
            "非法转义、裸控制字节（小于 U+0020）、未闭合字符串、尾随其他文本或非法代理，都会在运行期写固定错误 `runtime error XNAT07: invalid JSON string literal` 并以 4 停止，不返回部分结果。有效输入的结果字节数不超过原输入，失败路径不回收已分配 arena。",
            "这是字符串字面量解码，不是完整 JSON 解析器：不接受裸数字/true/false/null，也不产生对象、数组、字段访问、文件 I/O 或序列化结构；序列化见 json.stringify，语法验证见 json.valid。json.valid 对 \\uXXXX 只查四位十六进制语法，decode_string 还检查代理配对，因此两处接受口径有意不同。",
            "json.decode_string 是额外原生通用 JSON 入口，不占 astdio.xh 的 17 项导出；不表示完整 JSON 已导入、完整标准库或三语言协作独立化完成。",
        ),
    ),
    _entry(
        "logical", "逻辑运算 · && || ! / and or not", "表达式", READY,
        "bool 操作数 · 短路求值 · 有头 C 风 / 无头 Python 风",
        "逻辑运算只接受 bool 操作数，结果也是 bool。有头模式使用 &&、||、!；"
        "无头模式使用 and、or、not。两种拼写不能在同一程序混用，误用会报 XV2030。"
        "&& 与 and 只在左值为 True 时求值右侧，|| 与 or 只在左值为 False 时求值右侧。",
        syntax=(
            "## 有头模式：C 风",
            "a && b     ## 逻辑与，左真才求右",
            "a || b     ## 逻辑或，左假才求右",
            "!a         ## 逻辑非（一元，高于比较）",
            "## 无头模式：Python 风",
            "a and b",
            "a or b",
            "not a      ## 低于比较：not a == b 等价于 not (a == b)",
        ),
        example=r"""
            #xiflook<>
            a = 3
            b = 4
            printif(a < b && !(a == b))
            printif(a == b || b > 0)
        """,
        notes=(
            "优先级：有头 ! 高于比较与算术一元（!a == b 解析为 (!a) == b）；&& 高于 ||。"
            "无头 not 低于比较（not a == b 解析为 not (a == b)）；and 高于 or。",
            "两侧操作数都必须是 bool，即使短路不会执行右侧，右侧的类型也会静态检查；"
            "短路跳过的右支不会求值、不会引发运行期错误，也不会多消耗 scunif/ifinput 的输入。",
            "默认原生 native-x64 与显式 cpp 均已实测 bool 结果、短路、嵌套与两套模式的优先级；"
            "不存在按位 &、| 或把数字自动当真假的隐式转换。单独 & 与 =&= 是另一条已登记的"
            "两操作数链接语句（见 link），不是逻辑与或按位与。",
            "这是语言级表达式与关键字，不是 astdio.xh 导出函数；"
            "审计工具在 extra_definitions 中记录它们，不计入 astdio 的 17 项导出。",
        ),
    ),
    _entry(
        "link", "链接语句 · & / =&=", "表达式", READY,
        "两操作数 · 顺序输出可打印值 · 全角逗号分隔",
        "Aster 已确认 & 与 =&= 是同一个链接算子的两种拼写。当前实现两个已确认的边界："
        "独立的二操作数语句，依次输出左、右可打印值，中间用全角逗号「，」分隔，本版在行末补 LF。",
        syntax=(
            "左操作数 & 右操作数",
            "左操作数 =&= 右操作数",
            "## 两种拼写等价；可写数字、bool、str、loint、浮点和 list 操作数",
        ),
        example=r"""
            #xiflook<>
            1 & 2
            3 =&= 4
            true & false
        """,
        notes=(
            "例：1 & 2 输出 1，2；true & false 按字面拼写输出 true，false；"
            "动态 bool 与 printif 一样显示 True/False。",
            "当前只接受顶层独立语句；链接结果不能存储、作为实参或条件、嵌套、加括号或继续串第三个操作数，"
            "这些未定写法报 XV2031（ruturn 型 dif 体内按副作用限制报 XV3403）。",
            "操作数的可打印性/读值协议与 printif 相同；& 不是按位与，也不是逻辑 &&；=&= 不是 = 加 &。",
            "默认原生 native-x64 与显式 cpp 均已实测；这是语言级语句，不是 astdio.xh 导出函数，"
            "审计按 extra_definitions 记录。末尾 LF 是本版语句行式输出的工程约定，未冻结为通用链式分隔契约。",
        ),
    ),
    _entry(
        "ifs", "if / ifs · 条件分支", "流程控制", READY,
        "if…elif…else · ifs…ifs…else · 分支用缩进",
        "X-0.1.3 的两条条件链：if 开头用 elif 连续判断；ifs 开头时，后续分支仍写 ifs。"
        "两者都可以用 else 收尾或省略 else。条件接受一个 bool 值：比较表达式、true/True/false/False 字面量或 bool 变量（比较可加括号分组）。",
        syntax=(
            "if 条件:",
            "    语句",
            "elif 另一条件:",
            "    语句",
            "else:",
            "    语句",
            "## ifs 链的延续也写 ifs，不写 elif",
            "ifs 条件:",
            "    语句",
            "ifs 另一条件:",
            "    语句",
            "else:",
            "    语句",
        ),
        example=r"""
            #xiflook<>
            score = 8
            if score > 10:
                printif("high")
            elif score >= 5:
                printif("pass")
            else:
                printif("retry")
            ifs score < 5:
                printif("low")
            ifs score == 8:
                printif("eight")
            else:
                printif("other")
        """,
        notes=(
            "条件需得到 bool：可用 ==、!=、<、<=、> 或 >= 的比较、true/True/false/False 字面量、bool 变量或逻辑运算（见 logical 条目）；不接受直接写 ifs 1。",
            "if…elif…elif…else 可继续追加 elif；ifs 链用 ifs…ifs…else。ifs 后直接写 elif 会报 XV2021。",
            "else 必须对应同一缩进层的 if 或 ifs；不同链之间靠缩进与关键字区分。",
            "默认原生已实测 int、loint、float、floats、double 的比较（含数值类型间混合比较）、str 的 == 和 !=，以及比较结果赋给变量后作为 if/while 条件。",
            "分支内语句比 if/ifs 多缩进一级；缩进不一致会产生编译诊断。",
        ),
    ),
    _entry(
        "while", "while · 当型循环", "流程控制", READY,
        "先判断条件 · 循环体缩进 · 手动更新变量",
        "while 在条件为真时反复执行缩进块。break 提前离开最内层循环，"
        "continue 跳过本轮剩余语句并回到条件判断；循环变量通常需要在循环体内手动更新。",
        syntax=(
            "while 条件:",
            "    语句",
            "    更新循环变量",
        ),
        example=r"""
            #xiflook<>
            i = 0
            total = 0
            while i < 5:
                total = total + i
                i = i + 1
            printif(total)
        """,
        notes=(
            "条件与 ifs 相同：接受比较表达式、true/True/false/False 字面量、bool 变量及逻辑运算（有头 && || !，无头 and or not）。",
            "循环体内更新 int 时同样按 [-2^32, +2^32] 检查；不要把循环计数推到范围之外。",
            "while 属于当前可用功能；闭区间 for 循环和 break/continue 也已接通默认原生与显式 cpp。",
        ),
    ),
    _entry(
        "for", "for · 闭区间计数循环", "流程控制", READY,
        "0..max 闭区间上限 · 自动步进 1 · 默认原生与显式 cpp 已实测",
        "for i in max: 让整数 i 从 0 开始，每轮执行循环体后自动加 1，覆盖 0 到 max 的闭区间；"
        "max 小于 0 时跳过。i 是当前作用域的有界 int，也可以复用已有 int 变量。"
        "break 立即结束最内层循环，continue 跳过本轮剩余语句再进入下一轮检查或步进。",
        syntax=(
            "for i in 最大值:",
            "    循环体  ## i 从 0 开始，每轮结束自动加 1，直到包含 max",
            "    ifs i == 2:",
            "        continue  ## 跳过本轮剩余语句",
            "    ifs i == 4:",
            "        break     ## 立即结束最内层循环",
        ),
        example=r"""
            #xiflook<>
            total = 0
            for i in 4:
                total = total + i
                printif(i)
            printif(total)
        """,
        notes=(
            "当前接通的是 `for i in <int表达式>:` 的向上计数、步长 1、闭区间 0..max；"
            "不是通用 C 式 for，也不支持范围区间、步长参数、反向循环或 +=。",
            "上限表达式只求值一次；max<0 时直接跳过且 i 保持原值（新建时从 0 开始）。"
            "达到 max 后正常步进到 max+1；若 max 已是 int 上限，自动步进把 int 上限保留为停止值，不回绕成负数继续循环。",
            "循环体内给 i 赋值超过 max 会立即结束循环且不再自动加 1；正常步进仍加 1。"
            "break/continue 只作用于最内层 for/while。",
            "for 可在顶层与值返回函数体中使用；函数要保证返回，循环之外仍须有可达的 ruturn。"
            "这是 X-0.1.5 的前瞻 for 切片，不代表 X-0.1.5 的全部定义已经实现。",
        ),
    ),
    _entry(
        "break", "break · 结束最内层循环", "流程控制", READY,
        "循环语句 · 立即退出当前最内层 for / while · 默认原生已实测",
        "break 只能单独作为循环体内的一条语句使用：立即结束最内层的 for 或 while，"
        "跳过该循环剩余的本轮与后续轮次。它不结束外层循环，也不是函数返回。",
        syntax=(
            "for i in 5:",
            "    if i == 3:",
            "        break",
            "## 循环外写 break 会产生编译错误",
        ),
        example=r"""
            #xiflook<>
            for i in 5:
                if i == 3:
                    break
                printif(i)
        """,
        notes=(
            "X-0.1.5：break 立即结束最内层 for/while；嵌套时只退出所在的内层循环。",
            "只能在循环内使用；不带返回值，也不是条件或一般表达式，不能写成变量赋值。",
            "Studio 前台运行的 Alt+C 取消是工作台快捷键，不是源码里的 break；独立 exe 不由此获得 Alt+C。",
            "闭区间 for 正常结束后 i 留在上限加一的停止值；执行 break 时则不补这一自动步进。",
        ),
    ),
    _entry(
        "continue", "continue · 进入下一轮循环", "流程控制", READY,
        "循环语句 · 跳过本轮剩余语句 · for 仍正常步进",
        "continue 结束最内层 for 或 while 的当前一轮，跳过后面的循环体语句，"
        "再按该循环的正常规则进入下一轮：while 回到条件判断，for 自动加一后检查范围。",
        syntax=(
            "while i < 5:",
            "    i = i + 1",
            "    if i == 2:",
            "        continue",
            "    printif(i)  ## 只在 i 不是 2 时执行",
        ),
        example=r"""
            i = 0
            while i < 5:
                i = i + 1
                if i == 2:
                    continue
                printif(i)
        """,
        notes=(
            "X-0.1.5：continue 跳过本轮剩余语句；for/while 都支持，只作用于最内层循环。",
            "对 for，continue 之后仍正常自动加一；若循环体内已把 i 改到超过 max，则按既有规则停止。",
            "只能在循环内使用；不结束循环、不返回值，循环外写会产生编译错误。",
            "默认原生与显式 cpp 均已实测；与 break、Studio Alt+C 是不同机制。",
        ),
    ),
    _entry(
        "^//", "^// · 固定根号 2 字面量", "表达式", READY,
        "X-0.1.5 · 无参数数值字面量 · 默认 float（binary32）",
        "X 用记号 ^// 直接表示根号 2 的固定数值，约 1.41421356237。"
        "它是无需参数的内置数值字面量，默认类型跟随 float（binary32），"
        "可直接赋给 float、参与同型算术或交给 printif；需要 binary64 时显式转换。",
        syntax=(
            "x = ^//            ## 默认 float（binary32）",
            "printif(^//)       ## 显示 1.41",
            "floats(^//)         ## binary64 版本",
            "double(^//)         ## 同为 binary64 的显式入口",
        ),
        example=r"""
            #xiflook<>
            x = ^//
            printif(^//)
            printif(x + x)
            printif(floats(^//))
        """,
        notes=(
            "^// 是 Aster 定义的固定数值字面量，不是通用开方运算符，不能换成 ^2、//、sqrt2 等拼写。",
            "默认类型为 float，即 IEEE-754 binary32；显示、有界算术和显式转换沿用现有浮点规则。",
            "需要 binary64 时写 floats(^//) 或 double(^//)；floats 与 double 是不同类型标签。",
            "默认原生与显式 cpp 均已实测；它是核心字面量，不占 astdio.xh 的 17 项导出。",
        ),
    ),
    _entry(
        "dif", "dif · 定义函数", "函数", READY,
        "X 定义函数 · 固定求和体 / ruturn 值返回体 / 无值函数 / 参数重载",
        "dif 是 X 语言的定义函数，不是“有界求和函数”这一独立函数名。"
        "本片接入两种形状：旧的 dif 名称（int/int……）： 后跟单行求和体 名称=a+b+……；"
        "以及 Python 风命名参数、可选返回类型的 ruturn 值返回体，例如 dif 名称(a: int, b: int) -> int:。"
        "无返回注解时从带值 ruturn 推断返回类型；只有裸 ruturn 或自然落尾的函数是无值函数（unit）。"
        "值返回型支持带类型注解的局部变量、两种条件链、while、调用已有函数与直接递归；"
        "同名 dif 可按实参个数与精确参数类型重载。"
        "默认原生已实测 int/loint/float/floats/double/str 参数与返回类型；"
        "浮点参数、局部、算术、比较和 ruturn 都由自有 native-x64 后端直接生成，不借用宿主编译器。",
        syntax=(
            "## 旧式：变参求和",
            "dif add（int/int……）：",
            "    add=a+b+……",
            "printif(add(1, 2, 3))",
            "## 新式：Python 风类型注解 + 显式 ruturn",
            "dif sumto(n: int) -> int:",
            "    ifs n == 0:",
            "        ruturn 0",
            "    ruturn n + sumto(n - 1)",
        ),
        example=r"""
            #xiflook<>
            dif sumto(n: int) -> int:
                ifs n == 0:
                    ruturn 0
                ruturn n + sumto(n - 1)
            printif(sumto(4))
        """,
        notes=(
            "函数定义只能放在顶层；必须先定义后调用。函数名不能与保留字/内建重名。",
            "旧求和体：至少 2 个 int 实参（含 a、b），不另设个数上限；逐步普通加法按 X-0.1.5 的 int 闭环取模，返回 int。",
            "求和的每一步普通加法都按 X-0.1.5 int 闭环取模；继续累加后续实参，不再因中间超出 ±2^32 而报错。",
            "新值返回体的语言定义支持 1～32 个 Python 风命名参数及 int/loint/float/floats/double/str 返回类型；"
            "默认原生后端当前已实证 int/loint/float/floats/double/str 参数及返回；浮点隐式转换须遵守赋值/返回/调用目标类型检查。"
            "每条路径必须以 ruturn 结束。",
            "值返回体可声明局部变量、使用 if/ifs 条件链与 while、调用此前定义的函数或直接递归；递归必须有可达的终止分支。",
            "无返回注解时，全体带值 ruturn 推断并统一为一种返回类型；仅裸 ruturn 或自然落尾的无值函数推断为 unit，unit 调用只能独立成句。"
            "无注解函数不能混用裸 ruturn 与带值 ruturn；详见独立 ruturn 条目。",
            "同名 dif 按实参个数与精确参数类型重载，不按返回类型区分，不隐式转换；默认原生与显式 cpp 均已实测。",
            "这不等同于完整 dif：有值函数体内暂不能 printif / uibox；没有默认参数、前向调用、互递归或闭包等后续扩展。",
        ),
    ),
    _entry(
        "ruturn", "ruturn · 返回或提前结束函数", "函数", READY,
        "统一返回关键字 · 带值返回 / 无值函数裸 ruturn · 默认原生已实测",
        "ruturn 是 X 唯一的函数返回关键字：ruturn 表达式立即结束当前函数并把该值返回给调用处；"
        "无值函数可用裸 ruturn 提前结束，不产生返回值。return 与旧例笔误 rututn 都不是当前关键字。",
        syntax=(
            "dif 名称(...) -> 类型:",
            "    ruturn 表达式      ← 立即结束并返回该值",
            "ruturn                ← 仅无值函数：提前结束，不产生返回值",
            "printif(名称(...))    ← 有值调用可以进入表达式",
            "名称(...)             ← 无值调用只能独立成句",
        ),
        example=r"""
            #xiflook<>
            dif twice(n: int) -> int:
                ruturn n + n
            dif note(n: int):
                if n < 0:
                    printif("negative")
                    ruturn
                printif("nonnegative")
            printif(twice(7))
            note(-1)
            note(2)
        """,
        notes=(
            "唯一关键字拼写是 ruturn；return、rututn 不是当前合法语句，会报 XV2001。",
            "带值 ruturn 须与声明返回类型匹配；也可以省略返回注解，由所有带值 ruturn 推断为同一类型。"
            "有值函数每条路径都必须 ruturn 一个值，否则报 XV3401；无注解时不得混用裸 ruturn 与带值 ruturn（XV3409），"
            "带值返回也不能混用不同类型（XV3402）。",
            "无值函数当前由“只有裸 ruturn”或“自然执行到函数末尾”推断为 unit；不写返回注解。"
            "显式 -> void 目前不在支持的返回注解中，会报 XV3104。",
            "unit 没有可存储的值：无值函数调用只能作为独立语句；赋给变量、传给 printif、嵌入表达式或由有值函数调用都会报 XV3215/XV3403 等诊断。",
            "裸 ruturn 提前结束整个无值函数，不只是 if/循环；不能写在顶层或 dif 函数体外（XV3400）。"
            "有值函数体当前是纯计算，不能在其中执行 printif、uibox 或链接输出。",
        ),
    ),
    _entry(
        "printif", "printif · 控制台输出", "输入输出", READY,
        "默认原生已实测数值、str、bool 与 list · 自动换行 LF · 立即刷新",
        "printif(表达式) 把值写到控制台并追加一个换行 LF（0x0A），随后刷新输出。"
        "默认原生已实测 int、loint、float、floats、double、str、bool 与 list；浮点按两位小数输出，负数带前导负号。"
        "bool 直接字面量按源码拼写输出，变量/比较结果统一输出 True 或 False；str(str) 动态显示带双引号并转义。"
        "list 按 [元素, …] 显示；其中的 str 带双引号并转义。"
        "Beta 的控制台程序使用 printif；同一程序不能再调用 uibox。",
        syntax=(
            "printif(数值、str、bool、list 表达式)   ← 默认原生已实测",
            "printif(\"hello\")",
            "printif(1 + 2)",
            "printif(float(3.5))   ← 默认原生输出 3.50",
            "printif([1, \"two\", 2.5])   ← 默认原生输出 [1, \"two\", 2.50]",
        ),
        example=r"""
            #xiflook<>
            printif("X v0.1.1 Beta")
            printif(1 + 2 * 3)
            printif("sum=" + str(4 + 5))
            printif([1, "two", 2.5])
        """,
        notes=(
            "只能传一个实参。默认原生当前接受已接通的 int、loint、float、floats、double、str、bool 或 list；列表元素读取的静态类型是动态值 ANY，可直接显示，但不参与直接算术。",
            "默认原生 int 与 loint 输出最短十进制；float/floats/double 固定两位小数，精确舍入与显式 cpp 对照一致。",
            "每条 printif 固定追加 LF；Windows 上也按 LF 输出，不转换 CRLF。",
            "自动刷新意味着报错前已经输出的行不会因崩溃而全部丢失。",
            "默认 native-x64 后端的 printif 由自有机器码经 Win32 输出系统调用落地；显式 cpp 诊断后端仍用 C++/CRT。目前是原生后端首片，不等于完整自有标准库完成。",
        ),
    ),
    _entry(
        "str-call", "str(数值、文本、布尔或列表) · 转文本", "内建", READY,
        "默认原生已实测 str(int/loint/float/floats/double/str/bool/list) · 浮点固定两位小数",
        "str(表达式) 把数值转成文本。默认原生已实测 str(int/loint)：返回最短有符号十进制；"
        "float/floats/double 的转换默认原生也已实测，输出固定两位小数。"
        "str(list) 得到与 printif(list) 相同的文本，不额外加一层引号；"
        "str(str) 得到带外层双引号并转义反斜线、双引号、LF、CR、TAB 的文本；"
        "str(bool) 直接字面量保留源码拼写，变量或比较所得 bool 统一为 \"True\" 或 \"False\"。"
        "动态读取的字符串元素（静态类型 ANY）经 str(…) 转换后还会带引号并转义。"
        "结果可和其他 str 用 + 拼接后交给 printif 或 uibox。",
        syntax=(
            "str(数值表达式)   ← 默认原生已实测 int/loint/float/floats/double",
            "str(布尔或文本表达式) ← 默认原生已实测，如 str(1 < 2) 输出 \"True\"、str(\"a\") 输出 \"a\"",
            "str(list表达式)   ← 默认原生已实测，例如 [1, \"a\"] 输出 [1, \"a\"]",
            "str(动态元素表达式) ← 字符串元素会显示带引号的转义形式",
            "printif(\"answer=\" + str(1 + 2))",
            "str(double(2.5))   ← 默认原生输出 2.50",
        ),
        example=r"""
            #xiflook<>
            count = 3
            printif("count=" + str(count))
            printif("neg=" + str(-16))
        """,
        notes=(
            "只接受恰好一个已接通的数值、str、bool、list 或动态元素表达式；str() 或多实参仍产生类型诊断。",
            "动态读取的输入字符串交给 str(…) 时按字符串转义显示，而不是返回原字符串。",
            "默认原生 int/loint 结果没有多余符号、前导零或空格，负数带一个 -。"
            "浮点结果固定两位小数；-0.004 到 -0.0 输出 0.00，按精确值在半个百分单位处向下舍入。",
            "str 同时是类型名；变量/函数不能覆盖它。",
        ),
    ),
    _entry(
        "uibox", "uibox · 原生 Windows 窗口", "原生界面", READY,
        "DSH 原型内建 · MessageBoxW · 与控制台模式二选一",
        "uibox(标题, 正文) 是 Beta 原型内建：由编译出的原生 Windows GUI 程序显示真实 MessageBoxW 对话框。"
        "它是 DSH 原型接口，不是 Aster 已审定的标准库函数；但确实可以编译运行。",
        syntax=(
            "uibox(标题表达式, 正文表达式)   ← 两个都须为 str",
            "uibox(\"问候\", \"你好，Aster！\")",
        ),
        example=r"""
            #xiflook<>
            title = "X v0.1.1 Beta"
            message = "你好，Aster！\n这个窗口由 X 源程序编译并运行。"
            uibox(title, message)
        """,
        notes=(
            "必须恰好两个 str 实参；包含 uibox 的程序编译为 Windows GUI 子系统。",
            "uibox 与 printif 不能出现在同一源程序（诊断 XV3320）；控制台演示请看 Hello X 示例。",
            "在 X Studio 按 F5 会生成 exe、启动原生窗口并等待它关闭；关闭窗口后进程退出。",
            "目前仅 Windows x64；没有按钮、输入框、布局等通用 GUI 控件，也不是完整 GUI 框架。",
        ),
    ),
    _entry(
        "limits", "常见边界与错误提示", "排错", READY,
        "范围 / 缩进 / 类型 / 模式 / 诊断",
        "编写 Beta 程序时，这些边界最常遇到。出现诊断时，先看问题面板里的位置与错误码。",
        notes=(
            "int 常量写超范围：编译诊断 XV3101，并提示改用 loint；loint 与浮点均已接通默认原生。",
            "原生数值运行时越界或除零：非零退出（原生实测为4），stderr 有 runtime error；先写出的 stdout 保留。",
            "整数除零/取模零或浮点除以 ±0：明确的运行期错误并停止，不产生宿主异常文本冒充结果。",
            "缩进必须用空格；控制块后的首条语句必须缩进，同一块缩进一致。",
            "if/if s 分支必须带比较条件；不满足时不是“假”，而是诊断。字符串不能做大小排序。",
            "同时出现 printif 与 uibox 会被拒绝；只调用 uibox 才是 GUI 子系统。",
            "模式：用 #xiflook<...> 头即有头，都不用即无头；X-0.1.3 起 C 头 #include 不能再编译 X，空 X 头默认 astdio.xh。",
            "有些保留字仍在定义/路线图中；X Studio 不会把未实现表面静默翻译成宿主语义。",
        ),
    ),
    _entry(
        "commands", "工作台命令：/? 与 help", "工作台", READY,
        "在「命令」栏输入 · Enter 调出本字典",
        "看到这份字典的两种命令写法。它们都是 X Studio 界面的命令，不是 X 源程序语句。",
        syntax=(
            "命令栏  ›  /?    Enter",
            "命令栏  ›  help  Enter",
        ),
        notes=(
            "两个命令等价：调出（或提起）这份可搜索的 X 语言字典；命令不区分大小写，首尾空白会忽略。",
            "字典是独立窗口：左边浏览条目，顶部搜索函数、关键字或中文说明，右侧看语法、示例与边界。",
            "关闭字典用 Esc 或右上角 ×；回到 X Studio 后命令栏仍可再次输入。",
            "X 控制台程序在 X Studio 中前台运行时，可按 Alt+C 取消：终止整棵进程树并保留已显示输出。独立 exe 不带此快捷键。",
            "其他文本会显示“未知命令”提示，不会当 X 代码执行，也不会覆盖已有编译结果。",
        ),
    ),
    _entry(
        "scunif", "scunif · 读取一行标准输入", "输入输出", READY,
        "默认原生已实测 · 等价 ifinput · 无参 · 返回 str",
        "scunif() 从标准输入读取一行并返回 str，与 ifinput() 等价，二者都不接受实参。"
        "以 LF 或 EOF 结束；CRLF 去掉 CR 和 LF，单独 LF 只去 LF；末行无 LF 也完整返回，EOF 且尚无字节时返回空串。"
        "非法 UTF-8 或 I/O 错误以运行期错误终止；没有额外的固定行长上限，仅受运行时内存限制。"
        "默认 native-x64 用自有机器码调用 Win32 ReadFile，并以 Win32 严格校验 UTF-8；显式 cpp 诊断后端用宿主 iostream 对照。",
        syntax=(
            'name = scunif()          ← 读取一行，去掉行尾换行',
            'printif("hello " + name)',
            'scunif(1)                 ← 错：不接受实参',
        ),
        example=r"""
            #xiflook<>
            name = scunif()
            printif("hello " + name)
        """,
        notes=(
            "与 ifinput() 是同一个输入动作的两个名字；LF 或 CRLF 是行尾，EOF 前单独一个 CR 属于内容而保留。",
            "原生缓冲按需扩容，没有额外固定行长上限；仅受运行时内存（当前 native arena 32 MiB、其他分配也共用）限制，内存不足报 XNAT01 并以 4 停止。",
            "原生结果按严格 UTF-8 校验，非法序列报 XNAT04；读取失败报 XNAT03；两者都以 4 终止且不返回残缺行。显式 cpp 对照后端不承诺相同诊断。",
            "输入在控制台示例中可能等待用户键入；前台运行按 Enter 提交一行。读取一整行文本，不是 scanf 格式解析系统。",
        ),
    ),
    _entry(
        "ifinput", "ifinput · 读取一行标准输入（别名）", "输入输出", READY,
        "默认原生已实测 · 等价 scunif · 无参 · 返回 str",
        "ifinput() 从标准输入读取一行并返回 str，与 scunif() 等价，二者都不接受实参。"
        "以 LF 或 EOF 结束；CRLF 去掉 CR 和 LF，单独 LF 只去 LF；末行无 LF 也完整返回，EOF 且尚无字节时返回空串。"
        "非法 UTF-8 或 I/O 错误以运行期错误终止；没有额外的固定行长上限，仅受运行时内存限制。"
        "默认原生与显式 cpp 诊断后端均已用真实管道输入实测。",
        syntax=(
            'answer = ifinput()        ← 读取一行，去掉行尾换行',
            'printif(answer)',
            'ifinput(1)                ← 错：不接受实参',
        ),
        example=r"""
            #xiflook<>
            answer = ifinput()
            printif(answer)
        """,
        notes=(
            "与 scunif() 完全同义；选择其中一个名字即可，不需要同时调用两者。",
            "每次调用读取下一行；EOF 且无新字节时返回空串，不能用返回值区分空行和 EOF。",
            "原生缓冲按需扩容，没有额外固定行长上限；仅受运行时内存（当前 native arena 32 MiB、其他分配也共用）限制，内存不足报 XNAT01 并以 4 停止。",
            "原生严格校验 UTF-8：非法序列报 XNAT04，读取失败报 XNAT03；两者都 exit 4，不返回部分结果。EOF 前单独一个 CR 作为内容保留。",
        ),
    ),
    _entry(
        "planned", "已定义但本版尚未实现 · 速览", "边界", REFERENCE,
        "定义稿有登记 ≠ 默认原生可用 ≠ 完整原始库",
        "Aster 正在逐项给出 X 的完整定义。默认原生 native-x64 已实测：int、loint、float、floats、double、str、"
        "dif、printif、scunif/ifinput、if…elif…else、ifs…ifs…else、while、for、len、list、逻辑运算等初始子集。"
        "仍缺 andifs、afts 等；不能只因部分函数接通就称原始库已经完整实装。",
        syntax=(
        "默认原生已实测：int · loint · float · floats · double · str · dif · printif · scunif/ifinput · if/elif/else · ifs/else · while · for",
            "X-0.1.5 前瞻切片已实测：len(str) 按 Unicode 码点数返回 int；len(list) 返回元素个数",
            "X-0.1.5 前瞻切片已实测：for 闭区间循环、break、continue",
            "X-0.1.5 前瞻切片已实测：list 字面量、索引/赋值、append、str/list 显示",
            "已实现：逻辑运算（有头 && || !；无头 and or not），bool 操作数、短路求值",
            "已实现：两操作数链接语句 & / =&=，按 printif 格式输出可打印值，以全角逗号分隔",
            "未实现：切片、所有权释放、循环自引用保护及完整容器生态",
            "已实现：布尔字面量 true/True/false/False、比较结果存为 bool、bool 条件/显示、str(bool)、str(str)（默认原生与显式 cpp）",
            "未实现：andifs · ifos / rootos / rtos · afts",
        ),
        notes=(
            "loint 与 float/floats/double 均已接通默认原生与 X Studio；浮点同型算术、比较、转换、格式化及运行期越界已实测；"
            "「定义已登记」不等于「默认原生可用」，更不等于原始库完整。",
            "无头模式的基础编译已接通（无 C/X 头即无头）；ifos 等无头专属语法仍未实现。",
            "scunif / ifinput、for、len(str) 已接通默认原生与显式 cpp；list 与 len(list) 只接通默认原生，显式 cpp 仍未支持 list。",
            "list 的嵌套字面量必须写清单别名 a.lst；元素读取是动态值，可显示/复制/再装入容器，但不能直接当 int 做算术。",
            "list 目前是初始切片；自引用环/大量内存压力/完整回收语义尚未实现或实测，不能称完整原始库或 X-0.1.5 已完成。",
            "uibox 是 DSH 原型内建，不是定稿标准库；astdio.xh 现在是实验性基本库混合首片，公开 scunif/ifinput 与 str 的六种数值/文本重载已迁到源码包装，bool/any/list 的 str 及其余仍有编译器/后界面。",
            "要确认一个词是否可用，先在本字典顶部搜索；条目右上会标明「本版已实现」或「定义已登记 · 本版尚未实现」。",
            "实际可用性审计见 tools/audit_astdio.py：前端接受、默认原生实跑与显式 cpp 对照分开记录。",
            "^// 已接通默认原生与显式 cpp，是额外的固定 float 字面量，不是 astdio.xh 导出项。",
            "逻辑运算 && || ! 与 and or not 也已接通两种后端，但它们是语言级运算符/关键字，按 extra_definitions 审计，不占 astdio 的 17 项导出。",
            "链接语句 & 与 =&= 已接通默认原生与显式 cpp；只到两操作数独立语句，未冻结任意长度/优先级/结果存储，不是 astdio.xh 导出。",
            "完整定义以仓库的《X 标准库与函数定义 v0.2-draft》《X-定义填空录 v0.1》为准；本字典是编译器的实用速查。",
        ),
    ),
    _entry(
        "astdio.xh", "astdio.xh · 基本库源码层与契约（实验性）", "基本库文件", READY,
        "输入2项+数值/文本str 6重载为纯X包装 · 契约独立文件 · 默认原生实测17项 · 不等于完整原始库",
        "X-0.1.3 实验性 astdio.xh 混合首片：空 X 头默认包含它；机器可读契约在 lib/astdio.contract.json。"
        "lib/astdio.xh 已是可解析的纯 X 源码，公开 scunif/ifinput 是零参 dif 包装，str 的 int、loint、float、floats、double、str 六种重载也是 dif 包装；"
        "它们调用时按需装入，体内落到编译器/host 的内部边界。bool/any/list 的 str 以及 printif、类型、控制流、dif 等仍为编译器/后端承载。"
        "经 tools/audit_astdio.py 在默认原生 native-x64 实跑，"
        "当前可确认的默认原生导出为 printif、scunif、ifinput、str、dif、if、ifs、elif、else、while、int、loint、float、floats、double、for、list 共17项；"
        "其中浮点三类型现由默认原生 native-x64 直接支持，不是仅显式 cpp 诊断后端可用；"
        "其中 list 为 X-0.1.5 前瞻初始切片，尚未接入显式 cpp 对照。"
        "另外5项仅登记，未实现。原始标准库尚不完整，不能因两个输入及六种 str 重载迁入源码就称已实装完整原始库或已完全独立。",
        syntax=(
            "astdio.xh  ← 第一手列出的基本库文件；现为源码层 + 独立 contract 的混合首片",
            "lib/astdio.contract.json  ← 机器可读出口契约；不在 .xh 内伪装成原生二进制",
            "scunif / ifinput  ← 纯 X 零参 dif 包装，按需装入；体内调用内部行输入边界",
            "str 的数值/文本重载  ← int、loint、float、floats、double、str 六种纯 X dif 包装；bool/any/list 仍走编译器",
            "默认原生已实测17项：printif · scunif · ifinput · str · dif · if · ifs · elif · else · while · int · loint · float · floats · double · for · list",
            "浮点：float（原 fulaot）· floats · double，闭区间 ±2^32；与显式 cpp 对照的边界舍入一致",
            "已实现：scunif / ifinput（无参读一行，二者同义）",
            "第一手提及、尚未实现：andifs（补充函数）",
            "已实现：for 闭区间循环 + break/continue（X-0.1.5 前瞻切片）",
            "已实现：list 字面量、索引读取/赋值、append、len(list)、printif/str(list)（默认原生前瞻切片）",
            "尚未实现：afts（数据结构与打包）；list 的切片、释放与完整容器方法尚未实现",
            "尚未实现：ifos · rootos（简写 rtos）",
            "while 原 wlier；str 原 ste",
        ),
        notes=(
            "来源：Word《X1-原始标准库与原始函数定义-v0.1》Aster 亲手增页；逐字记录见 ADR-0004。",
            "`wlier→while`、`fulaot→float`、`ste→str` 经 Aster 审定；其余 X 风名字保留，不能自动按 C/Python 同名推断语义。",
            "`andifs` 由原始定义声明为无头不可用；`ifos` 的后续归属仍待明确。其余通用性以最新总则及后续第一手为准。",
            "公开 scunif/ifinput 与 str 的六种数值/文本重载已从内建调用特判迁出为 astdio.xh 的纯 X dif 包装，按需加载，默认原生实跑通过；"
            "bool/any/list 的 str、printif/类型/控制流等仍未迁出；这是库独立的部分垂直片，不代表完整标准库或完全独立。"
            "默认 native-x64 已接通 loint 与 float/floats/double，浮点直接生成 x64/SSE 机器码；"
            "scunif/ifinput、for 已接通默认原生与显式 cpp；list 已接通默认原生但不支持显式 cpp；"
            "andifs/afts/ifos/rootos/rtos 仍未实现，不能称完整原始库。"
            "其他 X 库必须明确填入名称，未知库报 XV1013；C 头 #include 报 XV1010。",
            "可重跑审计：D:\\Dev\\Python\\python.exe -B -X utf8 tools/audit_astdio.py；"
            "只有前端接受、后端生成并运行且输出匹配、stderr 为空，才记为该后端实测通过。",
        ),
        example_file="astdio.xh",
    ),
    _entry(
        "xdif.xh", "xdif.xh · 纯 X dif 数值与文本源库", "X 源库文件", READY,
        "4 个纯 X dif · xlkf 聚合子库 · 可显式包含 · 默认原生已实测 · 不是 astdio 导出",
        "X-0.1.5 实验源库：x_abs、x_gcd、x_repeat、x_clamp 全部用 X 的 dif 定义，"
        "经自有前端、静态检查、IR 与默认原生 x64 后端编进当前程序。"
        "空的 X 头不会加载它；推荐写 #xiflook<xlkf.xh> 经开发头同时引入 xdif.xh 与 xalg.xh，"
        "也可低层直写 #xiflook<xdif.xh>。它没有内建、动态库 ABI "
        "或跨语言自动链接承诺，也不是 astdio.xh 的导出。",
        syntax=(
            "#xiflook<xlkf.xh>   ← 推荐：开发头自动按序带入 xdif.xh 与 xalg.xh",
            "#xiflook<xdif.xh>   ← 低层直接包含（仍有效，仅带 xdif 四函数）",
            "dif x_abs(n: int) -> int:",
            "dif x_gcd(a: int, b: int) -> int:",
            "dif x_repeat(text: str, count: int) -> str:",
            "dif x_clamp(value: int, low: int, high: int) -> int:",
        ),
        example=r"""
            #xiflook<xdif.xh>
            printif(x_abs(-9))
            printif(x_gcd(84, 30))
            printif(x_repeat("ab", 3))
            printif(x_clamp(120, 0, 100))
        """,
        notes=(
            "来源：lib/xdif.xh 的当前源定义；它是 xlkf.xh 开发头的四个数值/文本函数子库，不是 astdio.xh 导出。",
            "推荐 #xiflook<xlkf.xh>；低层直写 xdif.xh 仍有效。两个头写法同时出现时编译器按同一源库去重，不会重复定义。",
            "x_abs/x_gcd 接受有界 int；x_repeat 的 count 为负数时按当前实验实现返回空串，超大重复受运行时内存限制，不能保证无界分配。",
            "x_clamp 的边界顺序由传入值决定；本库是实验源码函数，不是 C/Python 原生兼容 ABI 的桥接符号。",
            "仍借 CPython/Tk 启动 X Studio；编译此示例的 X 模式默认走 native-x64，不调用 g++、GCC 或 Python 宿主编译。",
        ),
        example_file="xdif_native_library.x",
    ),
    _entry(
        "x_abs", "x_abs · 有界整数绝对值", "X 源库函数", READY,
        "纯 X dif · 显式 xdif.xh · 返回 int · 默认原生已实测 · 非 astdio 导出",
        "x_abs(n) 返回有界 int n 的绝对值。n < 0 时返回 -n，否则原样返回 n；"
        "它由 lib/xdif.xh 中的纯 X dif 定义，不是宿主 abs，也不是 astdio.xh 的导出。"
            "可写 #xiflook<xlkf.xh>（推荐，经开发头聚合）或 #xiflook<xdif.xh>（低层直写），空 X 头不会自动加载它。",
        syntax=(
            "x_abs(n)             ← n: int，返回 int",
        ),
        example=r"""
            #xiflook<xdif.xh>
            printif(x_abs(-9))
            printif(x_abs(0))
            printif(x_abs(9))
        """,
        notes=(
            "x_abs 只接受有界 int；返回 int，不是 loint/float，也不使用宿主数学库。",
            "有界 int 闭区间为 [-4294967296, 4294967296]；最小值的绝对值 4294967296 仍在该闭区间内，已由原生回归实跑。",
            "调用须显式包含 xlkf.xh 或 xdif.xh；本条目是 xdif.xh 子库的逐函数检索入口，不表示 astdio.xh 已导出，也不表示 xdif 已并入 astdio。",
        ),
    ),
    _entry(
        "x_gcd", "x_gcd · 有界整数最大公约数", "X 源库函数", READY,
        "纯 X dif · 显式 xdif.xh · 非负返回值 · 默认原生已实测 · 非 astdio 导出",
        "x_gcd(a, b) 用 X 的 while、% 与局部变量求两个有界 int 的最大公约数。"
        "先把两参数分别取非负，再用欧几里得算法迭代；x_gcd(0, 0) 返回 0。"
        "它是 lib/xdif.xh 的纯 X dif，不是宿主 gcd，也不是 astdio.xh 导出。",
        syntax=(
            "x_gcd(a, b)          ← a, b: int，返回非负 int",
        ),
        example=r"""
            #xiflook<xdif.xh>
            printif(x_gcd(84, 30))
            printif(x_gcd(-84, 30))
            printif(x_gcd(0, 0))
        """,
        notes=(
            "负数实参先取绝对值；两参数都为 0 时循环不执行，返回初值 0。",
            "结果只使用有界 int 算术；有界 int 的闭区间端点经取负后在仍允许的范围内，实测见本轮证据。",
            "可写 #xiflook<xlkf.xh>（推荐聚合）或 #xiflook<xdif.xh>（低层直写）；它不是内建函数、动态库 ABI 或 C/Python 符号。",
        ),
    ),
    _entry(
        "x_repeat", "x_repeat · 重复字符串", "X 源库函数", READY,
        "纯 X dif · 显式 xdif.xh · text: str, count: int -> str · 默认原生已实测 · 非 astdio 导出",
        "x_repeat(text, count) 通过 X 的 while 与字符串 + 拼接，把 text 重复 count 次并返回新 str。"
        "count 为 0 或负数时不进入循环，返回空串；它由 lib/xdif.xh 的纯 X dif 定义，"
        "不是内建重复运算符，也不是 astdio.xh 导出。",
        syntax=(
            "x_repeat(text, count)      ← text: str, count: int；返回 str",
        ),
        example=r"""
            #xiflook<xdif.xh>
            printif(x_repeat("ab", 3))
            printif(x_repeat("x", 0))
            printif(x_repeat("中文", 2))
        """,
        notes=(
            "空 text 返回空串；count <= 0 返回空串，不报错。printif 仍会追加自己的 LF，所以输出空串时只看到换行。",
            "循环按 count 次拼接，时间与结果长度随 text 长度和 count 增长；极大 count 的分配/运行成本受当前原生运行时和内存限制，不是惰性视图。",
            "可写 #xiflook<xlkf.xh>（推荐聚合）或 #xiflook<xdif.xh>（低层直写）；这是实验源库函数，不是内建 str 方法或 astdio.xh 导出。",
        ),
    ),
    _entry(
        "x_clamp", "x_clamp · 把整数夹到上下界之间", "X 源库函数", READY,
        "纯 X dif · 显式 xdif.xh · 顺序检查 low/high · 默认原生已实测 · 非 astdio 导出",
        "x_clamp(value, low, high) 是 lib/xdif.xh 中纯 X dif 定义的整数夹限函数："
        "value < low 返回 low，否则 value > high 返回 high，否则返回 value。"
        "它不验证 low <= high 的先后关系，也不修改传入变量；不是宿主 std::clamp，也不是 astdio.xh 导出。",
        syntax=(
            "x_clamp(value, low, high)  ← 三参数与返回值均为有界 int",
        ),
        example=r"""
            #xiflook<xdif.xh>
            printif(x_clamp(120, 0, 100))
            printif(x_clamp(-5, 0, 100))
            printif(x_clamp(50, 0, 100))
        """,
        notes=(
            "普通 low <= high 时：低于 low 取 low，高于 high 取 high，其余原样返回。",
            "low > high 不进行参数校验：按源码顺序先判断 value < low 并返回 low，否则再判断 value > high 返回 high；边界顺序颠倒时结果由这两步决定，语义与常见 clamp 不同。",
            "可写 #xiflook<xlkf.xh>（推荐聚合）或 #xiflook<xdif.xh>（低层直写）；这是实验源库函数，不是内建、动态库 ABI 或 astdio.xh 导出。",
        ),
    ),
    _entry(
        "xalg.xh", "xalg.xh · 纯 X dif 算法源库", "X 源库文件", READY,
        "13 个纯 X dif · xlkf 聚合子库 · 依赖 xdif.xh · 默认原生已实测 · 不是 astdio 导出",
        "X-0.1.5 实验算法源库：x_min、x_max、x_lcm、x_power、x_factorial、x_fibonacci、"
        "x_is_prime、x_digit_sum、x_sign、x_is_even、x_digit_count、x_isqrt、"
        "x_is_perfect_square 全部由 X 的 dif 定义。xalg.xh 依赖 xdif.xh 的 x_abs/x_gcd，"
        "推荐写 #xiflook<xlkf.xh> 由开发头聚合，旧写法 #xiflook<xdif.xh, xalg.xh> 仍有效；"
        "不是 astdio.xh 导出、内建函数或动态库。",
        syntax=(
            "#xiflook<xlkf.xh>   ← 推荐：聚合开发头自动按序引入 xdif.xh 与 xalg.xh",
            "#xiflook<xdif.xh, xalg.xh>   ← 低层显式写法，两个子库仍必须写出",
            "dif x_min(a: int, b: int) -> int:",
            "dif x_max(a: int, b: int) -> int:",
            "dif x_lcm(a: int, b: int) -> int:",
            "dif x_power(base: int, exponent: int) -> int:",
            "dif x_factorial(n: int) -> int:",
            "dif x_fibonacci(n: int) -> int:",
            "dif x_is_prime(n: int) -> int:",
            "dif x_digit_sum(n: int) -> int:",
            "dif x_sign(n: int) -> int:",
            "dif x_is_even(n: int) -> int:",
            "dif x_digit_count(n: int) -> int:",
            "dif x_isqrt(n: int) -> int:",
            "dif x_is_perfect_square(n: int) -> int:",
        ),
        example=r"""
            #xiflook<xlkf.xh>
            printif(x_min(-7, 3))
            printif(x_lcm(4, 6))
            printif(x_power(2, 10))
            printif(x_factorial(5))
            printif(x_is_prime(97))
        """,
        notes=(
            "来源：lib/xalg.xh 的当前源定义；函数均为有界 int 的数值算法，不调用宿主数学库。",
            "xalg.xh 是 xlkf.xh 开发头的算法子库；推荐只写 #xiflook<xlkf.xh>，自动引入 xdif.xh 与 xalg.xh 并去重。",
            "低层直写 #xiflook<xdif.xh, xalg.xh> 仍有效，头内顺序由编译器规范化；只写 xalg.xh 仍因缺 xdif.xh 报错。",
            "x_is_* 函数按已确认约定返回 int 的 1/0，因为当前值返回 dif 尚无 bool 返回类型；不要写成 bool 函数或直接当条件拼接。",
            "本轮实测按当前原生算术口径；lib/xalg.xh 注释说明大阶乘、大指数等超出 int 范围的结果会环回，不保证无限精度数学值。",
            "x_isqrt 面向非负输入，x_digit_count/x_digit_sum 的负数边界按 lib/xalg.xh 当前实验契约；完整实测与限制见证据包。",
        ),
        example_file="xalg_native_library.x",
    ),
    _entry(
        "xlkf.xh", "xlkf.xh · 纯 X dif 开发头聚合库头", "X 源库文件", READY,
        "聚合 xdif.xh + xalg.xh · 17 个纯 X dif · 默认原生已实测 · 不是 astdio 导出",
        "X-0.1.3 开发头文件库头：把纯 X 源库 xdif.xh 的 4 个数值/文本函数与 xalg.xh 的 "
        "13 个算法函数归入一个入口。调用方写 #xiflook<xlkf.xh>，编译器按声明顺序引入 "
        "xdif.xh→xalg.xh 并去重。xlkf.xh 自身只有注释和依赖声明，没有函数体、内建函数、"
        "动态库 ABI 或 astdio.xh 导出；不是完整原始标准库。",
        syntax=(
            "#xiflook<xlkf.xh>   ← 推荐：自动按序带入 xdif.xh 与 xalg.xh",
            "xlkf.xh → xdif.xh（4 个 dif）→ xalg.xh（13 个 dif）",
            "xdif.xh：x_abs · x_gcd · x_repeat · x_clamp",
            "xalg.xh：x_min · x_max · x_lcm · x_power · x_factorial · x_fibonacci · x_is_prime · x_digit_sum · x_sign · x_is_even · x_digit_count · x_isqrt · x_is_perfect_square",
            "dif x_abs(n: int) -> int:",
            "dif x_gcd(a: int, b: int) -> int:",
            "dif x_repeat(text: str, count: int) -> str:",
            "dif x_clamp(value: int, low: int, high: int) -> int:",
        ),
        example=r"""
            #xiflook<xlkf.xh>
            printif(x_abs(-9))
            printif(x_gcd(84, 30))
            printif(x_repeat("ab", 3))
            printif(x_clamp(120, 0, 100))
            printif(x_min(-7, 3))
            printif(x_power(2, 10))
            printif(x_factorial(5))
            printif(x_isqrt(99))
        """,
        notes=(
            "来源：lib/xlkf.xh 的 #xiflook<xdif.xh, xalg.xh> 开发头声明，以及 lib/xdif.xh、lib/xalg.xh 的纯 X dif 定义。",
            "xlkf.xh 不复制函数源码；编译器从两个真实子库读取定义并先 xdif 后 xalg 编译。xlkf.xh 不是可调用函数，也不是动态库。",
            "只写 xlkf.xh 即可取得 17 个纯 X dif；与旧直接头 xdif.xh/xalg.xh 混写会去重。旧低层写法继续有效，但只写 xalg.xh 仍缺 xdif.xh。",
            "这 17 个函数仍是实验源库函数，不计入 astdio.xh 的 17 项原生导出；完整原始库的声明项及核心之外扩展仍按其自身状态逐项推进，不因聚合头存在而自动实装。",
            "默认 X 原生 x64 生成与运行不调用 GCC、g++ 或 CPython 宿主编译器；X Studio 的种子与界面仍借 CPython/Tk。",
        ),
        example_file="xlkf_development_header.x",
    ),
    _entry(
        "asdrd.xh", "asdrd.xh · 一般权限内核编译库", "内核编译库", REFERENCE,
        "Aster 第一手文件级角色 · 成员尚未定义 · 本版不可导入",
        "Aster 点名的两份内核编译库文件之一，原文角色为“一般权限内核编译库”。"
        "目前只有文件级定义线索，没有完整成员名单、签名或可运行实现。",
        syntax=(
            "asdrd.xh  ← 一般权限内核编译库",
        ),
        notes=(
            "“一般权限”只是第一手角色词，不等同于任何操作系统的 user 模式或权限实现。",
            "成员、入口、类型、与 asdrt.xh 的关系和装载方式仍留白；本字典不补造函数或权限等级。",
            "本版不会加载该文件，也不提供真实 root、管理员或内核执行能力。",
        ),
        example_file="asdrd.xh",
    ),
    _entry(
        "asdrt.xh", "asdrt.xh · 最高 root 权限内核编译库", "内核编译库", REFERENCE,
        "Aster 第一手文件级角色 · 已登记 drdit 线索 · 本版不可导入",
        "Aster 点名的另一份内核编译库文件，原文角色为“最高 root 权限内核编译库”。"
        "已知该库可使用定义函数线索 drdit；完整成员、签名与权限语义仍待逐项定义。",
        syntax=(
            "asdrt.xh  ← 最高 root 权限内核编译库",
            "drdit（…）  ← 转为受限权限编译的定义函数线索",
            "形式登记：drdit(drt) / drdit.drt",
            "形式登记：drdit.rtif(cpu) / drdit(rtif, cpu)",
            "暂定范围词：cpu · gpu · 汇编底层 · 软件内核 · 硬件内核",
            "多范围写法：drdit.rtifs(cpu，gpu，……) / drdit（rtifs：cpu，gpu，……)",
            "drt：转为一般模式（仍在 asdrt.xh 内，只解除范围限制）",
            "rtif：设定受限编译范围 · rtifs：多范围（至少 1 个）",
        ),
        notes=(
            "以上是 Aster 给出的第一手定义线索/示例，不是本版编译器已接受的语法；请勿当作可执行 API 调用。",
            "Aster 规定 rtifs 不允许重复引用相同范围名；同一源文件此前已有同范围调用属于功能重复，编译时报错。",
            "成品文件以操作系统指令为准；调试时相关限制在运行完成后失效。",
            "权限词只是待定义的 X 概念，不授予本机 root、管理员、内核态或安全隔离；该文件当前未实现、未装载。",
        ),
        example_file="asdrt.xh",
    ),
)

DICTIONARY_BY_KEY = {entry.key: entry for entry in DICTIONARY_ENTRIES}


def find_entry(key: str) -> DictEntry | None:
    return DICTIONARY_BY_KEY.get(key)


def search_entries(query: str) -> tuple[DictEntry, ...]:
    """Search every field; title/key matches rank ahead of passing mentions."""
    needle = query.strip().casefold()
    if not needle:
        return DICTIONARY_ENTRIES
    ranked: list[tuple[int, int, DictEntry]] = []
    for order, entry in enumerate(DICTIONARY_ENTRIES):
        key = entry.key.casefold()
        title = entry.title.casefold()
        if needle in (key, title):
            rank = 0
        elif needle in key or needle in title:
            rank = 1
        elif needle in (entry.category + "\n" + entry.tagline).casefold():
            rank = 2
        elif needle in entry.search_text():
            rank = 3
        else:
            continue
        ranked.append((rank, order, entry))
    ranked.sort(key=lambda item: (item[0], item[1]))
    return tuple(entry for _rank, _order, entry in ranked)


def dictionary_text() -> str:
    """Plain-text rendering used in evidence and quick exports."""
    lines: list[str] = []
    for entry in DICTIONARY_ENTRIES:
        lines.append(f"{entry.title}  [{entry.category} · {STATUS_LABEL[entry.status]}]")
        lines.append(entry.tagline)
        lines.append(entry.summary)
        if entry.syntax:
            lines.append("语法 / 写法：")
            lines.extend("  " + line for line in entry.syntax)
        if entry.example:
            lines.append("示例：")
            lines.extend("  " + line for line in entry.example.splitlines())
        if entry.notes:
            lines.append("说明：")
            lines.extend("  - " + note for note in entry.notes)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------------------
# The visual dictionary window
# ---------------------------------------------------------------------------
_BG = "#07111f"
_PANEL = "#0c1b2e"
_CONSOLE = "#050b15"
_BORDER = "#1c3350"
_TEXT = "#e2e8f0"
_MUTED = "#8fa5bf"
_SUBTLE = "#64748b"
_ACCENT = "#2dd4bf"
_SKY = "#38bdf8"
_GREEN = "#34d399"
_GOLD = "#fbbf24"
_UI = "Microsoft YaHei UI"
_CODE = "Consolas"


class DictionaryWindow(tk.Toplevel):
    """A searchable, dark-themed quick reference opened by /? or help."""

    def __init__(self, master: tk.Misc, release_label: str = "X v0.1.1 Beta") -> None:
        super().__init__(master)
        self.withdraw()
        self.title(f"X 语言字典 · {release_label}")
        self.configure(bg=_BG)
        self.geometry("1120x740+240+120")
        self.minsize(900, 580)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.font_ui = tkfont.Font(self, family=_UI, size=10)
        self.font_ui_bold = tkfont.Font(self, family=_UI, size=10, weight="bold")
        self.font_code = tkfont.Font(self, family=_CODE, size=10)
        self._shown: tuple[DictEntry, ...] = ()
        self._row_entries: list[DictEntry | None] = []
        self._row_groups: list[str | None] = []
        self._current_key: str | None = None
        self._collapsed_groups: set[str] = {
            entry.initial for entry in DICTIONARY_ENTRIES
            if entry.initial not in {"A", "S"}
        }
        self._build()
        self.bind("<Escape>", lambda _event: self.close())
        self.bind("<Control-f>", lambda _event: self.focus_search())
        self.search_var.trace_add("write", self._on_search)
        self._apply_dark_titlebar()
        self._refresh()

    def destroy(self) -> None:
        """Release Tcl helpers before this window can be garbage-collected.

        Tk fonts and variables run Tcl calls from their finalizers. If a
        compiler worker thread later triggers GC, those calls would happen off
        the GUI thread and can block or print Tcl errors. Clean them up here,
        on the owning thread, while the parent interpreter is still alive.
        """
        if getattr(self, "_destroyed", False):
            return
        self._destroyed = True
        fonts = [
            font
            for attr in ("font_ui", "font_ui_bold", "font_code")
            if (font := getattr(self, attr, None)) is not None
        ]
        var = getattr(self, "search_var", None)
        super().destroy()
        for font in fonts:
            if getattr(font, "delete_font", False):
                try:
                    font._call("font", "delete", font.name)
                except Exception:
                    pass
            font.delete_font = False
        if var is not None:
            tk = var._tk
            if tk is not None:
                try:
                    if tk.getboolean(tk.call("info", "exists", var._name)):
                        tk.globalunsetvar(var._name)
                    if var._tclCommands is not None:
                        for name in var._tclCommands:
                            tk.deletecommand(name)
                except Exception:
                    pass
            var._tk = None
            var._tclCommands = None

    # --------------------------------------------------------------- build
    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = tk.Frame(self, bg="#0c1a2e", height=88)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(1, weight=1)
        tk.Label(
            header, text="X", bg=_ACCENT, fg="#052027",
            font=("Segoe UI", 23, "bold"), padx=12, pady=2,
        ).grid(row=0, column=0, rowspan=2, padx=(22, 14), pady=15)
        tk.Label(
            header, text="X 语言字典", bg="#0c1a2e", fg="#f8fafc",
            font=(_UI, 20, "bold"),
        ).grid(row=0, column=1, sticky="sw", pady=(14, 0))
        tk.Label(
            header, text="为写 X 程序而查 · 当前为 Beta 工程预览", bg="#0c1a2e",
            fg=_MUTED, font=(_UI, 9),
        ).grid(row=1, column=1, sticky="nw", pady=(1, 0))
        ready = sum(entry.status == READY for entry in DICTIONARY_ENTRIES)
        self.summary_pill = tk.Label(
            header,
            text=f"● {ready} 个本版可用   ·   ◌ {len(DICTIONARY_ENTRIES) - ready} 个边界/路线",
            bg="#123248", fg="#a9d7e8", font=(_UI, 9, "bold"), padx=12, pady=7,
        )
        self.summary_pill.grid(row=0, column=2, rowspan=2, padx=(12, 16), pady=22)
        close_btn = tk.Button(
            header, text="关闭  Esc", command=self.close, bg="#10243d", fg="#b7c8dc",
            activebackground="#183a60", activeforeground="#ffffff", relief="flat",
            bd=0, highlightthickness=0, padx=12, pady=7, cursor="hand2",
            font=(_UI, 9, "bold"),
        )
        close_btn.grid(row=0, column=3, rowspan=2, padx=(0, 16), pady=22)

        search_bar = tk.Frame(self, bg="#0d1b30", height=58)
        search_bar.grid(row=1, column=0, sticky="ew")
        search_bar.grid_propagate(False)
        search_bar.grid_columnconfigure(1, weight=1)
        tk.Label(
            search_bar, text="搜索", bg="#0d1b30", fg=_ACCENT,
            font=(_UI, 10, "bold"),
        ).grid(row=0, column=0, padx=(22, 10), pady=14)
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(
            search_bar, textvariable=self.search_var, bg="#10243d", fg=_TEXT,
            insertbackground=_ACCENT, selectbackground="#155e75", selectforeground="white",
            relief="flat", bd=0, highlightthickness=1, highlightbackground=_BORDER,
            highlightcolor=_ACCENT, font=(_UI, 11), width=48,
        )
        self.search_entry.grid(row=0, column=1, sticky="ew", pady=11, ipady=5)
        tk.Label(
            search_bar, text="输入函数、关键字或中文说明，例如： while / 窗口 / 溢出",
            bg="#0d1b30", fg=_SUBTLE, font=(_UI, 9),
        ).grid(row=0, column=2, padx=(14, 22), pady=14)

        body = tk.Frame(self, bg=_BG)
        body.grid(row=2, column=0, sticky="nsew", padx=16, pady=(14, 10))
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)

        index_card = tk.Frame(
            body, bg=_PANEL, highlightbackground=_BORDER, highlightthickness=1,
            width=290,
        )
        index_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        index_card.grid_propagate(False)
        index_card.grid_rowconfigure(1, weight=1)
        index_card.grid_columnconfigure(0, weight=1)
        top = tk.Frame(index_card, bg=_PANEL, height=46)
        top.grid(row=0, column=0, columnspan=2, sticky="ew")
        top.grid_propagate(False)
        tk.Label(
            top, text="条目索引", bg=_PANEL, fg="#f1f5f9", font=(_UI, 10, "bold"),
        ).pack(side="left", padx=14, pady=12)
        self.count_label = tk.Label(
            top, text="", bg=_PANEL, fg=_SUBTLE, font=(_UI, 8),
        )
        self.count_label.pack(side="right", padx=12)
        self.index_list = tk.Listbox(
            index_card, bg=_PANEL, fg="#dbeafe", selectbackground="#0e7490",
            selectforeground="#ffffff", activestyle="none", relief="flat", bd=0,
            highlightthickness=0, font=(_UI, 10), exportselection=False,
            selectmode="browse", takefocus=True, cursor="hand2",
        )
        self.index_list.grid(row=1, column=0, sticky="nsew", padx=(8, 0), pady=(0, 8))
        iscr = ttk.Scrollbar(
            index_card, orient="vertical", command=self.index_list.yview,
            style="X.Vertical.TScrollbar",
        )
        iscr.grid(row=1, column=1, sticky="ns", pady=(0, 8))
        self.index_list.configure(yscrollcommand=iscr.set)
        self.index_list.bind("<<ListboxSelect>>", self._on_select)
        self.index_list.bind("<ButtonPress-1>", self._on_index_click)
        self.index_list.bind("<Return>", lambda _event: self._focus_detail())
        tk.Label(
            index_card,
            text="● 本版可用     ◌ 定义已登记 / 边界说明",
            bg=_PANEL, fg=_SUBTLE, font=(_UI, 8), anchor="w",
        ).grid(row=2, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 10))

        detail_card = tk.Frame(
            body, bg=_CONSOLE, highlightbackground=_BORDER, highlightthickness=1,
        )
        detail_card.grid(row=0, column=1, sticky="nsew")
        detail_card.grid_rowconfigure(0, weight=1)
        detail_card.grid_columnconfigure(0, weight=1)
        self.detail = tk.Text(
            detail_card, bg=_CONSOLE, fg="#cbd5e1", relief="flat", bd=0,
            highlightthickness=0, wrap="word", padx=30, pady=23,
            font=(_UI, 11), spacing1=3, spacing3=4, cursor="arrow",
            selectbackground="#155e75", selectforeground="#ffffff",
            insertbackground=_ACCENT,
        )
        self.detail.grid(row=0, column=0, sticky="nsew")
        dscr = ttk.Scrollbar(
            detail_card, orient="vertical", command=self.detail.yview,
            style="X.Vertical.TScrollbar",
        )
        dscr.grid(row=0, column=1, sticky="ns")
        self.detail.configure(yscrollcommand=dscr.set, state="disabled")
        self.detail.tag_configure("title", font=(_UI, 23, "bold"), foreground="#f8fafc", spacing3=6)
        self.detail.tag_configure("tagline", font=(_UI, 10, "bold"), foreground=_ACCENT, spacing3=8)
        self.detail.tag_configure("meta", font=(_UI, 9), foreground=_SUBTLE, spacing3=10)
        self.detail.tag_configure("body", font=(_UI, 11), foreground="#cbd5e1", spacing1=2, spacing3=7)
        self.detail.tag_configure("label", font=(_UI, 10, "bold"), foreground=_SKY, spacing1=8, spacing3=5)
        self.detail.tag_configure(
            "code", font=(_CODE, 11), foreground="#bae6fd", background="#0b1d32",
            lmargin1=16, lmargin2=16, rmargin=20, spacing1=4, spacing3=4,
        )
        self.detail.tag_configure("note", font=(_UI, 10), foreground="#cbd5e1", lmargin1=4, lmargin2=17, spacing1=2, spacing3=3)
        self.detail.tag_configure("ready", font=(_UI, 9, "bold"), foreground=_GREEN, background="#0d332c")
        self.detail.tag_configure("reference", font=(_UI, 9, "bold"), foreground=_GOLD, background="#3a2d12")

        footer = tk.Frame(self, bg="#0a1829", height=34)
        footer.grid(row=3, column=0, sticky="ew")
        footer.grid_propagate(False)
        tk.Label(
            footer,
            text="↑↓ 选择条目   ·   点击左侧浏览   ·   Ctrl+F 聚焦搜索   ·   Esc 关闭   ·   本字典随 Beta 一起交付",
            bg="#0a1829", fg=_SUBTLE, font=(_UI, 8),
        ).pack(side="left", padx=22, pady=8)

    def _apply_dark_titlebar(self) -> None:
        try:
            import ctypes

            self.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            value = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 20, ctypes.byref(value), ctypes.sizeof(value)
            )
        except Exception:
            pass

    # ---------------------------------------------------------------- API
    def show(self, topic: str | None = None) -> None:
        """Show, lift and focus the dictionary; optionally select an entry."""
        self.search_var.set("")
        self._refresh()
        if topic in DICTIONARY_BY_KEY:
            self._select_key(topic)
            self._render(DICTIONARY_BY_KEY[topic])
        self.deiconify()
        self.lift()
        self.focus_search()

    def focus_search(self) -> str:
        self.search_entry.focus_set()
        self.search_entry.select_range(0, "end")
        self.search_entry.icursor("end")
        return "break"

    def close(self) -> None:
        try:
            parent = self.master
            self.withdraw()
            self.destroy()
            if getattr(parent, "_dictionary_window", None) is self:
                parent._dictionary_window = None
        except tk.TclError:
            pass

    # ------------------------------------------------------------ rendering
    def _select_key(self, key: str) -> None:
        entry = DICTIONARY_BY_KEY.get(key)
        if entry is None:
            return
        if not self.search_var.get().strip() and entry.initial in self._collapsed_groups:
            self._collapsed_groups.discard(entry.initial)
            self._refresh(preserve_key=key)
        for index, row_entry in enumerate(self._row_entries):
            if row_entry is not None and row_entry.key == key:
                self.index_list.selection_clear(0, "end")
                self.index_list.selection_set(index)
                self.index_list.activate(index)
                self.index_list.see(index)
                return

    def _refresh(self, preserve_key: str | None = None) -> None:
        needle = self.search_var.get().strip()
        matches = search_entries(self.search_var.get())
        # search_entries keeps relevance order for callers; the list rows use
        # the first-letter stacks below, while self._shown stays the flat
        # logical match set used by selection and regression checks.
        self._shown = matches
        self._row_entries = []
        self._row_groups = []
        self.index_list.delete(0, "end")
        first_visible_row: int | None = None
        preferred_row: int | None = None
        groups: dict[str, list[DictEntry]] = {}
        for entry in matches:
            groups.setdefault(entry.initial, []).append(entry)
        if needle:
            # Search stays flat in relevance order (like a quick-open list);
            # first-letter stacks belong to the complete index.
            for entry in matches:
                row = self.index_list.size()
                marker = "●" if entry.status == READY else "◌"
                self.index_list.insert("end", f" {marker}  {entry.title}")
                self.index_list.itemconfigure(
                    row, foreground="#dbeafe" if entry.status == READY else _MUTED
                )
                self._row_entries.append(entry)
                self._row_groups.append(entry.initial)
                if first_visible_row is None:
                    first_visible_row = row
                if preserve_key is not None and entry.key == preserve_key:
                    preferred_row = row
        else:
            for initial in sorted(groups):
                entries = groups[initial]
                collapsed = initial in self._collapsed_groups
                arrow = "▶" if collapsed else "▼"
                self.index_list.insert(
                    "end", f" {arrow}  {initial}  ·  {len(entries)} 条"
                )
                self.index_list.itemconfigure(
                    "end", foreground=_GOLD, selectforeground="#fef3c7",
                    selectbackground="#17324f",
                )
                self._row_entries.append(None)
                self._row_groups.append(initial)
                if collapsed:
                    continue
                for entry in entries:
                    row = self.index_list.size()
                    marker = "●" if entry.status == READY else "◌"
                    self.index_list.insert("end", f" {marker}  {entry.title}")
                    self.index_list.itemconfigure(
                        row, foreground="#dbeafe" if entry.status == READY else _MUTED
                    )
                    self._row_entries.append(entry)
                    self._row_groups.append(initial)
                    if first_visible_row is None:
                        first_visible_row = row
                    if preserve_key is not None and entry.key == preserve_key:
                        preferred_row = row
                    if preserve_key is None and entry.key == "start":
                        preferred_row = row
        total = len(DICTIONARY_ENTRIES)
        if needle:
            self.count_label.configure(text=f"匹配 {len(self._shown)} / {total}")
        else:
            self.count_label.configure(text=f"共 {total} 条 · {len(groups)} 组")
        target = preferred_row if preferred_row is not None else first_visible_row
        if target is not None:
            self.index_list.selection_set(target)
            self.index_list.activate(target)
            selected = self._row_entries[target]
            if selected is not None:
                self._render(selected)
        elif self._shown:
            self._render(self._shown[0])
        else:
            self._render_empty()

    def _on_index_click(self, event) -> str | None:
        """Click a letter header to open/close that stack; entries select."""
        index = self.index_list.nearest(event.y)
        if 0 <= index < len(self._row_entries) and self._row_entries[index] is None:
            initial = self._row_groups[index]
            if initial is not None and not self.search_var.get().strip():
                self._toggle_group(initial)
                return "break"
        return None

    def _toggle_group(self, initial: str) -> None:
        if initial in self._collapsed_groups:
            self._collapsed_groups.remove(initial)
        else:
            self._collapsed_groups.add(initial)
        self._refresh(preserve_key=self._current_key)

    def _on_search(self, *_args) -> None:
        if hasattr(self, "index_list"):
            self._refresh()

    def _on_select(self, _event=None) -> None:
        selection = self.index_list.curselection()
        if selection and selection[0] < len(self._row_entries):
            entry = self._row_entries[selection[0]]
            if entry is not None:
                self._render(entry)

    def _focus_detail(self) -> None:
        self.detail.focus_set()

    def _render_empty(self) -> None:
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("end", "没有找到匹配条目\n", "title")
        self.detail.insert(
            "end",
            "\n试试 printif、dif、while、窗口、溢出，或清空搜索查看全部条目。\n",
            "body",
        )
        self.detail.configure(state="disabled")
        self.detail.yview_moveto(0)

    def _render(self, entry: DictEntry) -> None:
        self._current_key = entry.key
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("end", entry.title + "\n", "title")
        self.detail.insert("end", entry.tagline + "\n", "tagline")
        self.detail.insert(
            "end", f"{entry.category}   ·   ", "meta"
        )
        badge = f"● {STATUS_LABEL[READY]}" if entry.status == READY else f"◌ {STATUS_LABEL[REFERENCE]}"
        self.detail.insert("end", f" {badge} \n\n", entry.status)
        self.detail.insert("end", entry.summary + "\n", "body")
        if entry.syntax:
            self.detail.insert("end", "语法 / 写法\n", "label")
            for line in entry.syntax:
                self.detail.insert("end", line + "\n", "code")
        if entry.example:
            if entry.status == READY:
                delivery = (
                    f"示例 · 带文件示意（{entry.example_file}）· 可在 X Studio 编译运行"
                    if entry.example_file
                    else "示例 · 无文件片段 · 可在 X Studio 编译运行"
                )
            else:
                delivery = "示例 · 定义登记示意（本版不可编译）"
            self.detail.insert("end", "\n" + delivery + "\n", "label")
            self.detail.insert("end", entry.example + "\n", "code")
        if entry.notes:
            self.detail.insert("end", "\n使用说明与边界\n", "label")
            for note in entry.notes:
                self.detail.insert("end", "• " + note + "\n", "note")
        self.detail.configure(state="disabled")
        self.detail.yview_moveto(0)


__all__ = [
    "READY",
    "REFERENCE",
    "STATUS_LABEL",
    "DictEntry",
    "DICTIONARY_ENTRIES",
    "DICTIONARY_BY_KEY",
    "DictionaryWindow",
    "find_entry",
    "search_entries",
    "dictionary_text",
]
