# X 编程语言

> Aster 开源计划 · 第二项目
> 一个主体，两套写法；先把“能运行、能拒绝、可复现”做出来，再让 X 长出自己的器官。

状态：**X0 · 主体开机（2026-12-15）**。策略 v0.2 已按 Aster 的双模式方向修订。X0 已有一个真实可运行的调度主体：同一入口运行 `.x` 的有头 C 风格与无头 Python 风格代码；**仍由 CPython 3.14 与 g++ 托管，不是自研编译器/VM，也不是完整语言。**

## 双模式与命名

| 后缀 | Aster 定义的角色 | X0 状态 |
|---|---|---|
| `.x` | 源码 | **可运行**；首行必须声明模式，下方写对应风格代码 |
| `.xc` | 库文件 | **保留**；`check` 能识别，`run` 明确返回“未实现”退出码 3 |
| `.xd` | 扩展与兼容模块文件 | **保留**；同上，不假装可加载 |
| `.exe` | 允许的打包输出 | `check` 识别；headed 内部缓存目录的 exe 不是发布打包 |
| `.apk` | 允许的打包输出 | 仅保留命名与分类；尚未生成、未评估工具链 |

**有头 C 风格（headed）**：`#x headed` + C 式代码，由 g++ 按 C++20 编译为本机 exe 后执行。X0 的“有头”指有显式模式头，不要求另写 `.h`。

**无头 Python 风格（headless）**：`#x headless` + Python 3.14 兼容脚本，由 CPython 执行。模式头是工作假设，待 Aster 确认；细则见 [ADR-0001](docs/decisions/0001-双模式与主体先行.md) 与 [ADR-0002](docs/decisions/0002-文件命名与保留类型.md)。

**尚未互通**：目前两种模式各自跑通，不能互调，也尚未实现 `.xc` 库 / `.xd` 模块调用。这是下一阶段的工作，不是已完成的能力。

## 现在可以跑

以下命令在 `D:\office\X` 下执行（Python 为 `D:\Dev\Python\python.exe`，g++ 为 `D:\Dev\C-MSYS\ucrt64\bin\g++.exe`，不在默认 PATH 也可由主体定位）：

```powershell
# 环境与存储体检（只读）
D:\Dev\Python\python.exe -X utf8 D:\office\X\x.py doctor
D:\Dev\Python\python.exe -X utf8 D:\office\X\x.py doctor --json

# 文件分类（只读）：.x 给出 headed/headless，保留类型给出对应标签
D:\Dev\Python\python.exe -X utf8 D:\office\X\x.py check D:\office\X\examples\parity_headed.x
D:\Dev\Python\python.exe -X utf8 D:\office\X\x.py check D:\office\X\examples\parity_headless.x

# 无头模式：真实输出 X parity: 5
D:\Dev\Python\python.exe -X utf8 D:\office\X\x.py run D:\office\X\examples\parity_headless.x

# 有头模式：预检后编译到 .xbuild，再运行；真实输出 X parity: 5
D:\Dev\Python\python.exe -X utf8 D:\office\X\x.py run D:\office\X\examples\parity_headed.x

# 全部测试（X0：69 条，68 通过，1 条符号链接用例因本机权限跳过）
D:\Dev\Python\python.exe -B -m unittest discover -s tests -v

# 只读存储守卫：D 盘底线 + X 项目基线；--need 做写入前预检
D:\Dev\Python\python.exe D:\office\X\tools\xdisk.py
```

`run` 后面可用 `--` 传程序参数；子程序退出码原样返回。稳定退出码：`0` 成功、`1` 编译/构建失败、`2` 类型/模式/用法错、`3` 已保留但未实现、`4` 环境或存储预检失败。更多说明见 [开发策略 v0.2](docs/00-开发策略.md) 与 [X0 证据包](docs/evidence/X0-主体开机-2026-12-15.md)。

> 注意：`x run` 等同于执行你给的代码，不是安全沙箱，不要运行不可信来源。

## 文档

- [开发策略 v0.2：双模式、一个主体](docs/00-开发策略.md)
- [X ↔ AsterAI 并线协议（含待确认与消息）](docs/01-并线协议.md)
- [存储账本](docs/STORAGE-LEDGER.md)
- [X 项目历史册](docs/history/历史册.md)
- [X0 主体开机证据包](docs/evidence/X0-主体开机-2026-12-15.md)
- [决策记录：双模式与主体先行](docs/decisions/0001-双模式与主体先行.md)
- [决策记录：文件命名与保留类型](docs/decisions/0002-文件命名与保留类型.md)
- [工作约定（给后续代理）](AGENTS.md)

## 目录

```text
X/
├─ x.py                      主体入口：doctor / check / run
├─ AGENTS.md                 工作边界与开发约定
├─ examples/
│  ├─ parity_headed.x        有头 C 风格最小例子
│  └─ parity_headless.x      无头 Python 风格最小例子
├─ tools/
│  ├─ xcore.py               主体核心：分类、调度、编译缓存、血统 manifest
│  └─ xdisk.py               存储守卫：D 盘 >=100GiB + X 基线 50GB
├─ tests/
│  ├─ test_xdisk.py          存储守卫测试
│  ├─ test_xcore.py          主体核心测试
│  └─ test_cli.py            命令行黑盒测试
├─ docs/
│  ├─ 00-开发策略.md
│  ├─ 01-并线协议.md
│  ├─ STORAGE-LEDGER.md
│  ├─ history/历史册.md
│  ├─ evidence/             各阶段可复现证据
│  └─ decisions/            重大取舍记录
└─ .xbuild/                  本机构建缓存（gitignore，不是发布物）
```

## 下一步

1. 待 Aster 确认“有头/无头”的具体模式形态（D-01），以及 `.xc` 库文件、`.xd` 扩展/兼容模块的定义（D-02）等，见策略 §9。
2. 进入 X1：写 `.xc/.xd` 最小契约与验收测试清单；通过后再做 X2 第一条真实跨模式焊缝。
3. 之后分别评估可分发 `.exe` 与 `.apk` 打包；没有证据前不扩张语法、类型或平台。

## 红线与署名

- 只写 `D:\office\X`；D 盘可用空间始终 ≥ **100GiB**；X 常态基线 **50GB（十进制）**，超基线只允许已登记的具名实验。
- 第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
- 第二署名（代码开发支持）：**DSH Agent**

两个身份不合并、不互相替代。
