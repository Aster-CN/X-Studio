# X 编程语言

> Aster 开源计划 · 第二项目
> 一句话：**Python 的顺手，C/C++ 的硬度，一条带契约的缝。**

状态：**立项 / 策略 v0.1 草案（2026-12-15）**。尚未开始语言实现；仓库里先放策略、并线协议、存储守卫。策略待 Aster-ded 确认后进入 P0。

## 这是什么

X 不重写 Python，也不重写 C++。它先把两件事缝成一个工程：

- **动态面 `.x`**：兼容 Python 3.14 的写法，由 CPython 执行，负责统筹、胶水、IO、实验；
- **原生面 `.xc`**：从受约束的 C++20 起步，由 g++ 编译为原生 DLL，负责热路径；
- **渡口**：一份显式类型契约，自动生成 C ABI 与 Python 绑定（v0 用 ctypes，Python 标准库即可）；
- **`x` 命令**：`x doctor` / `x build` / `x run` / `x test`，一个清单管到底。

第一里程碑不是“完整语言”，而是 **P0 焊点**：一份 `.x` 调用一个 g++ 编出的原生函数，值正确、错得干净、能测速、可重复。先证明缝得住，再让语言长出来。

**X 的语言性，首先在渡口契约里，而不在花括号里。** 等焊缝稳定，再长出 X/C 自己的语法与所有权规则。

## 文档

- [开发策略 v0.1](docs/00-开发策略.md)
- [X ↔ AsterAI 并线协议 v0.1](docs/01-并线协议.md)
- [存储账本](docs/STORAGE-LEDGER.md)
- [工作约定（给后续代理）](AGENTS.md)

## 现在可以跑的

```powershell
# 1) 只读存储守卫：D 盘底线 + X 项目基线，0 退出码表示可以继续
D:\Dev\Python\python.exe D:\office\X\tools\xdisk.py

# 2) 写入前预检：例如申请 200MB 构建缓存
D:\Dev\Python\python.exe D:\office\X\tools\xdisk.py --need 200MB

# 3) 单元测试
D:\Dev\Python\python.exe -m unittest discover -s tests -v
```

## 目录

```
X/
├─ README.md
├─ AGENTS.md                 后续代理必读的红线
├─ docs/
│  ├─ 00-开发策略.md
│  ├─ 01-并线协议.md
│  └─ STORAGE-LEDGER.md      基线实测与每次超基线的实验
├─ tools/xdisk.py            只读存储守卫（D 盘 >=100GiB 硬红线 + 50GB 基线）
└─ tests/test_xdisk.py       xdisk 的单元测试
```

## 署名

- 第一署名（理论开发者 / 项目发起人）：**Aster-ded（Aster）**
- 第二署名（代码开发支持）：**DSH Agent**

两个身份不合并、不互相替代。
