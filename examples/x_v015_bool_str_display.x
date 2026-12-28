## X-0.1.5 前瞻：bool 字面量、比较结果与安全显示
#xiflook<>

printif(true)
printif(True)
printif(false)
printif(False)

flag = 1 < 2
printif(flag)
printif(str(flag))
printif(2 >= 3)

printif(str("a\"b\\c\n"))
text = "x\ty"
printif(str(text))
