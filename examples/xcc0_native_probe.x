#x headed
// xcc0 S0 原生纵切探针：不是 X0 借 g++/CPython 的旧例。
// S0 使用 DSH 实现性语法假设；仅演示自有前端/IR/代码生成 + 系统 as/ld。
int main() {
    int remaining = 3;
    int total = 0;
    while (remaining > 0) {
        total = total + remaining * 10;
        remaining = remaining - 1;
    }
    printif("X xcc0 native: ");
    printif(total);
    if (total == 60) {
        printif(" (own codegen)\n");
    } elif (total > 60) {
        printif(" (>60)\n");
    } else {
        printif(" (unexpected)\n");
    }
    return 0;
}
