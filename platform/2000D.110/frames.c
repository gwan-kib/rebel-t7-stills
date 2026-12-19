// SPDX-License-Identifier: GPL-2.0-or-later
// Explicit copied-buffer adapters. No detection of cameras, addresses, or geometry.
// ML src/raw.h describes 8 samples per 7 little-endian 16-bit words.
#include "adapter.h"
static bool fits(Frame src, size_t row, void *dst, size_t available, size_t required) {
    if (!src.data || !dst || src.w < 2 || src.h < 2 || src.w > 8192 || src.h > 8192 ||
        src.stride < row || src.stride > 65536 || src.bytes < src.h * src.stride || required > available)
        return false;
    uintptr_t a = (uintptr_t)src.data, b = (uintptr_t)dst;
    return b > a ? b - a >= src.h * src.stride : a - b >= required;
}
bool t7_uyvy(Frame src, uint8_t *dst, size_t size) {
    if (src.w % 2 || !fits(src, src.w * 2, dst, size, src.w * src.h))
        return false;
    for (unsigned y = 0; y < src.h; y++) {
        const uint8_t *p = (const uint8_t *)src.data + src.stride * y;
        for (unsigned x = 0; x < src.w; x++)
            *dst++ = p[2 * x + 1];
    }
    return true;
}
bool t7_raw14(Frame src, uint16_t *dst, size_t size, unsigned factor, Frame *out) {
    // Preserve Bayer parity by sampling whole 2x2 tiles, never every nth site.
    if (!out || (uintptr_t)dst % 2 || src.w % 8 || !factor || factor > 16 || src.w > 8192 ||
        src.h > 8192)
        return false;
    unsigned w = 2 * (src.w / (2 * factor)), h = 2 * (src.h / (2 * factor));
    if (!w || !h || !fits(src, src.w / 8 * 14, dst, size, w * h * 2))
        return false;
    *out = (Frame){dst, w * h * 2, w, h, 2 * w};
    for (unsigned y = 0; y < h; y++) {
        const uint8_t *row = (const uint8_t *)src.data + ((y & ~1u) * factor + (y & 1)) * src.stride;
        for (unsigned x = 0; x < w; x++) {
            unsigned col = (x & ~1u) * factor + (x & 1), bit = (col % 8) * 14;
            const uint8_t *p = row + (col / 8) * 14 + (bit / 16) * 2;
            uint32_t pair = ((uint32_t)p[1] << 24) | ((uint32_t)p[0] << 16);
            if (col % 8 != 7)
                pair |= ((unsigned)p[3] << 8) | p[2];
            *dst++ = (uint16_t)((pair >> (18 - bit % 16)) & 16383);
        }
    }
    return true;
}
