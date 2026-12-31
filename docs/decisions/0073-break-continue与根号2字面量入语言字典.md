# ADR-0073：`break`、`continue` 与 `^//` 字面量入 X Studio 语言字典

- 日期：2027-01-01
- 状态：字典与测试已落盘，完整验证通过；发布回执见证据包
- 版本：不改 `X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`
- 第一署名（理论开发者／项目发起人）：Aster-ded（Aster）；第二署名（代码开发支持）：DSH Agent

## 依据与范围

按 Aster m27298“先闭环输入输出和头文件，其余关键字、头文件、函数继续慢慢闭环写入
字典”，承接 ADR-0070/0071/0072。`break`、`continue` 的现行语义来自《定义填空录》
§57/§59 已确认口径；`^//` 为 §88–89 已确认的固定根号 2 字面量，不是通用开方或按位
运算符。这三个语言能力已在默认 native 与显式 cpp 对照中实现；本轮只把已有真实能力
纳入字典，不改编译器、AST/IR、语义、机器码或 `astdio.xh`。

## 字典内容

`xlang/dictionary.py` 新增 3 个 READY 条目，可用键 `break`、`continue`、`^//` 搜索：

- `break`：流程控制，只能单独作为最内层 `for`/`while` 循环体内语句；立即退出当前
  循环，不退出外层，也不是函数返回。示例输出 `0\n1\n2\n`。
- `continue`：流程控制，跳过最内层循环本轮剩余语句；`while` 回到条件判断，`for`
  正常步进后检查范围。示例输出 `1\n3\n4\n5\n`。
- `^//`：表达式／固定字面量，默认 `float`（binary32）约 1.41421356237；经 `floats`
  或标准名 `double` 可得到 binary64。示例输出 `1.41\n2.83\n1.41\n`。

条目总数 35→38：35 READY、3 REFERENCE。`^//` 的 `initial` 为 `#`，空白搜索时形成
新的首个折叠组；`break`、`continue` 归入字母 B、C。原 A/S 默认展开与折叠逻辑不变，
仅将旧测试对“首个分组必须 A”的假设更新为实际 `#` 在首、A 仍展开。

## 验证与边界

- 新增 `tests/test_dictionary_keywords.py` 3 条：可搜索与 READY/分类/摘要文本，以及
  三个内嵌示例经默认 `Compiler(NativeBackend())` 真编译、真运行、逐字节核对输出，
  并核对有头/无头模式。
- 合并回归 43 条通过；全量 547 条中 546 通过、1 条既有符号链接权限 skip、0 失败／错误。
  真实 Tk 字典窗口分别搜索并显示三个条目，截图在 `docs/evidence/assets/`。
- 三例不访问文件、网络或宿主 API；`for` 循环变量为普通 int（按定义在体内可改），
  `^//` 输出格式沿用当前 `printif` 两位小数口径。这里不修改、也不借此扩展这些语义。
- 本轮未实现 `andifs`、`afts`、`ifos`、`rootos`、`rtos`；审计仍为
  `native_verified=17`、`cpp_backend_only=[]`、`frontend_only=[]`、未实现上述五项。
  不把当前新增条目描述为完整原始库、统一 ABI、G4、自举或 Studio 完全独立。
- 种子/GUI 仍借 CPython/Tk；默认 native 完成的受支持 X 不调用 GCC/g++/CPython。
  旧标签、旧 `dist` 与 xseed 0.3.0 WIP 分支不动，未重打包。早期版本、可执行程序、
  没有数字证书的告知保持显著。
