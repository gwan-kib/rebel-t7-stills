// SPDX-License-Identifier: GPL-2.0-or-later
#include "stills.h"
#include "display.inc"

const struct option_spec specs[OPTIONS] = {
#define OPT(id, ...) [id] = {__VA_ARGS__},
#include "options.inc"
#undef OPT
};

void defaults(Settings *s) {
    for (int i = 0; i < OPTIONS; i++)
        s->v[i] = specs[i].initial;
}

bool valid(const Settings *s) {
    if (!s)
        return false;
    for (int i = 0; i < OPTIONS; i++) {
        int v = s->v[i];
        const struct option_spec *p = specs + i;
        if (v < p->min || v > p->max || (v - p->min) % p->step)
            return false;
    }
    return !s->v[HIGH] || s->v[LOW] < s->v[HIGH];
}

const char *reason(enum status s) {
    static const char *const msg[] = {"OK",
                                      "Check settings / zebra order",
                                      "Requires 2000D.110",
                                      "Unavailable on 1.1.0 without verified driver",
                                      "Check still mode / Live View",
                                      "Lens needs focus drive or confirmation",
                                      "Card unavailable or full",
                                      "Insufficient or unknown memory",
                                      "Lock manual shutter and ISO",
                                      "Choose whole-stop ISO 100, 200 or 400 and higher recovery",
                                      "Shutter bracket exceeds range",
                                      "Reduce exposure: highlight risk",
                                      "Disable highlight tone priority",
                                      "Sequence active",
                                      "Cancelled",
                                      "Command or card failed",
                                      "Restore failed: check settings",
                                      "Camera busy timeout",
                                      "Invalid frame or canvas",
                                      "RAW required",
                                      "Stopped by thermal protection",
                                      "Check shutter, ISO and metering",
                                      "Missing group ID",
                                      "Select a sequence first"};
    return (unsigned)s < sizeof msg / sizeof *msg ? msg[s] : "Unknown error";
}

const char *choice(enum option k, int v) {
    static const char *const p[] = {"Off",   "Timer", "Motion", "Trap",
                                    "Stack", "HDR",   "Night",  "Dual ISO"};
    static const char *const c[] = {"Off", "Thirds", "1:1", "16:9"};
    static const char *const g[] = {"Auto", "200", "400", "800", "1600"};
    if ((unsigned)k >= OPTIONS || v < specs[k].min || v > specs[k].max)
        return "?";
    if (k == PROGRAM)
        return p[v];
    if (k == CROP)
        return c[v];
    if (k == GAIN)
        return g[v];
    if (k == NEAR)
        return v ? "Near" : "Far";
    if (specs[k].max == 1)
        return v ? "On" : "Off";
    if (!v && (k == HIGH || k == LOW || k == PEAK))
        return "Off";
    return NULL;
}

// Event kinds 0 manual/auto selection, 1 metered Auto ISO, 2 shutter.
// Never retain a stale manual value after switching to Auto or an unknown code.
bool exposure_event(Exposure *e, unsigned type, unsigned code) {
    if (type == 2) {
        e->tv = (code == 12 || (code >= 16 && code <= 152)) ? code : 0;
        return e->tv != 0;
    }
    if (type > 1)
        return false;
    unsigned iso = code >= 72 && code <= 120 ? values_iso[code - 71] : code == 128 ? 12800 : 0;
    if (type == 0) {
        e->automatic = !code;
        e->iso_seen = true;
        e->auto_iso = 0;
        e->iso = iso;
    } else if (e->automatic) {
        e->auto_iso = iso;
        e->iso = iso;
    }
    return iso || (type == 0 && !code);
}

unsigned shutter_value(unsigned tv) {
    // ML lookup in tenths of seconds below 70, reciprocal seconds above.
    return tv >= 16 && tv <= 152 ? values_shutter[tv - 15] : 0;
}

int recovery_iso(int base, int gain) {
    if (gain < 0 || gain > 4 || (base != 100 && base != 200 && base != 400))
        return 0;
    int alt = gain ? 100 << gain : base == 100 ? 800 : 1600;
    return alt > base ? alt : 0;
}
