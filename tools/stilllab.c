// SPDX-License-Identifier: GPL-2.0-or-later
// Host-only ML services. Everything rendered here uses the real registered entries.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <limits.h>
#include "rig.h"
static struct menu_entry *rows;
static Rig rig = {.tv = 112};
static App *app;
static int bad;
int is_camera(const char *m, const char *v) { return !strcmp(m, "2000D") && !strcmp(v, "1.1.0"); }
void menu_add(const char *name, struct menu_entry *first, int n) {
    if (n == ROWS && !strcmp(name, "Still"))
        rows = first;
}
void menu_remove(const char *name, struct menu_entry *first, int n) {
    (void)name;
    (void)n;
    if (rows == first)
        rows = NULL;
}
static int option(const char *name) {
    for (int k = 0; k < OPTIONS; k++)
        if (!strcmp(__module_config_t7still[k].name, name))
            return k;
    return -1;
}
static bool number(const char *s, int *value) {
    char *end;
    errno = 0;
    long v = strtol(s, &end, 10);
    if (errno || *end || end == s || v < 0 || v > INT_MAX)
        return false;
    *value = (int)v;
    return true;
}
static bool load(void) {
    FILE *f = fopen("t7still.cfg", "r");
    if (!f)
        return errno == ENOENT;
    Settings next;
    defaults(&next);
    char line[140], name[40], arg[40], extra;
    bool ok = true;
    while (fgets(line, sizeof line, f)) {
        if (*line == '#' || *line == '\n')
            continue;
        if (sscanf(line, " t7.%39s = %39s %c", name, arg, &extra) != 2) {
            ok = false;
            break;
        }
        int k = option(name);
        if (k < 0 || !number(arg, &next.v[k])) {
            ok = false;
            break;
        }
    }
    ok = ok && !ferror(f) && valid(&next);
    fclose(f);
    if (ok)
        app->settings = next;
    return ok;
}
static bool save(void) {
    if (!valid(&app->settings))
        return false;
    FILE *f = fopen("t7still.new", "wx");
    if (!f)
        return false;
    fprintf(f, "# T7 stills desktop lab\n");
    for (int k = 0; k < OPTIONS; k++) {
        const struct config_var *v = __module_config_t7still[k].ref;
        fprintf(f, "%s = %d\n", v->name, *v->value);
    }
    bool ok = !ferror(f);
    if (fclose(f) || !ok || rename("t7still.new", "t7still.cfg")) {
        remove("t7still.new");
        return false;
    }
    return true;
}
static void show(void) {
    puts("Still | 2000D.110 LAB | synthetic inputs");
    for (int i = 0; i < ROWS; i++) {
        struct menu_entry *m = rows + i;
        char value[35] = "", help[100] = "", warning[100] = "";
        struct menu_display_info d = {.value = value, .help = help, .warning = warning};
        m->selected = 1;
        m->update(m, &d);
        printf("%-9s %-13s %-16s %s %s\n", i < OPTIONS ? __module_config_t7still[i].name : "", m->name,
               value, *help ? help : m->help, warning);
        m->selected = 0;
    }
}

enum { W = 320, H = 200 };
static uint8_t y[W * H], layer[W * H];
static uint16_t raw[W * H];
static Frame frame = {y, sizeof y, W, H, W};
static struct Review qr = {{raw, sizeof raw, W, H, W * 2}, 2048, 15000, {0, 1, 1, 2}};
static Canvas canvas = {layer, sizeof layer, W, H};
static void scene(int offset) {
    for (int j = 0; j < H; j++)
        for (int i = 0; i < W; i++) {
            int l = i * 255 / (W - 1);
            if (j > 40 && j < 130 && i > 90 && i < 210)
                l = ((j / 8 + i / 8) & 1) ? 205 : 40;
            y[j * W + i] = (uint8_t)(l + offset);
            raw[j * W + i] = (uint16_t)(1800 + l * 54);
        }
}
static bool draw(bool review) {
    const uint8_t palette[][3] = {{0, 0, 0},       {25, 95, 255},   {30, 220, 235},
                                  {120, 120, 120}, {255, 210, 0},   {255, 40, 25},
                                  {20, 255, 75},   {255, 255, 255}, {0, 0, 0}};
    if (app->seq.running)
        return false;
    app->in.mode = review ? REVIEW : LIVE;
    enum status status = t7_frame(app->clock, &frame, &qr, canvas);
    app->in.mode = LIVE;
    if (status)
        return false;
    FILE *f = fopen(review ? "review.ppm" : "live.ppm", "wbx");
    if (!f)
        return false;
    fprintf(f, "P6\n%d %d\n255\n", W, H);
    for (int i = 0; i < W * H; i++) {
        uint8_t rgb[] = {y[i], y[i], y[i]};
        if (fwrite(layer[i] ? palette[layer[i]] : rgb, 1, 3, f) != 3) {
            fclose(f);
            return false;
        }
    }
    if (review)
        printf("RAW sites %u, saturated %u\n", app->hist.total,
               app->hist.over[0] + app->hist.over[1] + app->hist.over[2]);
    return fclose(f) == 0;
}
static void advance(unsigned ms) {
    int before = app->seq.done;
    enum status result = t7_frame(app->clock + ms, &frame, NULL, (Canvas){0});
    if (result) {
        puts(reason(result));
        bad = 1;
    }
    if (app->seq.done > before)
        printf("group %u shot %d/%d offset %+d EV focus %d recovery %d\n", app->seq.group, app->seq.done,
               app->seq.count,
               app->seq.cfg.v[PROGRAM] == HDR ? (before - app->seq.count / 2) * app->seq.cfg.v[EV] : 0,
               app->seq.cfg.v[PROGRAM] == STACK
                   ? before * app->seq.cfg.v[STEPS] * (app->seq.cfg.v[NEAR] ? -1 : 1)
                   : 0,
               app->seq.recovery);
    if (!app->seq.running)
        printf("Stopped: %s. Restores %d\n", reason(app->seq.status), rig.restores);
}
static bool command(char *line) {
    char op[30], a[40], b[40], extra;
    int n = sscanf(line, "%29s %39s %39s %c", op, a, b, &extra), v;
    if (n < 1)
        return true;
    if (n == 1 && !strcmp(op, "show"))
        show();
    else if (n == 1 && !strcmp(op, "reset"))
        select_row(rows, RESET, 1);
    else if (n == 1 && !strcmp(op, "save"))
        return save();
    else if (n == 1 && !strcmp(op, "live"))
        return draw(false);
    else if (n == 1 && !strcmp(op, "review"))
        return draw(true);
    else if (n == 1 && !strcmp(op, "run") && !app->seq.running) {
        select_row(rows, RUN, 1);
        if (!app->seq.running) {
            puts(reason(app->seq.status));
            return false;
        }
        advance(0);
    } else if (n == 1 && !strcmp(op, "cancel")) {
        __module_cbr_t7still[0].handler(MODULE_KEY_MENU);
        __module_cbr_t7still[1].handler(0);
        puts(reason(app->seq.status));
    } else if (n == 2 && number(a, &v)) {
        if (!strcmp(op, "tick"))
            advance((unsigned)v);
        else if (!strcmp(op, "focus") && v <= 1)
            app->in.focused = v;
        else if (!strcmp(op, "scene") && v <= 255)
            scene(v);
        else if (!strcmp(op, "lens") && v <= 1)
            app->in.can_confirm = app->in.can_step = v;
        else
            return false;
    } else if (n == 3 && !strcmp(op, "set") && !app->seq.running && number(b, &v)) {
        int k = option(a);
        if (k < 0 || v < specs[k].min || v > specs[k].max || (v - specs[k].min) % specs[k].step)
            return false;
        while (app->settings.v[k] != v)
            select_row(rows, k, 1);
    } else
        return false;
    return true;
}
int main(void) {
    app = t7_state();
    if (!load()) {
        fputs("Invalid configuration file\n", stderr);
        return 2;
    }
    if (__module_info_t7still.init() || !rows || !t7_connect(T7_MODEL, T7_FW, ready(), rig_driver(&rig)))
        return 2;
    scene(0);
    puts("T7 lab | show, set ID value, save, reset, live, review, run, tick ms, scene 0..255, focus "
         "0/1, lens 0/1, cancel, quit");
    char line[128];
    while (fgets(line, sizeof line, stdin) && strcmp(line, "quit\n")) {
        if (!command(line)) {
            fputs("Invalid or unavailable operation\n", stderr);
            bad = 1;
        }
    }
    if (app->seq.running) {
        stop(&app->seq, CANCELLED);
        puts("Interrupted and restored");
    }
    return __module_info_t7still.deinit() || bad;
}
