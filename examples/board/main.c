static volatile unsigned char *const tx = (unsigned char *)0x10000000;
volatile unsigned short samples[] = {81, 93, 107, 124, 109, 109, 51};
volatile unsigned char threshold = 100;
volatile unsigned count;
volatile unsigned sum;

static void decimal(unsigned n) {
    if (n >= 10) decimal(n / 10);
    *tx = '0' + n % 10;
}

static void print(const char *text) {
    while (*text) *tx = *text++;
}

int main(void) {
    for (unsigned i = 0; i < sizeof samples / sizeof samples[0]; i++) {
        unsigned n = samples[i];
        if (n >= threshold) {
            count++;
            sum += n;
        }
    }
    print("alerts=");
    decimal(count);
    print(" total=");
    decimal(sum);
    *tx = '\n';
    return !(count == 4 && sum == 449);
}
