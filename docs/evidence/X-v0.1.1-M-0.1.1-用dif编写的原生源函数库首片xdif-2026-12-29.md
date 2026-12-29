# X v0.1.1 Beta · 用 `dif` 编写的原生源函数库首片 `xdif.xh` 验收证据

- 日期：2026-12-29
- 决定：`docs/decisions/0067-用dif编写的原生源函数库首片xdif.md`
- 状态：实验首片已实现；默认 native-x64 与真实 X Studio 实跑通过；功能提交及推送回执见文末
- 版本：`X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`，旧标签、旧 `dist`、`xseed 0.3.0` WIP 不动；未重打包

## 1. 交付内容

- `lib/xdif.xh`：第一份由 X 自身 `dif` 编写的实验源函数库，仅 4 个普通函数：
  `x_abs(int)->int`、`x_gcd(int,int)->int`、`x_repeat(str,int)->str`、
  `x_clamp(int,int,int)->int`。没有新关键字、内建、宿主函数或 `astdio.xh` 描述符导出。
- `examples/xdif_native_library.x`：显式 `#xiflook<xdif.xh>`，调用上述四函数并输出五行。
- `xlang/basiclib.py`：允许的源库名只有 `xdif.xh`（2 MiB 上限），读取 `lib/` 内含 UTF-8/BOM
  文本；未登记的第三方库或名字仍拒绝。默认 `astdio.xh` 继续由原加载路径处理。
- `xlang/parser.py`：仅显式出现的源库进入普通自有 Parser；库内只可含 `dif`，否则 `XV1014`。
  保持主程序 `mode/source`，不提供动态库加载、模块搜索路径或链接器。
- `xlang/sema.py`：在 `function_sources` 记录来源；库函数来自不同源文件，可在调用方
  顶层使用；同文件顶层前向调用仍 `XV3213`。重复函数名继续走已有重载/冲突检查。
- `tests/test_dif_source_library.py`：7 条定向回归（见下）。

## 2. 真实编译、输出与归属

未使用任何宿主语言生成该 X 库的函数或示例程序。库源码是 `lib/xdif.xh`，默认后端为
`native-x64`；`mock.patch("subprocess.Popen", side_effect=AssertionError(...))` 下前端与
`NativeBackend.build` 仍成功生成可执行文件，证明构建路径没有启动外部编译器。

命令：

```powershell
D:\Dev\Python\python.exe -B -X utf8 -m xlang build examples\xdif_native_library.x -o .tmp\xdif-native-library.exe
.\.tmp\xdif-native-library.exe
```

- CLI 输出：`BUILT ... (17408 bytes, backend=native-x64, console)`；样例 stdout 17 B：
  `9\n6\n6\nababab\n100\n`，十六进制 `390a360a360a6162616261620a3130300a`，SHA-256
  `d1572429d444718e8a0cbd1d4d5c5dc9df391120e5bb2bbbab57bc3c71481a68`；
  returncode 0、stderr 0 B。
- 生成的 PE：`.tmp\xdif-native-library.exe`，17,408 B，SHA-256
  `08a75a2feaa74d020c2eb72a84adeb9b0200dd2b12abe308c6751f75fd91a556`。
- 真实 Tk `XStudio`：打开 `examples/xdif_native_library.x` 后触发运行，输出面板确认为
  “自有前端”“自有原生后端边界 · IR → x86-64 机器码 → PE64”“未调用 g++、GCC 或 Python
  宿主编译 X”“已生成原生 PE 17,408 bytes”“运行成功”、`进程退出码 0 · 0.47 s`，并显示
  同样五行。编辑器标题徽标显示 `有头 · X头 · astdio.xh, xdif.xh`。
- 界面捕获：`docs/evidence/assets/XStudio-xdif原生函数库-2026-12-29.png`，1400×900、
  257,398 B、SHA-256 `f925c9295d60ac18e32df40fa69ade8ca0e15fe400448ab3dc385b0a8c8da45c`。

## 3. 定向与全量回归

新增 7 条：白名单显式 header；库文本只由 `dif` 构成；native 构建与隔离结果；
`subprocess.Popen` 被 mock 为抛错仍可构建运行；不写 header 时未知函数 `XV3213`；
同文件顶层前向调用仍 `XV3213`；重名 `XV3103`；库内顶层语句/嵌套头 `XV1014`。

第一次目标运行 7 条中 1 ERROR：测试误读 `IRFunction.span`（该 IR 对象无此属性），
改为断言已编译 IR 的函数名称序列后重跑通过；不是编译器行为失败。定向最终：
`Ran 7 tests in 0.506s / OK`。

全量命令：

```powershell
D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v *> .tmp\xdif-source-library-full.log
```

结果：`Ran 527 tests in 227.201s / OK (skipped=1)`——526 通过、1 既有符号链接权限 skip、
0 失败/错误；日志 156,026 B、SHA-256
`b34b2f4e749d22f30542851ccaf1323c340bb144d7c43b19a900e57688cff351`。
相比上一基线 520 条单 skip，新增 7 条全部通过。

## 4. 边界、失败与未冒充事项

- 首片函数是普通 `dif` 源码库，不是内建；仅允许仓库内 `xdif.xh`，非通用第三方库、
  模块命名空间、预编译二进制、`.xc/.xd` 交付或 ABI。函数算法依赖既有整数/字符串
  运行语义；大计数 `x_repeat` 仍会受 arena 资源上限限制；不宣称恶意源码安全审计。
- 非法库格式与未知/非白名单库明确报错，不静默加入 `astdio.xh` 或 cpp 导出。
  后端仍是默认 native 受测；显式 cpp 与 C/Python 兼容回退历史边界不变。
- `astdio.xh` 仍为 `partial`：17 个当前声明原生导出实测通过，`andifs/afts/ifos/rootos/rtos`
  五项登记延期；不把 `xdif.xh` 四函数算入原始库导出，也不借此称原始库完整/G4。
- 编译器种子与 Tk GUI 仍借 CPython/Tk；上游源码 X 只是本轮 authored library，
  不等于编译器本身已用 X 重写或完成技术自举。未新增第三方向量包、下载或系统工具链更改。
- 早期版本/可执行程序/没有数字证书的显著告知不变。未刷新便携包，因此旧包不包含本切片。

## 5. 发布记录

- 功能提交：`b17da253e10e085cdb8d7210bc5752b262e3f95d`（`feat(native): compile first X-authored dif source library xdif`）。提交前 `git diff --cached --check` 通过；提交只包含本轮代码、库、示例、测试、截图、ADR、证据及现势文档，不含旧 `dist`/标签或 `xseed0.3.0` WIP。
- 实际推送并回读：Gitee `git ls-remote gitee refs/heads/main` = `b17da253e10e085cdb8d7210bc5752b262e3f95d`；GitHub 通过既有授权 API 路径提交并回读 `github_main` 同 SHA。两端父提交均为 `7f4845f00def1e911200d9ac6b048fe8240add32`，旧标签未动。
- 推送后 `tools/xdisk.py --json` 快照 `.tmp/xdif-postpush-xdisk.json`（2026-12-29T22:21:42+08:00）：X used **1,343,248,629 B**、D free **155,533,729,792 B**、headroom **48,159,547,392 B**；quota50,000,000,000B/floor107,374,182,400B；`ok/floor_ok/baseline_ok=true`、`over_baseline/experiment=false`。账本追加回执后以提交本身及最终工作树状态为准；不改旧标签/旧包，不称已重打包。
- 功能推送回执提交的文件只用于把本证据/JSON/账本/历史的实际回执落盘；回执提交 SHA 从本地 `git log` 查询，不能把其自身写进同一提交的 blob 中循环引用。
