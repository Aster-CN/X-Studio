## 无头示例：不使用 C/X 头。X-0.1.5 的 int 普通加法在 ±2^32 闭区间首尾环回
total = 4294967295
printif("before wrap: " + str(total))
total = total + 1
printif("at limit: " + str(total))
total = total + 1
printif("after wrap: " + str(total))
