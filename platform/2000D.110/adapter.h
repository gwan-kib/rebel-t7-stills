// SPDX-License-Identifier: GPL-2.0-or-later
#ifndef T7_ADAPTER_H
#define T7_ADAPTER_H
#include "stills.h"
#include "config.h"
#include "menu.h"
#include "module.h"
#define T7_MODEL 0x432
#define T7_FW 110
enum { RUN = OPTIONS, READOUT, HEALTH, RESET, ROWS };
extern module_info_t __module_info_t7still;
extern module_cbr_t __module_cbr_t7still[];
extern module_config_t __module_config_t7still[];
extern module_prophandler_t *__module_prophandlers_t7still[];
// For use by a serialized event pump. All buffer ownership remains with the caller.
struct Review {
    Frame raw;
    unsigned black, white;
    uint8_t pattern[4];
};
typedef struct {
    Inputs in;
    Settings settings;
    Sequence seq;
    struct stats hist;
    Driver driver;
    uint32_t clock, group;
    enum status draw_error;
    bool loaded;
} App;
bool t7_raw14(Frame, uint16_t *, size_t, unsigned, Frame *);
bool t7_uyvy(Frame, uint8_t *, size_t);
App *t7_state(void);
enum status t7_frame(uint32_t now, const Frame *y, const struct Review *r, Canvas out);
#ifdef T7_LAB
bool t7_connect(unsigned model, unsigned firmware, Inputs source, Driver d);
#endif
#endif
