#xiflook<>
## 通用 JSON 原生切片：把一个带 Unicode 转义的 JSON 字符串解码为 X str。
encoded = "\"Aster\\t\\u4e2d\\uD83D\\uDE00\""
decoded = json.decode_string(encoded)
printif(decoded)
printif(len(decoded))
printif(json.valid(json.stringify(decoded)))
