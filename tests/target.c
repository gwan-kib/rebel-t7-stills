// SPDX-License-Identifier: GPL-2.0-or-later
// Link the actual non-lab module unchanged. Simulate only its four ML imports.
#include "adapter.h"
static struct menu_entry *menu;
static unsigned matched, checks;
#define CHECK(x)                                                                                        \
    do {                                                                                                \
        checks++;                                                                                       \
        if (!(x))                                                                                       \
            return __LINE__;                                                                            \
    } while (0)

static int equal(const char *a, const char *b) {
    while (*a && *a == *b) {
        a++;
        b++;
    }
    return *a == *b;
}
int is_camera(const char *m, const char *fw) {
    return matched && equal(m, "2000D") && equal(fw, "1.1.0");
}
void menu_add(const char *name, struct menu_entry *p, int n) {
    if (equal(name, "Still") && n == ROWS)
        menu = p;
}
void menu_remove(const char *name, struct menu_entry *p, int n) {
    if (equal(name, "Still") && n == ROWS && p == menu)
        menu = NULL;
}
int snprintf(char *s, size_t size, const char *fmt, ...) {
    (void)s;
    (void)size;
    (void)fmt;
    return 0;
}
__attribute__((used, retain)) int result_count(void) { return checks; }
int contracts(void) {
    module_info_t *mod = &__module_info_t7still;
    CHECK(mod->api_magic == MODULE_MAGIC && mod->api_major == 8);
    CHECK(!equal(mod->name, "unknown") && equal(mod->name, "t7still"));
    CHECK(mod->init() && !menu);
    matched = 1;
    CHECK(!mod->init() && menu);
    App *a = t7_state();
    CHECK(a->loaded && !a->driver.expose && a->in.mode == BLOCKED);
    uint32_t value = 96;
    module_prophandler_t *p = __module_prophandlers_t7still[0];
    p->handler(p->property, NULL, &value, sizeof value);
    CHECK(!a->in.exposure.iso_seen);
    for (int k = INTERVAL; k <= DUAL; k++) {
        menu[PROGRAM].select(menu[PROGRAM].priv, 1);
        CHECK(a->settings.v[PROGRAM] == k);
        menu[RUN].select(menu[RUN].priv, 1);
        CHECK(!a->seq.running && a->seq.status == NO_BACKEND);
        CHECK(t7_frame(k, NULL, NULL, (Canvas){0}) == OK && !a->seq.done);
    }
    for (int k = 0; k < 39; k++)
        CHECK(__module_cbr_t7still[0].handler(k) == 1);
    CHECK(!mod->deinit() && !menu && !a->loaded);
    CHECK(t7_frame(10, NULL, NULL, (Canvas){0}) == WRONG_BODY);
    return 0;
}
