# X v0.1.1 Beta · `xdif.xh` 四个纯 X 函数逐函数入语言字典

- 日期：2027-01-01
- 决定：[ADR-0077](../decisions/0077-xdif四个纯X函数逐函数入语言字典.md)
- 范围：`xlang/dictionary.py` 新增 READY 条目；测试与证据同步。无语法/编译器/运行时/导出/版本变更。

## 变更内容

| 字典键 | 类别/状态 | 契约要点 |
|---|---|---|
| `x_abs` | `X 源库函数` / READY | `int -> int`；`n < 0` 返回 `-n`；闭区间端点可表示 |
| `x_gcd` | `X 源库函数` / READY | 两参数取非负后欧几里得算法；`x_gcd(0,0)=0` |
| `x_repeat` | `X 源库函数` / READY | `str` 重复 `int` 次；`count <= 0` 返回空串；显式 LF 来自 `printif` |
| `x_clamp` | `X 源库函数` / READY | 顺序判断 `value < low` 后 `value > high`；不校验 `low <= high`，不改实参 |

四个函数来自现有 `lib/xdif.xh` 的纯 X `dif`，须显式 `#xiflook<xdif.xh>`，不计入 `astdio.xh` 的 17 项导出。字典总数从 39（36 READY + 3 REFERENCE）变为 **43（40 READY + 3 REFERENCE）**。

## 实测

### 定向

```text
D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_dictionary_xdif_functions tests.test_dictionary_current_state tests.test_dictionary_ruturn tests.test_dictionary
Ran 29 tests in 11.323s
OK
```

日志：`.tmp/dictionary-xdif-functions-focused.log`，SHA-256 `E583572BE0407739AC372DFFE33ECDB462330C24E172BB289732D16B7472AE01`。

### 全量

```text
D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests
Ran 561 tests in 390.688s
OK (skipped=1)
```

即 560 通过、1 既有符号链接权限 skip、0 失败/错误。日志：`.tmp/dictionary-xdif-functions-full.log`，SHA-256 `A098BFBCD9883E2BF93A87CE171330FA2A6DE14505347380F1C1AD08F06A333D`。所有新增测试与字典示例首轮通过，没有保留的待修失败。

### 原生边界探针（新测试覆盖）

| 探针 | 程序/实参要点 | stdout（`\n` 即 LF） |
|---|---|---|
| `x_abs` 示例 | `x_abs(-9)`, `x_abs(0)`, `x_abs(9)` | `9\n0\n9\n` |
| `x_abs` 闭区间端点 | `x_abs(-4294967296)`, `x_abs(4294967296)` | 两行 `4294967296` |
| `x_gcd` 示例 | `x_gcd(84,30)`, `x_gcd(-84,30)`, `x_gcd(0,0)` | `6\n6\n0\n` |
| `x_gcd` 边界 | `x_gcd(-4294967296,4294967296)`, `x_gcd(0,-12)` | `4294967296\n12\n` |
| `x_repeat` 示例 | `("ab",3)`, `("x",0)`, `("中文",2)` | `ababab\n\n中文中文\n` |
| `x_repeat` 边界 | `("x",-3)`, `("",3)`, `("中",2)` | `\n\n中中\n` |
| `x_clamp` 示例 | `(120,0,100)`, `(-5,0,100)`, `(50,0,100)` | `100\n0\n50\n` |
| `x_clamp` 边界/不变式 | 变量 `x=120` 调后仍 120；`(50,100,0)`, `(150,100,0)` | `100\n120\n100\n0\n` |

全部由 `Compiler(NativeBackend())` 前端/生成并执行对应 Windows 原生 PE，子进程退出码 0、stderr 空。极值/边界不通过宿主数学库，按现有 native 行为实测；未测极大 `x_repeat` 分配（仅文档说明资源成本）。

## 真实 Tk 字典截图

均为 `xlang.gui.XStudio` 真实打开字典、搜索键并截图；顶部显示 `40 个本版可用 · 3 个边界/路线`、索引 `匹配 … / 43`，首条分别为对应函数 READY 条目。

| 搜索 | 可见条目（按 UI 顺序） | 截图 SHA-256 |
|---|---|---|
| `x_abs` | `x_abs`, `xdif.xh`, `xalg.xh` | `6144E42D13C18406B551AEE0AF83D4340B8AC25960BD07CC5F47826B912B092B` |
| `x_gcd` | `x_gcd`, `xdif.xh`, `xalg.xh` | `F4A02A5AB7FE46864D9D0690EB93D4708D73C0F7910A183E49DD9F952E92FD43` |
| `x_repeat` | `x_repeat`, `xdif.xh` | `83E796FBA1F9D115B924385C3F5E5D85AF807C86DAF11C1A9B6282E50523122B` |
| `x_clamp` | `x_clamp`, `xdif.xh` | `2B66E0BA33B5EEDDB34AE86BE679EEEB2E921B8658E80119F6E2F34951FE510C` |

文件在 `docs/evidence/assets/dictionary-x_abs.png` 等。截图均为 1680×1110 像素，来自真实 1120×740 Tk 字典窗。未修改 GUI 渲染逻辑。

## 代码/证据哈希

- `xlang/dictionary.py`：`3255B7D8EEBA922E418FCEB901C41AB1DD6A9C333868A35E8FED7C1DC2B6F574`
- `tests/test_dictionary_xdif_functions.py`：`2A9E19DBB701E0F7486803D965A291B63D7FE2259E0CA79EB62696BC2288BD51`
- `tests/test_dictionary.py`：`296EBD0434B6EBE7004403D53FA982679CCEA87AFE5D317B7955E64829F8F014`
- `tests/test_dictionary_ruturn.py`：`D08A1406BAA41F5132BEDFF64A04B0AE89BF059A527BDD30FF1622E01277051D`

## 存储

- 代码/测试/截图写后、文档落盘前：`.tmp/dictionary-xdif-predoc-xdisk.json`，`checked_at=2027-01-01T16:26:45+08:00`，X used **1,406,336,457 B**、D free **155,456,483,328 B**、headroom **48,082,300,928 B**；50,000,000,000 B 基线、107,374,182,400 B 底线均 OK。
- 文档/截图/证据落盘后：`.tmp/dictionary-xdif-postdoc-xdisk.json`，`checked_at=2027-01-01T16:34:11+08:00`，X used **1,406,358,499 B**、D free **155,456,458,752 B**、headroom **48,082,276,352 B**；floor/baseline OK。
- 功能推送后：`.tmp/dictionary-xdif-postpush-xdisk.json`，`checked_at=2027-01-01T16:47:39+08:00`，X used **1,407,815,374 B**、D free **155,454,963,712 B**、headroom **48,080,781,312 B**；floor/baseline OK，无新下载/安装/付费云/重打包。

## 发布回执

功能提交 `7f303cb3ea4fbd09b43a0e23880b112e0ac013c6`（父 `8ac6ff8605809a4561bcb94a78b80316bdbea054`，`docs: catalog four pure X xdif functions`，17 files changed, 414 insertions, 2 deletions）已推送并核验两端 `main` 同为此 SHA：

- Gitee：默认 SSH 首次因 Git/MSYS `couldn't create signal pipe, Win32 error 5` 失败；改用仓库既有 `.tmp/git-ssh-wrapper.cmd` 系统 OpenSSH（仅设置子进程 `GIT_SSH`）后 `git push gitee HEAD:main` 成功，`git ls-remote gitee refs/heads/main` 回读同 SHA。
- GitHub：使用仓库既有 `.tmp/github_api_push_json_decode.py` 经既有授权 GitHub Git Data API，逐 blob/树重建并核对本地树 `01ed32e927fbdfc2e2a0fb01e02e569067a4ec0b`、提交 SHA 完全一致后 `force=false` 快进 `main`，API 回读同 SHA。
- 只推 `main`；旧标签、旧 dist、`xseed 0.3.0` WIP 未动，未重新打包。收据提交 `f344c680d80bdae4aa0656c8fbf80b78119b27ce`（父 `7f303cb3ea4fbd09b43a0e23880b112e0ac013c6`，`docs: record xdif dictionary publication receipt`）已用同方式双推并核验两端 `main` 同为此 SHA，工作树干净。
- 新第一手 `xlkf.xh` 命名/阶段确认另见 ADR-0078，只登记原文与名称/角色，不改变本切片实现、借用边界或版本。

## 边界

- 只是 4 个已实现的 `xdif.xh` 源库函数的逐函数字典条目；未逐函数登记 `xalg.xh` 的 13 个函数，未收入全部关键字/头文件/函数，不是完整原始库、全部换血、G4、自举或完全独立 X Studio。
- 不改 `astdio.xh` 导出（仍 17 项 experimental descriptor）、不改默认 native/显式 cpp、不改 `lib/xdif.xh`/`lib/xalg.xh`、不改版本或旧标签/dist；`xseed 0.3.0` WIP 不动。
- 编译器种子/Tk 界面仍借 CPython/Tk，随包 CPython 标准库仍借；默认 X 编译不调用 GCC/Python。早期版本、可执行程序、没有数字证书的告知保留。
