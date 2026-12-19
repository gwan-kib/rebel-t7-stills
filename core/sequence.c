// SPDX-License-Identifier: GPL-2.0-or-later
#include "stills.h"

static int frames(const int *v) {
    switch (v[PROGRAM]) {
    case STACK:
        return v[STACK_N];
    case HDR:
        return v[HDR_N];
    case NIGHT:
        return v[NIGHT_N];
    case DUAL:
        return 1;
    default:
        return v[COUNT];
    }
}

static enum status check(const Settings *s, const Inputs *in, bool initial) {
    if (!valid(s))
        return BAD_CONFIG;
    if (!s->v[PROGRAM])
        return CHOOSE_PROGRAM;
    const int *v = s->v;
    int p = v[PROGRAM];
    if (in->thermal_stop)
        return HOT;
    if (in->mode == BLOCKED)
        return NO_BACKEND;
    if (in->mode != LIVE && in->mode != IDLE && (initial || in->mode != REVIEW))
        return WRONG_MODE;
    if (!in->can_capture)
        return NO_BACKEND;
    if (in->storage_frames < (initial ? frames(v) : 1))
        return NO_SPACE;
    if (in->memory_kib < 64)
        return NO_MEMORY;
    if ((p == STACK || p == MOTION) && in->mode != LIVE && in->mode != REVIEW)
        return WRONG_MODE;
    if ((p == STACK && !in->can_step) || (p == TRAP && !in->can_confirm))
        return NO_LENS;
    Exposure e = in->exposure;
    if (p == HDR || p == NIGHT) {
        if (!in->manual || !e.iso || e.automatic || e.tv < 16 || e.tv > 152)
            return NEED_MANUAL;
        if (p == HDR) {
            if (!in->can_bracket)
                return NO_BACKEND;
            int range = 8 * v[EV] * (v[HDR_N] / 2);
            if (initial && ((int)e.tv - range < 16 || (int)e.tv + range > 152))
                return BAD_RANGE;
        }
    }
    if (p == DUAL) {
        if (!in->can_dual)
            return NO_BACKEND;
        if (!in->raw)
            return NEED_RAW;
        if (in->htp)
            return HTP;
        if (!in->metered || !e.iso || e.tv < 16 || e.tv > 152 || e.automatic)
            return NO_SIGNAL;
        if (in->clipped)
            return HIGHLIGHTS;
        if (!recovery_iso((int)e.iso, v[GAIN]))
            return BAD_ISO;
    }
    return OK;
}
enum status possible(const Settings *s, const Inputs *in) { return check(s, in, true); }

enum status stop(Sequence *q, enum status why) {
    if (!q->running)
        return q->status;
    q->running = false;
    q->cause = why;
    q->status = q->io.restore(q->io.user, why) ? why : RESTORE_ERROR;
    return q->status;
}

enum status start(Sequence *q, const Settings *s, const Inputs *in, Driver io, uint32_t group,
                  uint32_t now) {
    if (q->running)
        return BUSY;
    if (q->status == RESTORE_ERROR)
        return RESTORE_ERROR;
    enum status err = possible(s, in);
    if (err)
        return q->status = err;
    if (!group)
        return q->status = BAD_GROUP;
    if (!io.begin || !io.expose || !io.restore || (s->v[PROGRAM] == STACK && !io.step))
        return q->status = NO_BACKEND;
    int count = frames(s->v);
    if (!io.begin(io.user, group, count))
        return q->status = IO_ERROR;
    *q = (Sequence){.cfg = *s,
                    .io = io,
                    .count = count,
                    .running = true,
                    .group = group,
                    .base_tv = (int)in->exposure.tv,
                    .base_iso = (int)in->exposure.iso,
                    .recovery =
                        s->v[PROGRAM] == DUAL ? recovery_iso((int)in->exposure.iso, s->v[GAIN]) : 0,
                    .prev_focus = in->focused,
                    .due = now + (s->v[PROGRAM] == INTERVAL ? s->v[DELAY] * 1000 : 0)};
    return OK;
}

// Compare a grid of 2x2 samples. Require four changed cells, not one noisy pixel.
static bool motion(Sequence *q, Frame f) {
    int threshold = 60 - 5 * q->cfg.v[SENSE], hits = 0;
    for (int y = 0; y < 12; y++)
        for (int x = 0; x < 16; x++) {
            int k = y * 16 + x;
            const uint8_t *p =
                (const uint8_t *)f.data + (y * (f.h - 1) / 12) * f.stride + x * (f.w - 1) / 16;
            int l = (p[0] + p[1] + p[f.stride] + p[f.stride + 1]) / 4;
            int d = l - q->grid[k];
            if (d >= threshold || d <= -threshold)
                hits++;
            q->grid[k] = (uint8_t)l;
        }
    bool trigger = q->have_grid && hits >= 4;
    q->have_grid = true;
    return trigger;
}

enum status tick(Sequence *q, const Inputs *in, const Frame *f, uint32_t now) {
    if (!q->running)
        return q->status;
    enum status err = check(&q->cfg, in, false);
    if (err)
        return stop(q, err);
    const int *v = q->cfg.v;
    int p = v[PROGRAM];
    if (!in->ready || in->mode == REVIEW) {
        if (!q->waiting) {
            q->waiting = true;
            q->blocked_since = now;
        }
        q->have_grid = false;
        if (now - q->blocked_since >= 60000)
            return stop(q, TIMEOUT);
        return OK;
    }
    // The first ready sample establishes a baseline. Events during a gap
    // may already be stale and must never queue a trap release.
    if (q->waiting)
        q->prev_focus = in->focused;
    q->waiting = false;
    if (p == NIGHT || p == HDR || p == DUAL) {
        // Drivers may restore Tv after each frame or leave the previous
        // acknowledged bracket setting in place. Reject unrelated changes.
        int previous = q->base_tv;
        if (p == HDR && q->done)
            previous -= 8 * (q->done - 1 - q->count / 2) * v[EV];
        int tv = (int)in->exposure.tv;
        if ((int)in->exposure.iso != q->base_iso || (tv != q->base_tv && tv != previous))
            return stop(q, NO_SIGNAL);
    }
    bool triggered = true;
    if (p == MOTION) {
        if (!f || !preview_ok(*f) || f->w < 32 || f->h < 24)
            return stop(q, BAD_FRAME);
        triggered = motion(q, *f);
    } else if (p == TRAP) {
        triggered = in->focused && !q->prev_focus;
        q->prev_focus = in->focused;
    }
    // Signed distance is wrap-safe for horizons below 2^31 ms.
    if (!triggered || (int32_t)(now - q->due) < 0)
        return OK;
    if (q->move) {
        if (!q->io.step(q->io.user, (v[NEAR] ? -1 : 1) * v[STEPS]))
            return stop(q, IO_ERROR);
        q->move = false;
        q->due = now + v[SETTLE];
        return OK;
    }
    int offset = p == HDR ? (q->done - q->count / 2) * v[EV] : 0;
    Shot shot = {q->group, q->done, q->count, offset, q->recovery, p};
    if (!q->io.expose(q->io.user, &shot))
        return stop(q, IO_ERROR);
    if (++q->done == q->count)
        return stop(q, OK);
    q->move = p == STACK;
    int spacing = p == INTERVAL ? v[PERIOD] * 1000 : (p == TRAP || p == MOTION) ? v[COOL] : 0;
    q->due = now + spacing;
    return OK;
}
