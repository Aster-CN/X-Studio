# X v0.1.1 Beta · `dif` 推断返回／无值／重载闭环与 `double` 更名验收

日期：2026-12-29。第一署名：Aster-ded（Aster）；代码开发支持：DSH Agent。
决策：ADR-0066；软件版本仍 `0.1.1-beta`／`X v0.1.1`，语法代 `X-0.1.3`，兼容代
`M-0.1.1`，IR `xcf-ir/0.2`。这是早期版本的可执行程序，**我们没有数字证书**。

## 完成内容

- 无返回注解的值 `dif` 从带值返回推断统一类型；全裸 `ruturn` 或自然落尾为无值
  `unit`，无注解不得混裸/带值；显式返回注解保持原规则。
- `unit` 只作语句调用，不能当作值；带 `printif`/链接/uibox 的原语调用保留副作用。
- 同名 `dif` 按实参数量与精确已接通类型重载，不做隐式转换；native 用 `dfN` 唯一
  标签，cpp 用唯一函数名。返回类型不承担重载区分，旧变参求和不得混同名值返回组。
- Aster 指定 `dabou` 更名为标准词 `double`。关键字、类型、转换、词典/补全、示例、
  manifest/审计与活动文档一致；旧名 `dabou(...)` 报 XV3213，历史证据不改。

## 回归与失败

- 首轮全量 `.tmp/doulecl-full.log`：`Ran 513 tests in 227.437s / FAILED
  (failures=1, errors=3, skipped=1)`。三组 error 来自误伤 legacy `sum` 的顶层前向
  调用；修复为仅 `IRFunction` 值返回候选遵守声明行规则，保留 `IRSumFunction`
  既有兼容。native 多行字符串测试的局部变量原叫 `double`，与新保留字冲突，改名为
  `multiline_text`。另见负载下取消测试等待 0.25 s 未捕获首行输出的时序失败；该
  测试单独重跑、扩展定向与最终全量均通过，生产取消逻辑未改。
- 修复后扩展定向命令：
  `D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_xlang_dif tests.test_xlang_dif_closure tests.test_multiline_strings tests.test_studio_cancel tests.test_native_float tests.test_xlang_v013 tests.test_dictionary tests.test_astdio_audit -v`
  → `Ran 65 tests in 79.063s / OK`，日志 `.tmp/doulecl-targeted.log`，SHA-256
  `b73ee0356c1dd7686d63e4d765bb773c78e996c21c19804ebe157745033a299d`。
- 最终全量命令：
  `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`
  → `Ran 520 tests in 223.172s / OK (skipped=1)`（519 通过 + 1 既有 skip，0 失败/
  错误）。日志 `.tmp/doulecl-final-full.log`，SHA-256
  `a634753d1fb53be1c9fbcc2c4ddad93495007484c682a4dd154fa5df8b68e3c5`。
- 新增测试 `tests/test_xlang_dif_closure.py` 包含前端错误与 native/cpp 真实运行；
  显式 cpp 路径是诊断对照，默认 native-x64 是产品默认。审计相关测试通过，清单的
  17 个 native verified 导出未增未减，5 个 declared_only 未实现仍是延期项。

## 版本、存储与边界

- 文档前 `xdisk --json`：used 1,340,353,097 B；free 155,536,838,656 B；headroom
  48,162,656,256 B；quota 50,000,000,000 B；floor 107,374,182,400 B；
  ok/floor_ok/baseline_ok=true，over_baseline/experiment=false，warnings=[]。
- 未新增第三方依赖、下载、付费云或后台常驻；未重打包 `dist`、未移动旧标签、未合并
  xseed 0.3.0 WIP。默认 native 成功生成路径仍为自有 x64/PE，种子/GUI、显式 cpp 与
  C/Python 回退仍按各自借用边界标注。不是完整原始库、完全独立 Studio、G4 或自举。
