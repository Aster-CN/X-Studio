# X v0.1.1 Beta · `ruturn` 与 `dif` 推断制入 X Studio 字典

- 日期：2027-01-01
- 决策：ADR-0074
- 状态：已实现并验证；发布回执待补
- 版本：X v0.1.1 Beta / 软件 `0.1.1-beta` / 语言 X v0.1.1 / 语法代 `X-0.1.3` / 兼容代 `M-0.1.1` / IR `xcf-ir/0.2`

## 切片与边界

按 Aster m27298 的逐步入典要求，本轮将已经由 parser/sema/native 实现并实测的
`ruturn` 返回关键字补成独立 READY 条目，并修正 `dif` 条目中“无返回值/无重载”的
过期陈述。仅改 `xlang/dictionary.py`、测试与文档；不改 lexer/parser/sema/AST/IR、
default native 或显式 cpp 后端、运行时、`astdio.xh` 导出、版本或旧标签。旧 `dist`
和隔离的 xseed0.3.0 WIP 均未触碰，未重新打包。

## 实际修改

- `xlang/dictionary.py` 新增 READY key `ruturn`，初始分组 `R`，分类 `函数`：
  - summary：唯一返回关键字，带值返回或裸 `ruturn` 提前结束无值函数；`return`/`rututn` 均非法。
  - syntax：`ruturn 表达式`、裸 `ruturn`、有值调用可进入表达式、无值调用只能独立成句。
  - example（headed）：`twice(n: int) -> int` 用 `ruturn n + n`；`note(n: int)` 无返回注解，
    对负数先 `printif("negative")` 再裸 `ruturn`，其余输出 `nonnegative`；主体调用
    `printif(twice(7)); note(-1); note(2)`，期望 `14\nnegative\nnonnegative\n`。
  - notes：带值类型须一致、每路返回；无注解推断同一带值类型或无值 `unit`，不能混用裸/
    带值返回；`unit` 不能当值；当前显式 `-> void` 报 XV3104，不是可用语法；裸 `ruturn`
    不能位于顶层/函数体外；有值函数内仍暂禁输出及链接副作用。
- 修正 `dif` 条目：tagline 加“无值函数 / 参数重载”；summary 添加无注解推断/unit/重载；
  notes 新增 unit 与精确参数类型重载说明，删除“无返回值”过期陈述，保留“这不等同于
  完整 dif”。仍注明没有默认参数、前向调用、互递归/闭包等。
- `tests/test_dictionary.py` 字典总数断言 38→39；新增 `tests/test_dictionary_ruturn.py` 3 条。
- 总数变为 39：**36 READY + 3 REFERENCE**；仍不是所有关键字/函数/头文件已入典，更不是
  完整原始库或完全独立 Studio。

## 定义与实测核对

- 权威定义原文见 `docs/specs/X-定义填空录-v0.1.md` §90（`ruturn` 为唯一关键字、有值路由
  与无值/自然落尾推断、`unit` 限制、重载）；实现查 `xlang/parser.py`、`xlang/sema.py`
  及既有 `tests/test_xlang_dif_closure.py`，不是依据 C/Python 直觉。
- 新测试读取 READY 条目，真实调用 `Compiler().frontend(entry.example)` 检查 headed、函数
  返回类型 `int` 与 `unit` 的 IR；随后以 `Compiler(NativeBackend()).build_ir` 生成 PE 并
  执行，exit0、stderr 空、stdout `14\nnegative\nnonnegative\n`。
- 负例覆盖：`return`/`rututn` → XV2001；顶层裸 `ruturn` → XV3400；有值函数缺返回路径
  → XV3401；无注解混用裸/带值 → XV3409；显式 `-> void` → XV3104；将 unit 调用赋给
  变量 → XV3215。它们和字典说明一致。

## 验证

- 新/旧字典定向：
  `D:\Dev\Python\python.exe -B -X utf8 -m unittest tests.test_dictionary_ruturn tests.test_dictionary tests.test_dictionary_keywords -v`
  → `Ran 24 tests in 5.239s / OK`（3 新 + 21 既有）。
- 全量：
  `D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`
  → `Ran 550 tests in 227.541s / OK (skipped=1)`：549 通过、1 既有 skip、0 失败/错误。
  日志 `.tmp/ruturn-full.log`，SHA-256
  `5de92976472d41f106b366e90bc73593ce41a2c806bdb4b64d64c57ae55bc1f4`。
- 新审计 `tools/audit_astdio.py --workdir .tmp/astdio-audit-ruturn --json .tmp/astdio-audit-ruturn-2027-01-01.json`
  exit0；42 个例中默认 native 验证 17 导出、cpp_backend_only/frontend_only 均空、
  not_implemented 为 `andifs/afts/ifos/rootos/rtos`，manifest_check.passed=true。
  归档 `docs/evidence/astdio-audit-ruturn-2027-01-01.json`，SHA-256
  `f029461065e3f75b50a8e489a75efed3b12a9f7139dee4eb84dc8127acf4c225`。
- 真实 Tk X Studio 字典截图：搜索 `ruturn`，`selected=ruturn`、`search=ruturn`，
  `visible=[ruturn,dif,link,for]`；右上 **36 个本版可用 · 3 个边界/路线**。资产
  `docs/evidence/assets/dictionary-ruturn-2027-01-01.png`，SHA-256
  `663d7ffeafd25bf796c2068004626e64ccb02338d14fe5bbabd1d869098cd656`。

## 存储与回执

- 写文档前 `tools/xdisk.py --json`（`.tmp/ruturn-predoc-xdisk.json`，checked_at
  `2027-01-01T14:46:50+08:00`）：X used **1,399,298,016 B**，D free **155,463,831,552 B**，
  headroom **48,089,649,152 B**；quota 50,000,000,000 B / floor 107,374,182,400 B；
  ok/floor_ok/baseline_ok true，warnings=[]。写后和推送后快照随收据追加。
- 功能提交与收据提交、GitHub/Gitee `main` SHA 见同名 JSON 的 `release` 字段或后续回执。
  只写 `D:\office\X`，未下载/安装依赖、未付费云、未改 AsterAI/系统工具。
- 早期版本、可执行程序、没有数字证书；默认 native 受支持 X 不调用 GCC/CPython 生成或运行，
  X Studio 种子/Tk 仍借 CPython，C/Python 兼容回退借用边界及旧标签/旧 dist/xseed WIP 保持。

- 写后快照（2027-01-01T14:53:26+08:00，`.tmp/ruturn-postdoc-xdisk.json`）：X used **1,399,646,702 B**、D free **155,463,475,200 B**、headroom **48,089,292,800 B**；ok/floor_ok/baseline_ok 全 true，warnings=[]。

## 发布回执

- 功能提交 `dd08ba2265a409bf3fe6de6423859f44b3e68d48`（父 `4ee66eb808bcb817708385239475f96a9c6b6c9a`）已推 Gitee `Aster-home/X-Studio` 与 GitHub `Aster-CN/X-Studio` 的 `main`；Gitee `git ls-remote` 与 GitHub API 回读均为同 SHA，工作树随后仅追加本回执。
- 推送后 `tools/xdisk.py --json`（2027-01-01T14:55:21+08:00，`.tmp/ruturn-postpush-xdisk.json`）：X used **1,400,398,230 B**，D free **155,462,676,480 B**，headroom **48,088,494,080 B**；quota/floor ok，无警告。未重打包、未移动旧标签、未触碰旧 dist 或 xseed 0.3.0 WIP。
