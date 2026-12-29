#xiflook<>
## ^// 是固定根号 2 字面量：默认 binary32，显式 floats/double 取 binary64。
approx = ^//
wide = floats(^//)
printif(approx)
printif(approx + float(1.0))
printif(wide * floats(1000000000.0))
printif(int(float(approx) * float(1000000000.0)))
printif(int(wide * floats(1000000000.0)))
