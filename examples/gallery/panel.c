typedef unsigned word;

enum { START = 1, FLIP = 2, STOP = 4, LOCK = 8 };
enum { REVERSE = 256, LAMP = 512, SPIN = 1024 };
enum { IDLE, FORWARD, BACKWARD, LOCKED };

static volatile word *const panel = (volatile word *)0x10010000;
static volatile word *const pwm = (volatile word *)0x10010040;
static volatile unsigned char *const serial = (volatile unsigned char *)0x10000000;
static volatile word brightness = 24;
volatile word mode;

extern void listen(void) __attribute__((noreturn));

static __attribute__((noinline)) void display(word state) {
    mode = state;
    switch (state) {
    case FORWARD:
        panel[2] = SPIN;
        pwm[2] = brightness;
        *serial = '>';
        break;
    case BACKWARD:
        panel[2] = SPIN | REVERSE;
        pwm[2] = brightness;
        *serial = '<';
        break;
    case LOCKED:
        panel[2] = 0;
        pwm[2] = 64;
        *serial = 'L';
        break;
    default:
        panel[2] = 0;
        pwm[2] = 0;
        *serial = '.';
    }
}

__attribute__((interrupt("machine"), aligned(4)))
void change(void) {
    word pressed = panel[8];
    panel[8] = pressed;
    if (pressed & LOCK) {
        display(mode == LOCKED ? IDLE : LOCKED);
    } else if (mode == LOCKED) {
        *serial = '!';
    } else if (pressed & STOP) {
        display(IDLE);
    } else if (pressed & START) {
        display(FORWARD);
    } else if (mode != IDLE) {
        display(mode == FORWARD ? BACKWARD : FORWARD);
    } else {
        *serial = '?';
    }
}

int main(void) {
    panel[1] = REVERSE | LAMP | SPIN;
    panel[6] = START | FLIP | STOP | LOCK;
    panel[9] = panel[6];
    pwm[1] = 64;
    pwm[3] = LAMP;
    pwm[0] = 1;
    display(mode);
    listen();
}
