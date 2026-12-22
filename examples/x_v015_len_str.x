#xiflook<>
## X-0.1.5 前瞻切片：len(str) 返回 Unicode 标量值（码点）个数。
## 不是 UTF-8 字节数，不是 UTF-16 码元数，也不是字素簇数。
printif(len(""))
printif(len("你好"))
printif(len("A😀中"))
printif(len("e\u0301"))
printif(len("中" + "😀" + "a"))
printif(len(str(4294967296)))
