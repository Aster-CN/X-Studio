## 无头示例：不使用 C/X 头。int 上限是 ±2^32，越界会明确报错
total = 4294967295
printif("before overflow: " + str(total))
total = total + 1
printif("at limit: " + str(total))
total = total + 1
printif("this line is never reached")
