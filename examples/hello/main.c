extern void putc(unsigned ch);
extern unsigned sum_squares(const unsigned *data, unsigned count);

static const unsigned samples[] = {3, 5, 7, 11};

static void print(const char *text) {
    while (*text) putc(*text++);
}

static void decimal(unsigned n) {
    if (n >= 10) decimal(n / 10);
    putc('0' + n % 10);
}

int main(void) {
    unsigned result = sum_squares(samples, 4);
    print("Sum of squares = ");
    decimal(result);
    putc('\n');
    return result != 204;
}
