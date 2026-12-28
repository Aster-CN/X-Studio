#xiflook<>
## 通用 JSON 原生切片：只把 str 序列化成 JSON 字符串字面量。
original = "Aster\t\"X\"\n中文"
encoded = json.stringify(original)
printif(encoded)
printif(json.valid(encoded))
printif(json.stringify(""))
