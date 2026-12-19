// SPDX-License-Identifier: GPL-2.0-or-later
// Relocatable Magic Lantern API 8 module. No Canon addresses or control primitives.
#include "adapter.h"
extern int snprintf(char *, size_t, const char *, ...);
#define MODULE_NAME t7still
#define MODULE_STRINGS()                                                                                \
    MODULE_STRINGS_START() MODULE_STRING("Name", "T7 stills (research)") MODULE_STRINGS_END()
static App app = {.settings.v = {
#define OPT(id, label, def, ...) [id] = def,
#include "options.inc"
#undef OPT
                  }};
static struct menu_entry entries[ROWS];
static int actions[ROWS - OPTIONS];
static volatile unsigned cancel_requested;

App *t7_state(void) { return &app; }

#ifdef T7_LAB
bool t7_connect(unsigned model, unsigned firmware, Inputs source, Driver d) {
    if (!app.loaded || app.seq.running || model != T7_MODEL || firmware != T7_FW)
        return false;
    app.in = source;
    app.driver = d;
    return true;
}
#endif

static void property(unsigned id, void *unused, uint32_t *buf, unsigned len) {
    (void)unused;
    if (!app.loaded || !buf || len != sizeof *buf || app.in.mode == BLOCKED)
        return;
    switch (id) {
    case 0x80000007:
        exposure_event(&app.in.exposure, 0, *buf);
        break;
    case 0x8000002e:
        exposure_event(&app.in.exposure, 1, *buf);
        break;
    case 0x80000005:
        if (app.in.manual)
            exposure_event(&app.in.exposure, 2, *buf);
        break;
    case 0x8000002c:
        if (!app.in.manual)
            exposure_event(&app.in.exposure, 2, *buf);
        break;
    }
}

// Read-only IDs from src/property.h. No writes. No guessed CONTROL_BV pointer.
static module_prophandler_t props[] = {{"PROP_ISO", property, 0x80000007, 0},
                                       {"PROP_ISO_AUTO", property, 0x8000002e, 0},
                                       {"PROP_SHUTTER", property, 0x80000005, 0},
                                       {"PROP_SHUTTER_AUTO", property, 0x8000002c, 0}};
module_prophandler_t *__module_prophandlers_t7still[] = {props, props + 1, props + 2, props + 3, NULL};

static unsigned key(unsigned code) {
    if (code == MODULE_KEY_MENU || code == MODULE_KEY_PLAY || code == MODULE_KEY_PRESS_HALFSHUTTER ||
        code == MODULE_KEY_PRESS_FULLSHUTTER)
        cancel_requested = 1;
    return 1; // module.c key dispatcher ANDs return values, 1 passes through
}

static void service_cancel(void) {
    if (cancel_requested) {
        cancel_requested = 0;
        if (app.seq.running)
            stop(&app.seq, CANCELLED);
    }
}
static unsigned poll(unsigned unused) {
    (void)unused;
    service_cancel();
    return CBR_RET_CONTINUE;
}

enum status t7_frame(uint32_t now, const Frame *y, const struct Review *r, Canvas out) {
    if (!app.loaded)
        return WRONG_BODY;
    service_cancel();
    app.clock = now;
    enum status err = OK;
    if (app.seq.running)
        err = tick(&app.seq, &app.in, y, now);
    if (out.data && canvas_ok(out)) {
        if (app.in.mode == LIVE && y)
            app.draw_error = preview(&app.settings, LIVE, *y, out);
        else if (app.in.mode == REVIEW && r)
            app.draw_error =
                review(&app.settings, REVIEW, r->raw, r->black, r->white, r->pattern, out, &app.hist);
        else
            app.draw_error = WRONG_MODE; // caller must discard stale output
    } else
        app.draw_error = out.data ? BAD_FRAME : OK;
    if (out.data && !app.draw_error)
        draw_status(out, &app.settings, &app.in);
    return err ? err : app.draw_error;
}

static void change(void *priv, int delta) {
    if (app.seq.running)
        return;
    int *value = priv;
    int k = (int)(value - app.settings.v);
    const struct option_spec *s = specs + k;
    int next = *value + (delta < 0 ? -s->step : s->step);
    *value = next > s->max ? s->min : next < s->min ? s->max : next;
}
static void action(void *priv, int delta) {
    (void)delta;
    int row = *(int *)priv;
    if (row == RUN) {
        if (app.seq.running) {
            stop(&app.seq, CANCELLED);
            return;
        }
        cancel_requested = 0;
        start(&app.seq, &app.settings, &app.in, app.driver, ++app.group, app.clock);
    } else if (row == RESET && !app.seq.running)
        defaults(&app.settings);
}

static void update(struct menu_entry *entry, struct menu_display_info *info) {
    int k = (int)(entry - entries);
    const int *v = app.settings.v;
    enum status warning = OK;
    if (k < OPTIONS) {
        const char *name = choice(k, v[k]);
        if (name)
            MENU_SET_VALUE("%s", name);
        else
            MENU_SET_VALUE("%d", v[k]);
        if (app.seq.running)
            warning = BUSY;
        else if (!valid(&app.settings))
            warning = BAD_CONFIG;
        else if (v[k] && app.in.mode == BLOCKED && (k <= PROGRAM || k == DIAG))
            warning = NO_BACKEND;
        else if (v[k] && (k == HIST || k == CLIP) && app.in.mode != REVIEW)
            warning = NEED_RAW;
        else if (v[k] && k >= PEAK && k <= CROP && app.in.mode != LIVE)
            warning = WRONG_MODE;
        else if (k == PROGRAM && v[k])
            warning = possible(&app.settings, &app.in);
    } else if (k == RUN) {
        if (app.seq.running)
            MENU_SET_VALUE("Stop %d/%d", app.seq.done, app.seq.count);
        else {
            MENU_SET_VALUE("%s", app.seq.status == OK ? "Start" : reason(app.seq.status));
            warning = app.seq.status == RESTORE_ERROR ? RESTORE_ERROR : possible(&app.settings, &app.in);
        }
    } else if (k == READOUT) {
        Exposure e = app.in.exposure;
        unsigned n = shutter_value(e.tv);
        if (!v[EXPO])
            MENU_SET_VALUE("Off");
        else if (!e.iso || !e.tv)
            MENU_SET_VALUE("? waiting");
        else if (e.tv == 12)
            MENU_SET_VALUE("%s%u BULB", e.automatic ? "A" : "", e.iso);
        else if (e.tv < 70)
            MENU_SET_VALUE("%s%u %u.%us", e.automatic ? "A" : "", e.iso, n / 10, n % 10);
        else
            MENU_SET_VALUE("%s%u 1/%u", e.automatic ? "A" : "", e.iso, n);
    } else if (k == HEALTH) {
        if (!v[DIAG]) {
            MENU_SET_VALUE("Off");
            return;
        }
        char mem[18] = "RAM ?", temp[22] = "temp unavailable", time[14] = "time ?";
        if (app.in.memory_kib >= 0)
            snprintf(mem, sizeof mem, "%d KiB", app.in.memory_kib);
        if (app.in.frame_ms)
            snprintf(time, sizeof time, "%u ms", app.in.frame_ms);
        if (app.in.temp_status == 1)
            snprintf(temp, sizeof temp, "uncalibrated %d", app.in.temperature);
        if (app.in.temp_status == 2)
            snprintf(temp, sizeof temp, "%d C", app.in.temperature);
        MENU_SET_VALUE("%s %s", mem, time);
        MENU_SET_HELP("%s / %s / %s", temp, reason(app.seq.status), reason(app.draw_error));
    }
    if (warning)
        MENU_SET_WARNING(MENU_WARN_NOT_WORKING, "%s", reason(warning));
}

static unsigned init(void) {
    if (app.loaded || !is_camera("2000D", "1.1.0"))
        return 1;
    app.in = (Inputs){.mode = BLOCKED, .memory_kib = -1, .storage_frames = -1};
    if (!valid(&app.settings))
        defaults(&app.settings);
    static const char *const names[] = {"Start / stop", "Exposure", "Health", "Reset stills"};
    static const char *const help[] = {
        "Start selected run. Select again to cancel.", "ISO then shutter. A means metered Auto ISO.",
        "Enable Diagnostics for latest telemetry.", "Reset these options only. No automatic capture."};
    for (int i = 0; i < ROWS; i++) {
        struct menu_entry *m = entries + i;
        *m = (struct menu_entry){.update = update};
        if (i < OPTIONS) {
            m->name = specs[i].label;
            m->help = specs[i].help;
            m->min = specs[i].min;
            m->max = specs[i].max;
            m->priv = &app.settings.v[i];
            m->select = change;
        } else {
            int n = i - OPTIONS;
            actions[n] = i;
            m->priv = actions + n;
            m->name = names[n];
            m->help = help[n];
            m->select = action;
        }
    }
    app.loaded = true;
    menu_add("Still", entries, ROWS);
    return 0;
}
static unsigned deinit(void) {
    if (!app.loaded)
        return 0;
    if (app.seq.running)
        stop(&app.seq, CANCELLED);
    menu_remove("Still", entries, ROWS);
    enum status status = app.seq.status;
    app = (App){0};
    cancel_requested = 0;
    defaults(&app.settings);
    return status == RESTORE_ERROR;
}

MODULE_INFO_START()
MODULE_LONGNAME("T7 stills research")
MODULE_INIT(init)
MODULE_DEINIT(deinit)
MODULE_INFO_END()
MODULE_CBRS_START()
MODULE_CBR(CBR_KEYPRESS, key, 0)
MODULE_CBR(CBR_SHOOT_TASK, poll, 0)
MODULE_CBRS_END()

// Actual ML module_config_load/save descriptors; never persist an armed state.
static struct config_var config[] = {
#define OPT(id, label, def, ...) {"t7." #id, &app.settings.v[id], def, NULL},
#include "options.inc"
#undef OPT
};
MODULE_CONFIGS_START()
#define OPT(id, ...) {#id, &config[id]},
#include "options.inc"
#undef OPT
MODULE_CONFIGS_END()
