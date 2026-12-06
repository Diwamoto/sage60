/*
 * Copyright (c) 2026 Diwamoto_
 * SPDX-License-Identifier: MIT
 *
 * &bat_type: types "L<left%> R<right%>" as keystrokes (central only).
 * Right reads "R?" until the peripheral has reported a level.
 */
#define DT_DRV_COMPAT sage60_behavior_battery_type

#include <stdio.h>
#include <zephyr/device.h>
#include <zephyr/kernel.h>
#include <drivers/behavior.h>
#include <dt-bindings/zmk/keys.h>
#include <zmk/battery.h>
#include <zmk/behavior.h>
#include <zmk/events/keycode_state_changed.h>
#include <zmk/split/central.h>

static char buf[16];
static int pos;
static bool released;
static void step(struct k_work *work);
static K_WORK_DELAYABLE_DEFINE(typer, step);

static uint32_t keycode(char c) {
    if (c >= '1' && c <= '9') return N1 + (c - '1');
    switch (c) {
    case '0': return N0;
    case 'L': return LS(L);
    case 'R': return LS(R);
    case ' ': return SPACE;
    default:  return LS(SLASH); /* '?' */
    }
}

/* Press on one tick, release on the next, so BLE reports don't merge. */
static void step(struct k_work *work) {
    if (!buf[pos]) return;
    raise_zmk_keycode_state_changed_from_encoded(keycode(buf[pos]), !released, k_uptime_get());
    if (released) pos++;
    released = !released;
    k_work_schedule(&typer, K_MSEC(10));
}

static int pressed(struct zmk_behavior_binding *b, struct zmk_behavior_binding_event e) {
    uint8_t right;
    if (zmk_split_central_get_peripheral_battery_level(0, &right) == 0 && right > 0)
        snprintf(buf, sizeof(buf), "L%d R%d", zmk_battery_state_of_charge(), right);
    else
        snprintf(buf, sizeof(buf), "L%d R?", zmk_battery_state_of_charge());
    pos = 0;
    released = false;
    k_work_schedule(&typer, K_NO_WAIT);
    return ZMK_BEHAVIOR_OPAQUE;
}

static int noop(struct zmk_behavior_binding *b, struct zmk_behavior_binding_event e) {
    return ZMK_BEHAVIOR_OPAQUE;
}

static const struct behavior_driver_api api = {
    .binding_pressed = pressed,
    .binding_released = noop,
};

BEHAVIOR_DT_INST_DEFINE(0, NULL, NULL, NULL, NULL, POST_KERNEL,
                        CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &api);
