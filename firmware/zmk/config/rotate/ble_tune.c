/*
 * Copyright (c) 2026 Diwamoto_
 * SPDX-License-Identifier: MIT
 *
 * Runtime BLE link tuning on the left (central) half, driven by
 * case/site/tune.html through the serial tap in input_rotate.c:
 *   "ble"                      -> "ble <cfg> now <host int lat to> <split int lat to>"
 *   "ble set a b c d e f g h"  -> apply to the live links, save, same reply; "err" if invalid
 *   "ble reset"                -> back to the Kconfig defaults, same reply
 * <cfg> is: host_min host_max host_lat host_to split_int split_lat split_to tx_dbm.
 * BLE units: interval 1.25 ms, timeout 10 ms. "now" is what the links really
 * run at (0 0 0 = not connected): the PC may refuse or round a request, the
 * split link (we are its central) always takes it.
 *
 * Connections get the saved values 5 s after connecting (Zephyr's own update,
 * BT_GAP_AUTO_UPDATE_CONN_PARAMS, is off in the left .conf). TX power covers
 * the left's own radio only (links and advertising); the right stays at its
 * Kconfig power.
 */

#include <stdio.h>
#include <string.h>
#include <zephyr/bluetooth/conn.h>
#include <zephyr/bluetooth/hci.h>
#include <zephyr/bluetooth/hci_vs.h>
#include <zephyr/kernel.h>
#include <zephyr/settings/settings.h>
#include <zephyr/sys/byteorder.h>
#include <zmk/ble.h>

/* Storage format: little-endian int16 fields. */
struct ble_params {
    int16_t host_min, host_max, host_lat, host_to;
    int16_t split_int, split_lat, split_to;
    int16_t tx;
} __packed;

#define DEFAULTS                                                                                   \
    {CONFIG_BT_PERIPHERAL_PREF_MIN_INT, CONFIG_BT_PERIPHERAL_PREF_MAX_INT,                         \
     CONFIG_BT_PERIPHERAL_PREF_LATENCY, CONFIG_BT_PERIPHERAL_PREF_TIMEOUT,                         \
     CONFIG_ZMK_SPLIT_BLE_PREF_INT,     CONFIG_ZMK_SPLIT_BLE_PREF_LATENCY,                         \
     CONFIG_ZMK_SPLIT_BLE_PREF_TIMEOUT, CONFIG_BT_CTLR_TX_PWR_DBM}

static struct ble_params bp = DEFAULTS;

/* The spec's limits; bt_conn_le_param_update refuses anything else. */
static bool link_ok(int min, int max, int lat, int to) {
    return min >= 6 && min <= max && max <= 3200 && lat >= 0 && lat <= 499 && to >= 10 &&
           to <= 3200 && to * 4 > (1 + lat) * max;
}

static bool valid(const int v[8]) {
    return link_ok(v[0], v[1], v[2], v[3]) && link_ok(v[4], v[4], v[5], v[6]) && v[7] >= -40 &&
           v[7] <= 8;
}

#if IS_ENABLED(CONFIG_BT_CTLR_TX_PWR_DYNAMIC_CONTROL)
static void set_tx(uint8_t type, uint16_t handle) {
    struct bt_hci_cp_vs_write_tx_power_level *cp;
    struct net_buf *buf = bt_hci_cmd_create(BT_HCI_OP_VS_WRITE_TX_POWER_LEVEL, sizeof(*cp));

    if (!buf) {
        return;
    }
    cp = net_buf_add(buf, sizeof(*cp));
    cp->handle_type = type;
    cp->handle = sys_cpu_to_le16(handle);
    cp->tx_power_level = bp.tx; /* the radio rounds down to a level it has */
    bt_hci_cmd_send_sync(BT_HCI_OP_VS_WRITE_TX_POWER_LEVEL, buf, NULL);
}
#endif

static void apply_conn(struct bt_conn *conn, void *user_data) {
    struct bt_conn_info info;

    if (bt_conn_get_info(conn, &info) || info.state != BT_CONN_STATE_CONNECTED) {
        return;
    }
    struct bt_le_conn_param p =
        info.role == BT_CONN_ROLE_PERIPHERAL
            ? (struct bt_le_conn_param)BT_LE_CONN_PARAM_INIT(bp.host_min, bp.host_max, bp.host_lat,
                                                             bp.host_to)
            : (struct bt_le_conn_param)BT_LE_CONN_PARAM_INIT(bp.split_int, bp.split_int,
                                                             bp.split_lat, bp.split_to);
    bt_conn_le_param_update(conn, &p);
#if IS_ENABLED(CONFIG_BT_CTLR_TX_PWR_DYNAMIC_CONTROL)
    uint16_t h;
    if (!bt_hci_get_conn_handle(conn, &h)) {
        set_tx(BT_HCI_VS_LL_HANDLE_TYPE_CONN, h);
    }
#endif
}

static void apply_fn(struct k_work *work) {
    bt_conn_foreach(BT_CONN_TYPE_LE, apply_conn, NULL);
#if IS_ENABLED(CONFIG_BT_CTLR_TX_PWR_DYNAMIC_CONTROL)
    set_tx(BT_HCI_VS_LL_HANDLE_TYPE_ADV, 0); /* legacy advertising set */
#endif
}

static K_WORK_DELAYABLE_DEFINE(apply_work, apply_fn);

static void connected(struct bt_conn *conn, uint8_t err) {
    if (!err) {
        k_work_reschedule(&apply_work, K_SECONDS(5));
    }
}

BT_CONN_CB_DEFINE(sage60_ble_tune) = {.connected = connected};

static int ble_settings_set(const char *name, size_t len, settings_read_cb read_cb, void *cb_arg) {
    struct ble_params p;
    int v[8];

    if (len != sizeof(p) || read_cb(cb_arg, &p, len) != len) {
        return 0;
    }
    memcpy(v, (int[]){p.host_min, p.host_max, p.host_lat, p.host_to, p.split_int, p.split_lat,
                      p.split_to, p.tx},
           sizeof(v));
    if (valid(v)) {
        bp = p;
        k_work_reschedule(&apply_work, K_SECONDS(5)); /* advertising TX power */
    }
    return 0;
}

SETTINGS_STATIC_HANDLER_DEFINE(sage60_ble, "sage60/ble", NULL, ble_settings_set, NULL, NULL);

struct now {
    struct bt_conn_info host, split;
};

static void find_split(struct bt_conn *conn, void *user_data) {
    struct now *n = user_data;
    struct bt_conn_info info;

    if (!bt_conn_get_info(conn, &info) && info.state == BT_CONN_STATE_CONNECTED &&
        info.role == BT_CONN_ROLE_CENTRAL) {
        n->split = info;
    }
}

/* Called by input_rotate.c for each serial line; false = not ours. */
bool sage60_ble_tune_cmd(const char *cmd, char *out, size_t size) {
    int v[8];

    if (strcmp(cmd, "ble reset") == 0) {
        bp = (struct ble_params)DEFAULTS;
        settings_delete("sage60/ble");
        k_work_reschedule(&apply_work, K_NO_WAIT);
    } else if (sscanf(cmd, "ble set %d %d %d %d %d %d %d %d", &v[0], &v[1], &v[2], &v[3], &v[4],
                      &v[5], &v[6], &v[7]) == 8) {
        if (!valid(v)) {
            snprintf(out, size, "err\n");
            return true;
        }
        bp = (struct ble_params){v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7]};
        settings_save_one("sage60/ble", &bp, sizeof(bp));
        k_work_reschedule(&apply_work, K_NO_WAIT);
    } else if (strcmp(cmd, "ble") != 0) {
        return false;
    }

    struct now n = {0};
    struct bt_conn *host = zmk_ble_active_profile_conn();
    if (host) {
        bt_conn_get_info(host, &n.host);
        bt_conn_unref(host);
    }
    bt_conn_foreach(BT_CONN_TYPE_LE, find_split, &n);
    snprintf(out, size, "ble %d %d %d %d %d %d %d %d now %u %u %u %u %u %u\n", bp.host_min,
             bp.host_max, bp.host_lat, bp.host_to, bp.split_int, bp.split_lat, bp.split_to, bp.tx,
             n.host.le.interval, n.host.le.latency, n.host.le.timeout, n.split.le.interval,
             n.split.le.latency, n.split.le.timeout);
    return true;
}
