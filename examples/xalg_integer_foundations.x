#xiflook<xdif.xh, xalg.xh>
## 纯 X dif 整数基础补充：符号、奇偶、位数、整数平方根、完全平方数。
## 不调用宿主数学库；x_isqrt 用整数除法二分，覆盖有界 int 极端值。
printif(x_sign(-12))
printif(x_is_even(-4))
printif(x_digit_count(-4294967296))
printif(x_digit_count(0))
printif(x_isqrt(2))
printif(x_isqrt(99))
printif(x_isqrt(4294967295))
printif(x_isqrt(4294967296))
printif(x_is_perfect_square(4294967295))
printif(x_is_perfect_square(4294967296))
