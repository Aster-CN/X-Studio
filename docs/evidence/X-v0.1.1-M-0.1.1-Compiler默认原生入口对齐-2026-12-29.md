# Compiler 公共入口默认原生后端对齐 · 证据包

- 日期：2026-12-29；授权目标：Aster m23990 先闭环第一代基础库，保持默认原生 x64
- 结论：`xlang.driver.Compiler()` 省略 backend 时不再误选 CppBackend；显式 cpp 保留。
- 版本不变：`X v0.1.1 Beta`／`X-0.1.3`／`M-0.1.1`／`xcf-ir/0.2`；旧标签、旧 dist 不动。

## 1. 实际修改

| 文件 | 修改 |
|---|---|
| `xlang/driver.py` | `backend is None` 从延迟创建 CppBackend 改为 NativeBackend；显式参数路径不动 |
| `tests/test_native_backend.py` | 新增默认入口断言及实际编译运行 pe 的回归（共8条） |
| `tests/test_xlang.py` | 三处确需 C++ 文本/legacy checked 的断言显式 `CppBackend`；NativeXTests 历史套件显式注入 CppBackend |
| `tests/test_xlang_dif.py` | DifNativeTests 显式 CppBackend；前端测试仍可直接 Compiler() |
| `tests/test_xlang_v013.py` | X013Tests 显式 CppBackend，保留旧 checked 溢出期望 |

无新第三方包、下载、工具链安装、网络服务、后台驻留。只写 `D:\office\X`。

## 2. 失败留档与修正

1. 改生产代码后直接运行 `test_xcf test_xlang test_xlang_dif test_xlang_v013`：
   `Ran 79 tests ... FAILED (failures=10)`，log `.tmp/default-native-probe.log`。
   原因不是放宽测试：这些历史断言找 `xrt_*` C++ 文本或期待旧 checked 溢出，
   默认入口却自然走原生闭环。将历史测试显式标记 CppBackend。
2. 第二遍加入新默认测试后仍一条失败：
   `test_x011_comments_recommended_delimiters_and_strings` 对 native `emit()` 的
   bytes 做字符串包含断言；历史 C++ 文本语义应调用 `CppBackend().emit(module)`。
   修正后不改变核心断言。
3. 最终全量 OK；旧断言未删除或用宽松匹配掩盖。

## 3. 最终运行证据

### 公共默认直读

```text
NativeBackend native-x64
```

### 定向

```text
D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_native_backend -v
...
test_compiler_without_backend_uses_native_default ... ok
...
Ran 8 tests in 1.185s
OK
```

日志 `.tmp/default-native-targeted.log` SHA-256
`ce97bec461686a66252f645050f4ed75f23e747f27cc037dee1e27dfb6eaba45`。

### 全量（纯 UTF8 日志，后台完成 exit0）

```text
Ran 507 tests in 358.696s
OK (skipped=1)
```

506通过、1既有skip、0失败/错误；`.tmp/default-native-full.log` 149226B，
SHA-256 `4f8d9b5fa64561641778bd292f353e56645ebc661c5c6d4c547fbddaac779394`。

## 4. 语义/边界

- 只改公共 `Compiler()` 默认后端选择，没有改语法、类型、IR、机器码或库导出；
  默认受支持 X 现在在库入口也直接 NativeBackend，不静默回退旧 C++ 映射。
- `Compiler(CppBackend())`、测试及诊断明确显式 cpp 路径仍在，不是删除历史后端；
  显式 cpp 旧 checked 行为未声称与 native 闭环 parity。
- C/Python 兼容借用回退、编译器种子、X Studio/Tk 仍如旧借宿主；这不等于
  完整基础原始库/G4/Studio 完全独立/自举。早期版本、可执行程序、没有数字证书
  的显著告知保留。

## 5. 存储（文档写入前，2026-12-29）

`xdisk.py --json`：used **1,318,623,190 B**，free **155,558,916,096 B**，
headroom **48,184,733,696 B**，quota 50,000,000,000 B，
floor 107,374,182,400 B；ok/floor_ok/baseline_ok=true，warnings=[]。
原始 `.tmp/default-native-predoc-xdisk.json`（PowerShell重定向为UTF-16）。
文档后与推送后快照追加到账本/JSON回执。

## 6. 发布回执

- 功能提交 `4e99d95b790c44b7ed9321840aec16b4d16a087b` 已推 GitHub `Aster-CN/X-Studio` 与 Gitee `Aster-home/X-Studio` 的 `main`；Gitee `ls-remote` 与 GitHub Contents API 均回读同 SHA；旧标签未动、旧 dist 未重打包、xseed0.3 WIP 未触碰。
- 推送后 xdisk：used **1,315,658,475 B**，free **155,561,795,584 B**，headroom **48,187,613,184 B**；quota 50,000,000,000 B、floor 107,374,182,400 B，ok/floor_ok/baseline_ok=true，warnings=[]。
