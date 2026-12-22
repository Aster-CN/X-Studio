# xseed 0.1.0 · 独立原生编译种子首片（2026-12-22）

**告知：这是早期实验；xseed 与生成的程序都是 Windows 可执行程序，没有数字证书。**
本证据只支撑 ADR-0038 的有限子集，不支撑“X Studio 已完全独立化”或“X 已自举”。

## 范围与归属

- 新增 `seed/xseed.c`（纯 C 独立种子）、`examples/xseed-basic.x`、`seed/README.md`、
  `tests/test_xseed.py`。不改 `xlang` 默认流程/X Studio。
- 种子构建：借本机既有 GCC 16.2.0；种子自身链系统 UCRT。编译 X 与运行产物：
  不调用 Python/GCC/汇编器/链接器/Studio，不嵌 CPython/CRT，产物只导入 KERNEL32。
- 支持顶层整数变量、有界 int 字面量/表达式四则与一元负号、printif整数或直接字符串；
  不含控制流、函数/dif、字符串变量、`loint`/浮点、C/Python。详见 ADR-0038/seed README。

## 实际命令与结果

构建种子（仅在制造种子时用 GCC）：

```powershell
$env:PATH = 'D:\Dev\C-MSYS\ucrt64\bin;' + $env:PATH
& gcc.exe -std=c11 -O2 -Wall -Wextra -Werror seed\xseed.c -o .tmp\xseed-build\xseed.exe
Copy-Item .tmp\xseed-build\xseed.exe dist\xseed-0.1.0-slice-win64.exe -Force
& .\dist\xseed-0.1.0-slice-win64.exe build .tmp\xseed-build\basic.x -o .tmp\xseed-build\basic.exe
& .\.tmp\xseed-build\basic.exe
```

- 种子生成器报告：`xseed: wrote ...basic.exe (637 bytes code, 226 bytes rdata, no Python/GCC/assembler invoked)`。
- 产物真实运行 exit0，stdout 原始四行：`42`、`hello from xseed`、`24`（每行 LF）。
- `seed\xseed.c` SHA-256 `637721562a91408a10b5c07bae4695a6c5d2dc93f78e40ac4a3925d4178be253`。
- `dist\xseed-0.1.0-slice-win64.exe` 66,695 B SHA-256 `320aebe5619ba1f5dfa9eff879f786559b716174c3d76a779808c49399491391`。
- `tests\test_xseed.py` SHA-256 `f7dd68810e03f745f8016a37c4432d3de2834bf03ce33df74737ad7ed1131b60`。
- 示例产物 `.tmp\xseed-build\basic.exe` 2,048 B SHA-256 `870267672e952b92afb72599c12c72c58c1626e712edacb4d1ea5c51fc77e19d`（不入 Git）。

## 回归与导入核验

- 种子专项：`D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_xseed -v`
  → `Ran 8 tests in 2.573s / OK`。测试把 `xseed.exe` 的编译输入/产物放 `.tmp`，再在
  PATH 仅系统目录的隔离子进程运行；覆盖优先级/有符号除模、UTF-8/转义、边界精确值、
  运行期溢出保留先前输出并 exit4、除零、非法源码无产物、CRLF/注释/可选头、PE 导入。
- 全量：`python -B -X utf8 -m unittest discover -s tests -v`
  → `Ran 378 tests in 99.890s / OK (skipped=1)`；377 通过、1 既有 skip、0 fail/error。
  完整日志 `.tmp\xseed-full.log`，SHA-256 `a0c928dfb6001700f3821cc0cd4fc7fc022a693e7a5fd230e77bba7cc5d9d47b`。
- `objdump -p dist\xseed-0.1.0-slice-win64.exe`：种子本身导入 KERNEL32 与系统
  api-ms-win-crt；`objdump -p .tmp\xseed-build\basic.exe`：仅 KERNEL32.dll，
  ExitProcess/GetStdHandle/WriteFile；产物无 UCRT/CPython 导入。说明：导入表只证明
  所列依赖，不证明所有恶意输入安全或语义完整。

## 失败留档

1. 种子首次构建：未使用 helper 警告、错误字符串长度越界；删未用 helper、用 strlen。
2. 产物首跑 0xC0000005：jcc 第二 opcode 误加 0x80；改为直写合法 opcode。
3. 第二跑 0xC0000005：IAT 清零循环覆盖前三 thunk；删冗余循环，rdata 本已零初始化。
4. 新回归首跑2断言期待旧文案，实际 `integer literal exceeds int range` /
   `xseed-0 variables are integer-only`；校测试期望（未放宽编译器）后全过。
5. 源码头注释把字符串字面量输出误称 string variables；改为事实描述并重编种子。

## 存储与边界

- 构建前 `tools\xdisk.py --need 4MB --json` 在 `.tmp\xseed-build\preflight.json`；
  最新实测（2026-12-22T13:47:51+08:00，写入文档前）：X used **937,945,026 B**，
  D free **184,300,326,912 B**，headroom **76,926,144,512 B**；ok/floor_ok/baseline_ok=true，
  无实验/超基线/告警。写入文档后收尾值见 JSON `closing_disk`/账本。
- 无新下载/安装/第三方包/付费云端；只用仓内已有 Python、GCC、工具，全部写入 X 内。
- 仍是早期版本/可执行程序/无数字证书；不称完整 X、自举、G4、统一 ABI、全部去宿主或 Studio 独立化完成。

## 发布回执（2026-12-22 13:55 +08:00）

- 代码/文档提交 `aa9c5b435e6e6c39aea6972402fde19d8b365289` 已推 GitHub `origin` 与 Gitee `gitee` 的 `main`，两端 `ls-remote` 均为该 SHA。
- 旧标签未移动：两端 peel 后 `v0.1.0-beta` 指向 `bffa87cccad367939f233cbca9ddc54b4ac45766`、`v0.1.1-beta` 指向 `b8616d83ea6a77994795ffa1157fe3d915c7b1df`；未建新标签。
- 推送后 `tools\xdisk.py --json`（`.tmp\xseed-build\closing-xdisk-push.json`，2026-12-22T13:55:50+08:00）：X used **938,368,075 B**、D free **184,299,851,776 B**、headroom **76,925,669,376 B**；ok/floor_ok/baseline_ok=true、无告警/超基线实验。仅本仓代码/文档/截图/Git对象，无下载/新包/付费API/后台常驻；回执随后以 docs 提交同步。
