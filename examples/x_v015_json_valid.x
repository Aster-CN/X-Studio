#xiflook<>
## 通用 JSON 原生首片：只验证完整语法，不返回 JSON 对象树。
good = "{\"name\":\"Aster\",\"items\":[1,2,true,null]}"
bad = "{\"name\":\"Aster\",}"
printif(json.valid(good))
printif(json.valid(bad))
printif(json.valid("  \"escaped\\n\\u4f60\\u597d\"  "))
