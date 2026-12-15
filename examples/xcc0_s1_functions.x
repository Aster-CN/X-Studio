#x headed
// xcc0 S1 probe: multiple int functions, parameters, nested calls and recursion.

int add(int a, int b) {
    return a + b;
}

int fibonacci(int n) {
    if (n <= 1) return n;
    return fibonacci(n - 1) + fibonacci(n - 2);
}

int factorial(int n) {
    if (n <= 1) return 1;
    return n * factorial(n - 1);
}

int power(int base, int exponent) {
    int result = 1;
    while (exponent > 0) {
        result = result * base;
        exponent = exponent - 1;
    }
    return result;
}

int gcd(int a, int b) {
    while (a != b) {
        if (a > b) a = a - b;
        else b = b - a;
    }
    return a;
}

int bump(int x) {
    printif("bump:");
    printif(x);
    printif("\n");
    return x + 1;
}

int main() {
    printif("fib(10)=");
    printif(fibonacci(10));
    printif("\n");
    printif("factorial(6)=");
    printif(factorial(6));
    printif("\n");
    printif("gcd(84,30)=");
    printif(gcd(84, 30));
    printif("\n");
    printif("nested=");
    printif(add(power(2, 5), fibonacci(8)));
    printif("\n");
    bump(41);
    return 0;
}
