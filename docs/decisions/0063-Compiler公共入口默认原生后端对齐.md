# ADR-0063：`Compiler()` 公共入口默认原生后端对齐

- 日期：2026-12-29
- 状态：已实现、回归通过，待发布回执
- 触发：Aster m23990「先闭环出第一代完整基础库」与既有“默认 X 走自有 native-x64”口径的落实审计
- 署名：Aster-ded（Aster）为理论开发者／项目发起人；DSH Agent 为代码开发支持

## 发现的真实缺口

命令行 `xlang check/build/run` 与 X Studio 已经显式注入自有 `NativeBackend`，但库的
公共入口 `xlang.driver.Compiler()` 在省略 `backend=` 时仍静默选择旧的
`CppBackend`。因此嵌入 Python 的调用者或按公共 API 写的新代码会误走借 g++ 的映射，
并观察到旧的 checked 算术，而不是正式默认的原生闭环语义；即使文档说“默认
native”，这个构造入口仍与产品路径不一致。它不是语法或函数定义缺口，不靠发明
新语义补齐，而是第一代闭环复验中发现的后端选择错误。

## 修改

- `xlang/driver.py: Compiler.__init__` 的 `backend is None` 分支改为延迟导入并
  创建 `NativeBackend()`；显式 `Compiler(CppBackend())` 仍然可用，不删除旧后端。
  无新依赖、无新语言关键字/导出、无 IR/PE/映射格式改变。
- 既有历史测试中确为“检查 C++ 文本输出／旧 checked 后端”的用例显式传
  `CppBackend()`：`tests/test_xlang.py` 的 frontend 文本映射与 legacy NativeXTests、
  `tests/test_xlang_dif.py: DifNativeTests`、`tests/test_xlang_v013.py: X013Tests`。
  这不是放宽断言，只是给旧口径标清注入后端；新默认路径另加测试。
- `tests/test_native_backend.py` 新增
  `test_compiler_without_backend_uses_native_default`：断言 `Compiler().backend`
  是 `NativeBackend`，并实际 `build_text(..., "default-compiler.x", ...)` 生成、
  运行 PE，退出0、stderr空、stdout `native-default\n`。

## 边界

- 此处只说公共 `Compiler()` 构造默认与已声明的默认 CLI/GUI 对齐；它不把 C/Python
  显式借用回退改成 native，不把 `xcf` 旧兼容接口或测试中显式 `CppBackend` 删除，
  也不宣称显式 cpp 与 native 的闭环语义 parity 已完成。
- 编译器种子及 X Studio/Tk 界面仍借用 CPython/Tk；受支持 X 的 native-x64
  生成与执行不调 GCC/g++/CPython。仍非完整标准库、全后端等价、Studio 完全
  独立、G4 或自举；版本仍 `X v0.1.1 Beta`／`X-0.1.3`／`M-0.1.1`／`xcf-ir/0.2`。

## 验证与失败留档

- 初改后只跑四个 legacy 模块，79 条中10条失败：它们默认用 `Compiler()` 期待
  `xrt_*` C++ 文本或旧 checked 溢出；逐项标注 `CppBackend()` 后复跑，只剩
  `test_x011_comments...` 把 native 机器码当文本做 `assertIn(str, bytes)`，
  已让其调用显式 `CppBackend().emit(module)` 完成历史文本检查。
- 最终定向：`tests.test_native_backend` 8/8 OK（1.185s），log
  `.tmp/default-native-targeted.log` SHA-256 `ce97bec461686a66252f645050f4ed75f23e747f27cc037dee1e27dfb6eaba45`。
- 最终全量：**507 条中506通过、1条既有符号链接权限skip、0失败/错误**；
  `Ran 507 tests in 358.696s / OK (skipped=1)`，纯UTF8日志
  `.tmp/default-native-full.log` SHA-256
  `4f8d9b5fa64561641778bd292f353e56645ebc661c5c6d4c547fbddaac779394`。
- 公共 API 直读 `type(Compiler().backend).__name__` 为 `NativeBackend`、
  `backend.info.name` 为 `native-x64`。完整命令、失败轨迹、存储快照见
  `docs/evidence/X-v0.1.1-M-0.1.1-Compiler默认原生入口对齐-2026-12-29.md/.json`。

## 为什么这不是“第一代库全部完成”

本轮只修真实入口不一致；`astdio.xh` 17 个已实装导出和 `declared_only` 5 项
各自延期状态没有变化，前者的真实行为和边界已由逐切片证据支撑；完成度仍须按
定义口径逐项审计，不能因为一个默认修正就宣布整个原始库、三语言协作或独立化 G4。
