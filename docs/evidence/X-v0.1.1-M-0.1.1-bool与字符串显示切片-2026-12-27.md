# X v0.1.1 Beta · bool 与字符串显示切片证据（2026-12-27）

**告知：这是早期版本；X Studio 及生成的程序是可执行程序，我们没有数字证书。** 本轮只增强既有通用关键字和显示能力，不是完整基础库、G4 或自举完成。

## 本轮范围

- 依据：Aster m17072 的逐项实核要求与已确认的 bool/显示定义（ADR-0052）。
- 默认 `native-x64` 自有机器码与显式 `cpp` 诊断后端一致支持：四种大小写布尔字面量；比较结果/`bool` 变量/字面量用于赋值、`if/ifs/while`；`printif(bool)` 字面量保拼写、动态值 `True/False`；`str(bool)` 带双引号；`str(str)` 包双引号并转义 `\`、`"`、LF、CR、TAB。混写拼写仍 `XV3206`；逻辑 `&&` 未实现。
- `astdio.xh` 仍是 `partial` 实验描述符；bool/显示是额外通用定义，导出表未增。剩余 `andifs/afts/ifos/rootos/rtos` 仍未实装，原始库不完整。

## 验证

- 新 `tests/test_bool_and_str_display.py` 6 条全过；定向基础/审计/字典/多语言 88 条、native 相关后端 56 条全过。
- 全量命令：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`（工作目录 `D:\office\X`）。
- 全量结果：`Ran 447 tests in 194.122s / OK (skipped=1)` = 446 通过 + 1 条既有符号链接权限 skip，0 failure/error。日志 `.tmp/bool-str-full-final.log`（129,576 B）SHA-256 `c853b12c5d52b7357f355b0d99519eb73343a4f35319dccf3a28d416c9670977`。
- 真实示例 `examples/x_v015_bool_str_display.x` 经默认 native CLI 构建 exit0，生成 PE 12,288 B SHA-256 `4f90264deb2356e851641261fa0e3ec4bb83d3a4c8cb8e439de04064cf2dae1c`；运行 exit0、stderr 空，九行输出依次为：`true`、`True`、`false`、`False`、`True`、`"True"`、`False`、`"a\"b\\c\n"`、`"x\ty"`。PE 系统导入仅 KERNEL32/USER32。
- 源 `examples/x_v015_bool_str_display.x` SHA-256 `30e9b14b3b8f38e4305b8892aa8662a63ad458e0a8af7896b9f8e8c5d91d97e9`。
- 审计输出：`docs/evidence/astdio-audit-bool-str-2026-12-27.json`（22,352 B，SHA-256 `c6dd60cd39525618ca041da895728cad944dc027557db0fb12d140a8abb394ef`）；29 用例、manifest 一致、native_verified 17、cpp_backend_only 空、not_implemented `[andifs, afts, ifos, rootos, rtos]`、`&&` 未实现。新增 `bool_literal_display`、`bool_computed_display`、`str_of_string_escapes` 双后端通过。

## 失败留档与边界

- 旧拒绝测试（`str("a")` 报错、合法 bool 字面量当反例）已按新确认口径更新；非法字面量拼写用混写验证，整数条件错误用 `while 1`。
- 初版探针混写 `TrUe/FALSE` 被拒符合定义。未修机器码实证不支持的问题；不扩未定控制字符转义。软件/正式语法/兼容/IR 版本、旧标签与旧 `dist` 未改，本轮未重打包；`xseed 0.3.0` WIP 保留未暂存。
- 存储：写文档前快照 `.tmp/bool-str-pre-doc-xdisk.json`（2026-12-27T20:50:48+08:00）：X used 1,124,134,914 B、D free 188,260,229,120 B、headroom 80,886,046,720 B，floor/baseline OK。文档后与推送后读数见账本/回执。
- 文档后快照 `.tmp/bool-str-postdoc-xdisk.json`（2026-12-28T09:39:35+08:00）：X used 1,124,293,800 B、D free 179,133,829,120 B；推送后 `.tmp/bool-str-postpush-xdisk.json`（2026-12-28T09:41:55+08:00）：X used 1,124,769,871 B、D free 179,133,292,544 B，floor/baseline OK。
- 提交/推送：`e4cb72264f58cdb1f12f96515ca1ffa07ee6a388` 已推 GitHub `origin` 与 Gitee `gitee` 的 `main`，两端 `ls-remote` 同 SHA；旧标签/包不动。

见 [ADR-0052](../decisions/0052-bool字面量与字符串显示切片.md)、[审计 JSON](astdio-audit-bool-str-2026-12-27.json)。
