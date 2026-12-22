// SPDX-License-Identifier: GPL-2.0-or-later
#ifndef T7_STILLS_H
#define T7_STILLS_H
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

enum option {
#define OPT(id, ...) id,
#include "options.inc"
#undef OPT
    OPTIONS
};
struct option_spec {
    const char *label;
    int initial, min, max, step;
    const char *help;
};
extern const struct option_spec specs[OPTIONS];
typedef struct {
    int v[OPTIONS];
} Settings;
enum program { OFF, INTERVAL, MOTION, TRAP, STACK, HDR, NIGHT, DUAL };
enum mode { IDLE, LIVE, REVIEW, BLOCKED };
enum status {
    OK,
    BAD_CONFIG,
    WRONG_BODY,
    NO_BACKEND,
    WRONG_MODE,
    NO_LENS,
    NO_SPACE,
    NO_MEMORY,
    NEED_MANUAL,
    BAD_ISO,
    BAD_RANGE,
    HIGHLIGHTS,
    HTP,
    BUSY,
    CANCELLED,
    IO_ERROR,
    RESTORE_ERROR,
    TIMEOUT,
    BAD_FRAME,
    NEED_RAW,
    HOT,
    NO_SIGNAL,
    BAD_GROUP,
    CHOOSE_PROGRAM
};
enum colour { CLEAR, BLUE, CYAN, GREY, YELLOW, RED, GREEN, WHITE, BLACK };
enum { BINS = 64, GRID = 16 * 12 };
struct stats {
    uint32_t bins[3][BINS], under[3], over[3], total;
};
typedef struct {
    const void *data;
    size_t bytes;
    unsigned w, h, stride; // stride in bytes
} Frame;
typedef struct {
    uint8_t *data;
    size_t bytes;
    unsigned w, h;
} Canvas;
typedef struct {
    unsigned iso, tv, auto_iso;
    bool automatic, iso_seen;
} Exposure;
typedef struct {
    enum mode mode;
    bool can_capture, can_step, can_confirm, can_bracket, can_dual;
    bool manual, raw, htp, clipped, metered, thermal_stop, ready, focused;
    int storage_frames, memory_kib; // negative means unknown
    int temperature, temp_status;   // 0 unknown, 1 sensor units, 2 calibrated C
    uint32_t frame_ms;
    Exposure exposure;
} Inputs;
typedef struct {
    uint32_t group;
    int index, frames, ev, recovery_iso;
    enum program kind;
} Shot;
// Synchronous command acknowledgement. All effects go through this boundary.
// begin snapshots transient settings. A failed begin must be side-effect free.
typedef struct {
    void *user;
    bool (*begin)(void *, uint32_t group, int count);
    bool (*step)(void *, int);
    bool (*expose)(void *, const Shot *);
    bool (*restore)(void *, enum status);
} Driver;
typedef struct {
    Settings cfg;
    Driver io;
    int done, count, recovery, base_tv, base_iso;
    uint32_t group, due, blocked_since;
    bool running, waiting, move, have_grid, prev_focus;
    uint8_t grid[GRID];
    enum status status, cause;
} Sequence;

void defaults(Settings *);
bool valid(const Settings *);
const char *reason(enum status);
const char *choice(enum option, int value);
bool exposure_event(Exposure *, unsigned type, unsigned code);
unsigned shutter_value(unsigned tv);
int recovery_iso(int base, int gain);
enum status possible(const Settings *, const Inputs *);
enum status start(Sequence *, const Settings *, const Inputs *, Driver, uint32_t group, uint32_t now);
enum status stop(Sequence *, enum status why);
enum status tick(Sequence *, const Inputs *, const Frame *preview, uint32_t now);
bool preview_ok(Frame);
bool canvas_ok(Canvas);
void draw_status(Canvas, const Settings *, const Inputs *);
enum status preview(const Settings *, enum mode, Frame, Canvas);
enum status review(const Settings *, enum mode, Frame, unsigned black, unsigned white,
                   const uint8_t cfa[4], Canvas, struct stats *);
/* Four sites in row-major order at the visible crop origin. */
enum status review_sites(const Settings *, enum mode, Frame, const unsigned black[4],
                         const unsigned white[4], const uint8_t cfa[4], Canvas, struct stats *);
#endif
