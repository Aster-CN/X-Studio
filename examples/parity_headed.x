#x headed
// X0 有头模式：C 风格入口 + g++ C++20 宿主。
// 这一个文件本身就是可编译的 C 风格程序（`main` 是显式入口）。
#include <stdio.h>

int add(int a, int b) {
    return a + b;
}

int main(void) {
    printf("X parity: %d\n", add(2, 3));
    return 0;
}
