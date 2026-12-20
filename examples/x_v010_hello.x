#include<>
## 单行注释：从 ## 到行尾。
# 多行注释：以单个井号开始、单个井号结束，
   可以跨行，不参与编译。
#
## Hello X · 字符串、整数与 printif
greeting = "你好，Aster！"
printif(greeting + "  X v0.1.1 已就绪。")
answer = 1 + 2 + 3 + 4
printif("1 + 2 + 3 + 4 = " + str(answer))
