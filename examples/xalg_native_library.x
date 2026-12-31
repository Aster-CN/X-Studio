#xiflook<xdif.xh, xalg.xh>
## 两个纯 X dif 源库组合：xalg 的 x_lcm 调用 xdif 的 x_abs 与 x_gcd。
## 默认原生 x64 后端编译；不是宿主 C/Python 函数，也不是内建或动态库。
printif(x_min(-7, 3))
printif(x_max(-7, 3))
printif(x_lcm(4, 6))
printif(x_lcm(-21, 6))
printif(x_lcm(0, 9))
printif(x_power(2, 10))
printif(x_power(5, 0))
printif(x_power(-2, 3))
