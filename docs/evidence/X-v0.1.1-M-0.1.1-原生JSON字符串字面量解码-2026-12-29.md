# X v0.1.1 Beta · 原生 JSON 字符串字面量解码首片（2026-12-29）

- 结论：默认自有 `native-x64` 新增额外通用内建 `json.decode_string(str) -> str`，完成严格 JSON 字符串字面量解码并实测；这是通用 JSON 的字符串反序列化最小片，不是完整 JSON 库、完整原始库、G4 或 Studio 独立化。
- 署名：第一署名/理论开发者 **Aster-ded（Aster）**；代码开发支持 **DSH Agent**。
- 版本不变：`X v0.1.1 Beta` / `X-0.1.3` / `M-0.1.1` / `xcf-ir/0.2`；旧标签/旧 dist 不动，xseed0.3.0 WIP 留在独立分支。

## 实现范围

- `xlang/sema.py`：`json.decode_string` 加入额外通用 JSON 内建；恰好一个 `str` 参数，返回 `str`；arity/类型错误为已有 `XV3210`/`XV3215`。
- `xlang/backends/native.py`：直接编码 `rt_json_decode_string` + `rt_json_hex4`，生成/运行不调用 CPython、GCC、g++、C 库或宿主 JSON，不引入第三方包。显式 `cpp` 后端 unsupported，不静默回退。
- 语法/语义边界：输入是一个完整的 RFC 8259 JSON 字符串字面量，可有外围 JSON 空白（空格/tab/LF/CR）；支持 `\" \\ \/ \b \f \n \r \t` 与 `\uXXXX`；高代理必须紧跟低代理并合成一个标量输出四字节 UTF-8；孤立/错配代理、裸控制字节、未闭合、非法转义、尾随其他文本均运行期 `XNAT07` exit4、无部分输出；有效 `\u0000` 被保留并按长度计；raw UTF-8 仅复制，依赖 X str 的合法不变式。输出从 arena 一次分配，失败不回收；输出字节数不超过输入总长。
- 与 `json.valid` 的有意差异：`json.valid` 只验证 `\uXXXX` 四位 hex 语法，不检查代理配对；`json.decode_string` 检查并解码代理。此差异已写入字典与测试，避免把语法验证误当 Unicode 语义。
- 字典/审计：`xlang/dictionary.py` READY 总数由 27 增至 28，新增额外通用 JSON 条目不计 astdio 导出；`tools/audit_astdio.py` 加入解码用例及 extra definition；未新增 `astdio.xh` 导出，仍 `partial`。

## 验证

- 定向最终：`D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_native_json tests.test_dictionary tests.test_astdio_audit` → `Ran 43 tests in 57.202s / OK`，exit0；日志 `.tmp/json-decode-targeted-final.log` SHA-256 `FC7DC223ADB8F4445A283C5B25A22F32CA9EC1AC9F364C83BCD31C00D2228155`。
- 全量最终：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v` → `Ran 484 tests in 250.775s / OK (skipped=1)`，即 483 通过 + 1 既有 skip、0 失败/错误，exit0；日志 `.tmp/json-decode-full.log` SHA-256 `1830FDF7734AC68B61D27B02E379EB5798867716F0F5C7ABE4AD6045C0502022`。
- `tests/test_native_json.py` 共 20 条（新增 NativeJsonDecodeStringTests 6 条）：对 Python stdlib json 只作测试 oracle，覆盖转义/控制/Unicode/代理上下界/外围空白/大输入/24 种畸形错误/类型与 arity/cpp 拒绝/64 组固定种子随机差分；结果与退出码/无部分输出均实测。
- 审计最终：`tools/audit_astdio.py --workdir .tmp/astdio-audit-json-decode --json .tmp/astdio-audit-json-decode-2026-12-29.json` exit0；落盘 `docs/evidence/astdio-audit-json-decode-2026-12-29.json` SHA-256 `DD6A703B3B6A8E21E501BB386BCE118B18356100B24DFA74A06A022FD504AA8A`。39 cases、manifest一致、native_verified17、cpp_backend_only[]、frontend_only[]、not_implemented [`andifs`,`afts`,`ifos`,`rootos`,`rtos`]、extra_definitions 含 `json.decode_string: native_verified`；解码用例 native stdout `hello\n` passed，cpp unsupported。
- 示例：`examples/x_v015_json_decode_string.x` 默认 native build 成功；PE 16,384 B，SHA-256 `42B62F50AFFC430BFF66DB6211DE56BA18C8D164AC30140C90FD3E4B2EF71467`；exit0、stderr空，stdout 21 字节 hex `417374657209e4b8adf09f98800a380a547275650a`，即 `Aster<TAB>中😀<LF>8<LF>True<LF>`；stdout SHA-256 `68A73F15FB354F709DE84C9EBF171474EDC8659231F957980ECE86812890FEF0`。示例验证了原始 tab 保留、`\u4e2d` 解码为“中”、代理对合成 😀、`len(str)` 按码点计得 8、`json.stringify` 回环可再次通过 `json.valid`。
- 结构化证据：同名 JSON `X-v0.1.1-M-0.1.1-原生JSON字符串字面量解码-2026-12-29.json` 由 `json.loads` 复读成功；记录实现/测试/失败留档/审计哈希/示例/存储及发布字段。推送后以其中的 `release` 字段与本文回执补记最终 SHA。

## 失败与修复留档

- 初版 `rt_jds.not_high` 的分支条件反向，导致错误接受孤立低代理并拒绝 `U+FFFF`；改为仅 `>0xDFFF` 进入编码，孤立 `DC00–DFFF` 一律失败后通过。
- 随机差分测试初版用 `ensure_ascii=False` 却以 ASCII 编码非 ASCII 样本，是测试代码失败；改 UTF-8 后 64 组全过。
- 初版字典/测试期望把 raw U+007F 误列非法，并把代理对解码结果长度误写为 1；按 RFC 8259 与 X `len(str)` 码点口径修正为合法 raw DEL、长度 2。
- shell 引号被剥导致的无效输入探测是调用方式问题，改用 Python 以 bytes 传参后确认运行时正常。

## 存储与边界

- 写文档前 `tools/xdisk.py --json`（2026-12-29T12:36:31+08:00）：D free **155,617,390,592 B**、headroom **48,243,208,192 B**、X used **1,260,824,839 B**、quota 50,000,000,000 B、floor 107,374,182,400 B；ok/floor_ok/baseline_ok=true、over_baseline/experiment=false、reasons/warnings=[]。
- 写文档/证据后 `tools/xdisk.py --json`（2026-12-29T12:41:57+08:00）：D free **155,630,759,936 B**、headroom **48,256,577,536 B**、X used **1,247,495,321 B**，其余口径同样 OK；X used 较写前低来自临时测试文件清理，不能当作文档净减少。
- 仅在 `D:\office\X` 写代码/测试/文档/仓内临时产物；无新下载、安装、第三方包、付费云或后台常驻，不改 AsterAI/系统盘。
- 仍未实现：对象/数组/数字/`true/false/null` 的完整解析、字段/值访问、数字转换、完整序列化、格式化、X 风化；没有全面恶意输入/资源审计。`andifs/afts/ifos/rootos/rtos` 五项仍只登记/后续，基础原始库仍不完整，不能称完全独立化/G4/自举。生成器/GUI仍借CPython/Tk，C/Python兼容回退边界不变。保留早期版本、可执行程序、没有数字证书的告知。
