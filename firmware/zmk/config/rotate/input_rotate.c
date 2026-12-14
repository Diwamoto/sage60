/*
 * Copyright (c) 2026 Diwamoto_
 * SPDX-License-Identifier: MIT
 *
 * Buffers one REL_X/REL_Y frame from the source device until sync, rotates
 * and scales it, and re-reports it from this device. Sub-count remainders
 * carry over so slow rolls don't lose the rotated component.
 *
 * After the ball has been still for idle-ms, motion is swallowed until it
 * adds up to wake-threshold counts, so keystroke vibration doesn't move the
 * cursor (or wake the auto mouse layer).
 *
 * A sage60,layer-gate input processor sits in front of the temp layer
 * processor: the cursor moves at once, but the layer only turns on after
 * wake-ms of rolling without an idle-ms gap, so brushing the ball while
 * typing doesn't switch layers.
 *
 * Motion is re-reported at most once per rate-ms (tunable): the right half
 * sends every 8 ms, and the host BLE link may not keep up with that.
 *
 * A sage60,scroll-scaler input processor divides scroll-layer motion by the
 * scroll divisor kept here, so scroll speed is tunable too.
 *
 * The tunables can be changed at runtime over a USB serial port
 * (case/site/tune.html uses it via Web Serial) and are kept in settings.
 * Only one instance is supported.
 */

#define DT_DRV_COMPAT sage60_input_rotate

#include <math.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <zephyr/device.h>
#include <zephyr/kernel.h>
#include <zephyr/input/input.h>
#include <zephyr/settings/settings.h>
#include <drivers/input_processor.h>
#include <zmk/keymap.h>

/* Storage format: little-endian int16 fields. */
struct rotate_params {
    int16_t angle;          /* degrees, sideways rolls */
    int16_t angle_y;        /* degrees, up/down rolls */
    int16_t wake_threshold; /* counts */
    int16_t scale_pct;      /* 100 = 1x */
    int16_t scroll_div;     /* ball counts per scroll step; added later, may be absent */
    int16_t wake_ms;        /* added later, may be absent */
    int16_t rate_ms;        /* min ms between reports; added later, may be absent */
} __packed;

struct rotate_config {
    struct rotate_params defaults;
    int idle_ms;
};

struct rotate_data {
    struct rotate_params p;
    float xx, xy, yx, yy; /* output = M * input, scale folded in */
    int32_t x, y;   /* current frame, input thread only */
    int32_t px, py; /* awake motion waiting for flush, under lock */
    int64_t last_emit; /* under lock */
    struct k_spinlock lock;
    struct k_work_delayable flush;
    const struct device *dev;
    float rem_x, rem_y; /* flush only */
    int64_t last_ms;
    int32_t wake_acc;
    bool awake;
};

static struct rotate_data *inst;

/* ponytail: params change from the work queue without a lock; worst case one
 * frame uses half-updated coefficients. Add a spinlock if that ever shows. */
static void apply(struct rotate_data *d) {
    float s = d->p.scale_pct / 100.0f;
    float a = d->p.angle * 3.14159265f / 180.0f;
    float b = d->p.angle_y * 3.14159265f / 180.0f;

    d->xx = cosf(a) * s;
    d->yx = sinf(a) * s;
    d->xy = -sinf(b) * s;
    d->yy = cosf(b) * s;
}

static bool valid(const struct rotate_params *p) {
    return p->angle >= -180 && p->angle <= 180 && p->angle_y >= -180 && p->angle_y <= 180 &&
           p->wake_threshold >= 0 && p->wake_threshold <= 200 && p->scale_pct >= 10 &&
           p->scale_pct <= 1000 && p->scroll_div >= 1 && p->scroll_div <= 100 &&
           p->wake_ms >= 0 && p->wake_ms <= 2000 && p->rate_ms >= 1 && p->rate_ms <= 100;
}

static void rotate_cb(struct input_event *evt, void *user_data) {
    const struct device *dev = user_data;
    const struct rotate_config *cfg = dev->config;
    struct rotate_data *d = dev->data;

    if (evt->type != INPUT_EV_REL) {
        return;
    }
    if (evt->code == INPUT_REL_X) {
        d->x += evt->value;
    } else if (evt->code == INPUT_REL_Y) {
        d->y += evt->value;
    }
    if (!evt->sync) {
        return;
    }

    int64_t now = k_uptime_get();
    if (now - d->last_ms > cfg->idle_ms) {
        d->awake = false;
        d->wake_acc = 0;
    }
    d->last_ms = now;
    if (!d->awake) {
        d->wake_acc += abs(d->x) + abs(d->y);
        d->x = d->y = 0;
        d->awake = d->wake_acc >= d->p.wake_threshold;
        return;
    }

    k_spinlock_key_t key = k_spin_lock(&d->lock);
    d->px += d->x;
    d->py += d->y;
    int64_t wait = d->last_emit + d->p.rate_ms - now;
    k_spin_unlock(&d->lock, key);
    d->x = d->y = 0;
    /* Already scheduled: this motion joins that report. */
    k_work_schedule(&d->flush, K_MSEC(MAX(wait, 0)));
}

static void flush_fn(struct k_work *work) {
    struct rotate_data *d = CONTAINER_OF(k_work_delayable_from_work(work), struct rotate_data, flush);
    const struct rotate_config *cfg = d->dev->config;
    int64_t now = k_uptime_get();

    k_spinlock_key_t key = k_spin_lock(&d->lock);
    int32_t x = d->px, y = d->py;
    d->px = d->py = 0;
    if (now - d->last_emit > cfg->idle_ms) {
        d->rem_x = d->rem_y = 0; /* new roll */
    }
    d->last_emit = now;
    k_spin_unlock(&d->lock, key);

    float fx = x * d->xx + y * d->xy + d->rem_x;
    float fy = x * d->yx + y * d->yy + d->rem_y;
    int16_t ox = (int16_t)fx, oy = (int16_t)fy;
    d->rem_x = fx - ox;
    d->rem_y = fy - oy;

    if (ox) {
        input_report_rel(d->dev, INPUT_REL_X, ox, !oy, K_NO_WAIT);
    }
    if (oy) {
        input_report_rel(d->dev, INPUT_REL_Y, oy, true, K_NO_WAIT);
    }
}

/* ---- scroll speed ---- */

#if DT_HAS_COMPAT_STATUS_OKAY(sage60_scroll_scaler)
static int scroll_handle(const struct device *dev, struct input_event *evt, uint32_t p1,
                         uint32_t p2, struct zmk_input_processor_state *state) {
    static int16_t rem[2]; /* REL_X, REL_Y */

    if (!inst || evt->type != INPUT_EV_REL || evt->code > INPUT_REL_Y) {
        return ZMK_INPUT_PROC_CONTINUE;
    }
    int32_t v = evt->value + rem[evt->code];
    evt->value = v / inst->p.scroll_div;
    rem[evt->code] = v % inst->p.scroll_div;
    return ZMK_INPUT_PROC_CONTINUE;
}

static struct zmk_input_processor_driver_api scroll_api = {.handle_event = scroll_handle};

DEVICE_DT_DEFINE(DT_COMPAT_GET_ANY_STATUS_OKAY(sage60_scroll_scaler), NULL, NULL, NULL, NULL,
                 POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &scroll_api);
#endif

/* ---- delayed mouse layer ---- */

#if DT_HAS_COMPAT_STATUS_OKAY(sage60_layer_gate)
#define GATE_NODE DT_COMPAT_GET_ANY_STATUS_OKAY(sage60_layer_gate)

/* param1/param2 are passed through to the wrapped processor (layer, timeout). */
static int gate_handle(const struct device *dev, struct input_event *evt, uint32_t p1, uint32_t p2,
                       struct zmk_input_processor_state *state) {
    static int64_t start, last;
    const struct device *next = DEVICE_DT_GET(DT_PHANDLE(GATE_NODE, processor));
    int64_t now = k_uptime_get();

    if (!inst || zmk_keymap_layer_active(zmk_keymap_layer_index_to_id(p1))) {
        return zmk_input_processor_handle_event(next, evt, p1, p2, state);
    }
    if (now - last > DT_PROP(GATE_NODE, idle_ms)) {
        start = now; /* new roll */
    }
    last = now;
    if (now - start < inst->p.wake_ms) {
        return ZMK_INPUT_PROC_CONTINUE; /* motion passes, layer waits */
    }
    return zmk_input_processor_handle_event(next, evt, p1, p2, state);
}

static struct zmk_input_processor_driver_api gate_api = {.handle_event = gate_handle};

DEVICE_DT_DEFINE(GATE_NODE, NULL, NULL, NULL, NULL, POST_KERNEL,
                 CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &gate_api);
#endif

/* ---- fatal errors ----
 * Zephyr's default handler halts with interrupts off: BLE dies and the board
 * stays dead until a power cycle. Reboot instead, and keep where it died in
 * RAM that survives the reset, for the "crash" command below. */

#include <zephyr/fatal.h>
#include <zephyr/sys/reboot.h>

#define CRASH_MAGIC 0x5a6e60c5
static __noinit struct {
    uint32_t magic, count, reason, pc, lr, sum;
} crash;

static uint32_t crash_sum(void) {
    return crash.magic ^ crash.count ^ crash.reason ^ crash.pc ^ crash.lr ^ 0xa5a5a5a5;
}

void k_sys_fatal_error_handler(unsigned int reason, const struct arch_esf *esf) {
    if (crash.magic != CRASH_MAGIC || crash.sum != crash_sum()) {
        crash.count = 0;
    }
    crash.magic = CRASH_MAGIC;
    crash.count++;
    crash.reason = reason;
    crash.pc = esf ? esf->basic.pc : 0;
    crash.lr = esf ? esf->basic.lr : 0;
    crash.sum = crash_sum();
    sys_reboot(SYS_REBOOT_COLD);
}

/* ---- persistence ---- */

#if IS_ENABLED(CONFIG_SETTINGS)
static int rot_settings_set(const char *name, size_t len, settings_read_cb read_cb, void *cb_arg) {
    if (!inst) {
        return 0;
    }
    /* Older saves lack the later fields; they keep the devicetree defaults. */
    struct rotate_params p = inst->p;

    if ((len != sizeof(p) && len != offsetof(struct rotate_params, scroll_div) &&
         len != offsetof(struct rotate_params, wake_ms) &&
         len != offsetof(struct rotate_params, rate_ms)) || read_cb(cb_arg, &p, len) != len || !valid(&p)) {
        return 0; /* keep devicetree defaults */
    }
    inst->p = p;
    apply(inst);
    return 0;
}

SETTINGS_STATIC_HANDLER_DEFINE(sage60_rot, "sage60/rot", NULL, rot_settings_set, NULL, NULL);
#endif

/* ---- USB serial, shared with ZMK Studio ----
 * One CDC ACM port carries both ZMK Studio and the tuning lines. The
 * sage60,uart-tap device sits in front of the real port (zmk,studio-rpc-uart
 * points at the tap): bytes inside Studio frames (SOF 0xAB .. EOF 0xAD, ESC
 * 0xAC) pass through to Studio, plain text lines outside frames are ours:
 *   "get"            -> "rot <angle> <angle_y> <wake_threshold> <scale_pct> <scroll_div> <wake_ms> <rate_ms>"
 *   "set a b c d e f [g]" -> same reply after applying and saving, or "err" (no g: rate kept)
 *   "led <0-7>"      -> onboard LED on (bit 0 red, 1 green, 2 blue), "ok"
 *   "bat" / "conn"   -> run the rgbled widget's battery / connection blink, "ok"
 *   "ble ..."        -> BLE link parameters, see ble_tune.c
 * A stray 0xAD outside a frame is dropped, so a client can send one first to
 * resync if Studio left a frame half-sent. case/site/tune.html uses this. */

#if DT_HAS_COMPAT_STATUS_OKAY(sage60_uart_tap)
#include <stdio.h>
#include <zephyr/drivers/uart.h>
#include <zephyr/sys/ring_buffer.h>

#define TAP_NODE DT_COMPAT_GET_ANY_STATUS_OKAY(sage60_uart_tap)

/* Onboard RGB LED, when the rgbled_adapter shield is in the build. The widget
 * takes it back on its next blink. */
#define HAVE_LED (DT_NODE_EXISTS(DT_ALIAS(led_red)) && IS_ENABLED(CONFIG_RGBLED_WIDGET))
#if HAVE_LED
#include <zephyr/drivers/led.h>
void indicate_battery(void);
void indicate_connectivity(void);
static const struct device *const led_dev = DEVICE_DT_GET(DT_PARENT(DT_ALIAS(led_red)));
static const uint8_t rgb_idx[] = {DT_NODE_CHILD_IDX(DT_ALIAS(led_red)),
                                  DT_NODE_CHILD_IDX(DT_ALIAS(led_green)),
                                  DT_NODE_CHILD_IDX(DT_ALIAS(led_blue))};
#endif
#define SOF 0xAB
#define ESC 0xAC
#define EOF_ 0xAD

static const struct device *const real = DEVICE_DT_GET(DT_PHANDLE(TAP_NODE, uart));
RING_BUF_DECLARE(studio_rx, 256);
static uart_irq_callback_user_data_t studio_cb;
static void *studio_ud;
static bool studio_rx_en, in_frame, escaped;
static char line[64], cmd[64];
static size_t line_len;

static void tune_puts(const char *s) {
    while (*s) {
        uart_poll_out(real, *s++);
    }
}

static void tune_work_fn(struct k_work *work) {
    struct rotate_params p;
    int a, b, c, d, e, f, g;
    char out[96];

    if (!inst) {
        return;
    }
#if IS_ENABLED(CONFIG_SAGE60_BLE_TUNE)
    bool sage60_ble_tune_cmd(const char *cmd, char *out, size_t size); /* ble_tune.c */
    if (sage60_ble_tune_cmd(cmd, out, sizeof(out))) {
        tune_puts(out);
        return;
    }
#endif
#if HAVE_LED
    if (sscanf(cmd, "led %d", &a) == 1 && a >= 0 && a <= 7) {
        for (int i = 0; i < 3; i++) {
            (a & BIT(i) ? led_on : led_off)(led_dev, rgb_idx[i]);
        }
        tune_puts("ok\n");
        return;
    }
    if (strcmp(cmd, "bat") == 0 || strcmp(cmd, "conn") == 0) {
        (cmd[0] == 'b' ? indicate_battery : indicate_connectivity)();
        tune_puts("ok\n");
        return;
    }
#endif
    if (strcmp(cmd, "crash") == 0) {
        if (crash.magic == CRASH_MAGIC && crash.sum == crash_sum()) {
            snprintf(out, sizeof(out), "crash %u %u %08x %08x\n", crash.count, crash.reason,
                     crash.pc, crash.lr);
        } else {
            snprintf(out, sizeof(out), "crash none\n");
        }
        tune_puts(out);
        return;
    }
    if (strcmp(cmd, "crash clear") == 0) {
        crash.magic = 0;
        tune_puts("ok\n");
        return;
    }
    g = inst->p.rate_ms;
    if (sscanf(cmd, "set %d %d %d %d %d %d %d", &a, &b, &c, &d, &e, &f, &g) >= 6) {
        p = (struct rotate_params){a, b, c, d, e, f, g};
        if (a != p.angle || b != p.angle_y || c != p.wake_threshold || d != p.scale_pct ||
            e != p.scroll_div || f != p.wake_ms || g != p.rate_ms || !valid(&p)) {
            tune_puts("err\n");
            return;
        }
        inst->p = p;
        apply(inst);
#if IS_ENABLED(CONFIG_SETTINGS)
        settings_save_one("sage60/rot", &p, sizeof(p));
#endif
    } else if (strcmp(cmd, "get") != 0) {
        tune_puts("err\n");
        return;
    }
    snprintf(out, sizeof(out), "rot %d %d %d %d %d %d %d\n", inst->p.angle, inst->p.angle_y,
             inst->p.wake_threshold, inst->p.scale_pct, inst->p.scroll_div, inst->p.wake_ms,
             inst->p.rate_ms);
    tune_puts(out);
}

static K_WORK_DEFINE(tune_work, tune_work_fn);

static void tune_byte(uint8_t c) {
    if (c == '\r' || c == EOF_) {
        return;
    }
    if (c != '\n') {
        if (line_len < sizeof(line) - 1) {
            line[line_len++] = c;
        }
        return;
    }
    /* ponytail: one pending command; a line arriving mid-work is dropped. */
    if (!k_work_is_pending(&tune_work)) {
        line[line_len] = 0;
        memcpy(cmd, line, line_len + 1);
        k_work_submit(&tune_work);
    }
    line_len = 0;
}

/* Split incoming bytes between Studio's frames and our text lines. */
static void route(uint8_t c) {
    if (!in_frame && c != SOF) {
        tune_byte(c);
        return;
    }
    if (escaped) {
        escaped = false;
    } else if (c == ESC) {
        escaped = true;
    } else if (c == SOF) {
        in_frame = true;
    } else if (c == EOF_) {
        in_frame = false;
    }
    /* ponytail: overflow drops Studio bytes; Studio resyncs on the next SOF. */
    ring_buf_put(&studio_rx, &c, 1);
}

static void real_isr(const struct device *dev, void *user_data) {
    const struct device *tap = user_data;
    uint8_t buf[32];
    int n;

    while (uart_irq_update(real) && uart_irq_rx_ready(real) &&
           (n = uart_fifo_read(real, buf, sizeof(buf))) > 0) {
        for (int i = 0; i < n; i++) {
            route(buf[i]);
        }
    }
    if (studio_cb) {
        studio_cb(tap, studio_ud);
    }
}

/* The tap's UART API: what Studio's transport sees. */
static int tap_update(const struct device *dev) { return 1; }
static int tap_rx_ready(const struct device *dev) {
    return studio_rx_en && !ring_buf_is_empty(&studio_rx);
}
static int tap_fifo_read(const struct device *dev, uint8_t *data, int size) {
    return ring_buf_get(&studio_rx, data, size);
}
static int tap_tx_ready(const struct device *dev) { return uart_irq_tx_ready(real); }
static int tap_fifo_fill(const struct device *dev, const uint8_t *data, int size) {
    return uart_fifo_fill(real, data, size);
}
static void tap_tx_enable(const struct device *dev) { uart_irq_tx_enable(real); }
static void tap_tx_disable(const struct device *dev) { uart_irq_tx_disable(real); }
static void tap_rx_enable(const struct device *dev) { studio_rx_en = true; }
static void tap_rx_disable(const struct device *dev) { studio_rx_en = false; }
static void tap_poll_out(const struct device *dev, unsigned char c) { uart_poll_out(real, c); }
static int tap_poll_in(const struct device *dev, unsigned char *c) { return -1; }
static void tap_callback_set(const struct device *dev, uart_irq_callback_user_data_t cb,
                             void *ud) {
    studio_cb = cb;
    studio_ud = ud;
}

static DEVICE_API(uart, tap_api) = {
    .poll_in = tap_poll_in,
    .poll_out = tap_poll_out,
    .fifo_fill = tap_fifo_fill,
    .fifo_read = tap_fifo_read,
    .irq_tx_enable = tap_tx_enable,
    .irq_tx_disable = tap_tx_disable,
    .irq_tx_ready = tap_tx_ready,
    .irq_rx_enable = tap_rx_enable,
    .irq_rx_disable = tap_rx_disable,
    .irq_rx_ready = tap_rx_ready,
    .irq_update = tap_update,
    .irq_callback_set = tap_callback_set,
};

static int tap_init(const struct device *dev) {
    if (!device_is_ready(real)) {
        return -ENODEV;
    }
    uart_irq_callback_user_data_set(real, real_isr, (void *)dev);
    uart_irq_rx_enable(real);
    return 0;
}

/* After the CDC ACM port (PRE_KERNEL_1), before Studio's transport (POST_KERNEL). */
DEVICE_DT_DEFINE(TAP_NODE, tap_init, NULL, NULL, NULL, PRE_KERNEL_2, CONFIG_SERIAL_INIT_PRIORITY,
                 &tap_api);
#endif

static int rotate_init(const struct device *dev) {
    const struct rotate_config *cfg = dev->config;
    struct rotate_data *d = dev->data;

    d->p = cfg->defaults;
    d->dev = dev;
    k_work_init_delayable(&d->flush, flush_fn);
    apply(d);
    inst = d;
    return 0;
}

#define ROTATE_INST(n)                                                                             \
    static struct rotate_data rotate_data_##n;                                                     \
    static const struct rotate_config rotate_config_##n = {                                        \
        .defaults =                                                                                \
            {                                                                                      \
                .angle = DT_INST_PROP(n, angle),                                                   \
                .angle_y = DT_INST_PROP_OR(n, angle_y, DT_INST_PROP(n, angle)),                    \
                .wake_threshold = DT_INST_PROP(n, wake_threshold),                                 \
                .scale_pct = DT_INST_PROP(n, scale_pct),                                           \
                .scroll_div = DT_INST_PROP(n, scroll_div),                                         \
                .wake_ms = DT_INST_PROP(n, wake_ms),                                               \
                .rate_ms = DT_INST_PROP(n, rate_ms),                                               \
            },                                                                                     \
        .idle_ms = DT_INST_PROP(n, idle_ms),                                                       \
    };                                                                                             \
    DEVICE_DT_INST_DEFINE(n, rotate_init, NULL, &rotate_data_##n, &rotate_config_##n, POST_KERNEL, \
                          CONFIG_INPUT_INIT_PRIORITY, NULL);                                       \
    INPUT_CALLBACK_DEFINE(DEVICE_DT_GET(DT_INST_PHANDLE(n, device)), rotate_cb,                    \
                          (void *)DEVICE_DT_INST_GET(n));

DT_INST_FOREACH_STATUS_OKAY(ROTATE_INST)
