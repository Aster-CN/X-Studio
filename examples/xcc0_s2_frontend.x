#x headed
// X xcc0 S2: for / break / continue / compound assignment / signed divmod.
// This is a headed int prototype, not a complete X standard-library program.

int digits(int n) {
    int count = 0;
    for (; n > 0; n /= 10) {
        count += 1;
    }
    return count;
}

int main() {
    int even_sum = 0;
    for (int i = 0; i <= 12; i++) {
        if (i % 2 != 0) continue;
        if (i == 10) break;
        even_sum += i;
    }
    printif("even_sum=");
    printif(even_sum);
    printif("\n");

    int x = 20;
    x += 7;
    x -= 4;
    x *= 3;
    x /= 5;
    x %= 6;
    x++;
    x--;
    printif("mix=");
    printif(x);
    printif("\n");

    int negative = -7;
    printif("divmod=");
    printif(negative / 2);
    printif(",");
    printif(negative % 2);
    printif("\n");

    printif("digits=");
    printif(digits(90714));
    printif("\n");
    return 0;
}
