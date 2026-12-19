/**
 * Post-process CR2 images obtained with the Dual ISO module
 * (deinterlace, blend the two exposures, output a 16-bit DNG with much cleaner shadows)
 *
 * Technical details: https://dl.dropboxusercontent.com/u/4124919/bleeding-edge/isoless/dual_iso.pdf
 */
/*
 * Copyright (C) 2013 Magic Lantern Team
 *
 * This program is free software; you can redistribute it and/or
 * modify it under the terms of the GNU General Public License
 * as published by the Free Software Foundation; either version 2
 * of the License, or (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program; if not, write to the
 * Free Software Foundation, Inc.,
 * 51 Franklin Street, Fifth Floor,
 * Boston, MA  02110-1301, USA.
 */

/* Adapted for t7-stills. One isolated job over pipes, no filenames or
 * shell utilities. Keep upstream mean23, field detection, EV matching,
 * alias handling, stripe correction and 2x2 chroma smoothing. */
#define EV_RESOLUTION 65536

static int is_bright[4];
#define BRIGHT_ROW (is_bright[y % 4])

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <ctype.h>
#include <unistd.h>
#include <fcntl.h>
#include <limits.h>

#include "../../src/raw.h"
#define printf(...) fprintf(stderr, __VA_ARGS__)

#include "wirth.h"  /* fast median, generic implementation (also kth_smallest) */
#include "optmed.h" /* fast median for small common array sizes (3, 7, 9...) */

#include "dither.h"
int chroma_smooth_method = 2;
int fix_pink_dots = 0;
int fix_bad_pixels = 1;
int use_fullres = 1;
int use_alias_map = 1;
int use_stripe_fix = 1;


static int sensor_rggb;
#define FAIL(fmt,...) { fprintf(stderr, "Error: "); fprintf(stderr, fmt, ## __VA_ARGS__); fprintf(stderr, "\n"); exit(1); }
#define CHECK(ok, fmt,...) { if (!(ok)) FAIL(fmt, ## __VA_ARGS__); }

static void* malloc_or_die(size_t size)
{
    void* p = malloc(size);
    CHECK(p, "malloc");
    return p;
}

/* replace all malloc calls with malloc_or_die (if any call fails, abort right away) */
#define malloc(size) malloc_or_die(size)

#define COERCE(x,lo,hi) MAX(MIN((x),(hi)),(lo))
#define COUNT(x)        ((int)(sizeof(x)/sizeof((x)[0])))

#define MIN(a,b) \
   ({ typeof ((a)+(b)) _a = (a); \
      typeof ((a)+(b)) _b = (b); \
     _a < _b ? _a : _b; })

#define MAX(a,b) \
   ({ typeof ((a)+(b)) _a = (a); \
       typeof ((a)+(b)) _b = (b); \
     _a > _b ? _a : _b; })

#define ABS(a) \
   ({ __typeof__ (a) _a = (a); \
     _a > 0 ? _a : -_a; })

#define SGN(a) \
   ((a) > 0 ? 1 : -1 )

/* conversion from linear to EV space and back, with range checking */
/* when no range checking is needed, just access the array directly */
#define EV2RAW(x) ev2raw[COERCE(x, -10*EV_RESOLUTION, 14*EV_RESOLUTION-1)]
#define RAW2EV(x) raw2ev[COERCE(x, 0, 0xFFFFF)]

struct raw_info raw_info = {
    .api_version = 1,
    .bits_per_pixel = 16,
    .black_level = 2048,
    .white_level = 15000,
    .cfa_pattern = 0x02010100,          // Red  Green  Green  Blue
    .calibration_illuminant1 = 1,       // Daylight
};

static int hdr_check();
static int hdr_interpolate();
static int black_subtract(int left_margin, int top_margin);
static int black_subtract_simple(int left_margin, int top_margin);
static void white_detect(int* white_dark, int* white_bright);

static inline int raw_get_pixel16(int x, int y)
{
    uint16_t * buf = raw_info.buffer;
    int value = buf[x + y * raw_info.width];
    return value;
}

static inline void raw_set_pixel16(int x, int y, int value)
{
    uint16_t * buf = raw_info.buffer;
    buf[x + y * raw_info.width] = value;
}

static inline int raw_get_pixel32(int x, int y)
{
    uint32_t * buf = raw_info.buffer;
    int value = buf[x + y * raw_info.width];
    return value;
}

static inline void raw_set_pixel32(int x, int y, int value)
{
    uint32_t * buf = raw_info.buffer;
    buf[x + y * raw_info.width] = value;
}

static inline int raw_get_pixel20(int x, int y)
{
    uint32_t * buf = raw_info.buffer;
    int value = buf[x + y * raw_info.width];
    return value & 0xFFFFF;
}

static inline void raw_set_pixel20(int x, int y, int value)
{
    uint32_t * buf = raw_info.buffer;
    buf[x + y * raw_info.width] = COERCE(value, 0, 0xFFFFF);
}

int raw_get_pixel(int x, int y) {
    return raw_get_pixel16(x,y);
}

/* from 14 bit to 16 bit */
int raw_get_pixel_14to16(int x, int y) {
    return (raw_get_pixel16(x,y) << 2) & 0xFFFF;
}

/* from 14 bit to 20 bit */
int raw_get_pixel_14to20(int x, int y) {
    return (raw_get_pixel16(x,y) << 6) & 0xFFFFF;
}

/* from 20 bit to 16 bit */
int raw_get_pixel_20to16(int x, int y) {
    return (raw_get_pixel32(x,y) >> 4) & 0xFFFF;
}

void raw_set_pixel_20to16(int x, int y, int value) {
    raw_set_pixel16(x, y, value >> 4);
}

void raw_set_pixel_20to16_rand(int x, int y, int value) {
    /* To avoid posterization, it's a good idea to add some noise before rounding */
    /* The sweet spot seems to be with Gaussian noise of stdev=0.5, http://www.magiclantern.fm/forum/index.php?topic=10895.msg107972#msg107972 */
    raw_set_pixel16(x, y, COERCE((int)(value / 16.0 + fast_randn05() + 0.5), 0, 0xFFFF));
}

static void white_detect(int* white_dark, int* white_bright)
{
    /* sometimes the white level is much lower than 15000; this would cause pink highlights */
    /* workaround: consider the white level as a little under the maximum pixel value from the raw file */
    /* caveat: bright and dark exposure may have different white levels, so we'll take the minimum value */
    /* side effect: if the image is not overexposed, it may get brightened a little; shouldn't hurt */

    int whites[2]         = {  0,    0};
    int discard_pixels[2] = { 10,   50}; /* discard the brightest N pixels */
    int safety_margins[2] = {100, 1500}; /* use a higher safety margin for the higher ISO */
    /* note: with the high-ISO WL underestimated by 1500, you would lose around 0.15 EV of non-aliased detail */

    int* pixels[2];
    int max_pix = raw_info.width * raw_info.height / 2 / 9;
    pixels[0] = malloc(max_pix * sizeof(pixels[0][0]));
    pixels[1] = malloc(max_pix * sizeof(pixels[0][0]));
    int counts[2] = {0, 0};

    /* collect all the pixels and find the k-th max, thus ignoring hot pixels */
    /* change the sign in order to use kth_smallest_int */
    for (int y = raw_info.active_area.y1; y < raw_info.active_area.y2; y += 3)
    {
        for (int x = raw_info.active_area.x1; x < raw_info.active_area.x2; x += 3)
        {
            int pix = raw_get_pixel16(x, y);

            #define BIN_IDX is_bright[y%4]
            counts[BIN_IDX] = MIN(counts[BIN_IDX], max_pix-1);
            pixels[BIN_IDX][counts[BIN_IDX]] = -pix;
            counts[BIN_IDX]++;
            #undef BIN_IDX
        }
    }

    whites[0] = -kth_smallest_int(pixels[0], counts[0], discard_pixels[0]) - safety_margins[0];
    whites[1] = -kth_smallest_int(pixels[1], counts[1], discard_pixels[1]) - safety_margins[1];

    /* we assume 14-bit input data; out-of-range white levels may cause crash */
    *white_dark = COERCE(whites[0], 10000, 16383);
    *white_bright = COERCE(whites[1], 5000, 16383);

    printf("White levels    : %d %d\n", *white_dark, *white_bright);

    free(pixels[0]);
    free(pixels[1]);
}

static int black_subtract(int left_margin, int top_margin)
{

    if (left_margin < 10 || top_margin < 10)
    {
        printf("Black borders   : N/A\n");
        return 1;
    }

    printf("Black borders   : %d left, %d top\n", left_margin, top_margin);

    int w = raw_info.width;
    int h = raw_info.height;

    int* vblack = malloc(h * sizeof(int) * 2);
    int* hblack = malloc(w * sizeof(int));
    int* aux = malloc(MAX(w, h * 2) * sizeof(int));
    uint16_t * blackframe = malloc(w * h * sizeof(uint16_t));

    /* data above this may be gibberish */
    /* tight fit, any similar trouble would require changing the algorithm */
    int ymin = (top_margin-8-3) & ~3;
    int ymax = ymin + 8;

    /* estimate vertical correction for each line */
    for (int k = 0; k < 2; k++)
    {
       for (int y = ymin; y < h; y++)
       {
            /* use median instead of averaging, to ignore hot pixels */
           int samples[256];
           int num = 0;
           for (int x = 2 + k; x < left_margin - 8 && num < COUNT(samples); x+=2, num++)
           {
               samples[num] = raw_get_pixel16(x, y);
           }
           vblack[y * 2 + k] = median_int_wirth(samples, num);
       }
    }
    /* perform some slight filtering (averaging) so we don't add noise to the image */
    for (int y = ymin; y < h; y++)
    {
        int avg0 = 0;
        int avg1 = 0;
        int num = 0;
        int y2 = MAX(y - 10*4, ymin + y % 4 - ymin % 4);
        if (y2 < ymin) y2 += 4; // for the case when (y % 4) < (ymin % 4)
        for (; y2 < y + 10*4; y2 += 4)
        {
            if (y2 >= h) break;
            avg0 += vblack[y2 * 2];
            avg1 += vblack[y2 * 2 + 1];
            num++;
        }
        if (num > 0)
        {
            avg0 /= num;
            avg1 /= num;
            aux[y * 2] = avg0;
            aux[y * 2 + 1] = avg1;
        }
        else
        {
            aux[y * 2] = vblack[y * 2];
            aux[y * 2 + 1] = vblack[y * 2 + 1];
        }
    }

    memcpy(vblack, aux, h * sizeof(vblack[0]) * 2);

    double avg_black = 0;

    /* update the dark frame and compute the average black level */
    for (int y = ymin; y < h; y++)
    {
        for (int k = 0; k < 2; k++)
        {
           for (int x = k; x < w; x+=2)
           {
              blackframe[x + y*w] = vblack[y * 2 + k];
           }
           avg_black += vblack[y * 2 + k];
        }
    }
    avg_black /= 2 * (h - ymin);

    /* estimate horizontal drift for each channel */
    for (int k = 0; k < 4; k++)
    {
        int y0 = ymin + k;
        int offset = 0;
        {
            /* use median instead of averaging, to ignore hot pixels */
            int samples[256];
            int num = 0;
            for (int y = y0; y < ymax && num < COUNT(samples); y += 4, num++)
            {
                samples[num] = blackframe[y*w];
            }
            offset = median_int_wirth(samples, num);
        }

        /* try to fix banding that repeats every 8 pixels */
        for (int xg = 0; xg < 8; xg++)
        {
            for (int x = xg; x < w; x += 8)
            {
                int num = 0;
                int avg = 0;
                for (int y = y0; y < ymax; y += 4)
                {
                    avg += raw_get_pixel16(x, y) - offset;
                    num++;
                }
                hblack[x] = avg / num;
            }

            /* perform some stronger filtering (averaging), since this data is a lot noisier */
            /* if we don't do that, we will add some strong FPN to the image */
            for (int x = xg; x < w; x += 8)
            {
                int avg = 0;
                int num = 0;
                /* there is no need to start the next loop at the lowest value */
                /* let us simply skip all them at once using MAX */
                int x2 = MAX(x - 1024, x % 8);
                for (; x2 < x + 1024; x2 += 8)
                {
                    if (x2 >= w) break;
                    avg += hblack[x2];
                    num++;
                }
                avg /= num;
                aux[x] = avg;
            }
            memcpy(hblack, aux, w * sizeof(hblack[0]));

            /* update the dark frame */
            for (int y = y0; y < h; y += 4)
                for (int x = xg; x < w; x += 8)
                    blackframe[x + y*w] += hblack[x];
        }
    }

    /* subtract the dark frame, keeping the average black level */
    for (int y = ymin; y < h; y++)
    {
        for (int x = 0; x < w; x++)
        {
            int p = raw_get_pixel16(x, y);
            int black_delta = avg_black - blackframe[x + y*w];
            p += black_delta;
            p = COERCE(p, 0, 16383);
            raw_set_pixel16(x, y, p);
        }
    }

    raw_info.black_level = (int) avg_black;
    printf("Black level     : %d\n", raw_info.black_level);

    free(vblack);
    free(hblack);
    free(blackframe);
    free(aux);
    return 1;
}

static int black_subtract_simple(int left_margin, int top_margin)
{
    if (left_margin < 10) return 0;
    if (top_margin < 10) return 0;

    int h = raw_info.height;

    /* median value from left OB bar */
    int* samples = malloc(left_margin * h * sizeof(samples[0]));

    int num = 0;
    for (int y = top_margin + 20; y < h - 20; y++)
    {
        for (int x = 16; x < left_margin - 16; x++)
        {
            int p = raw_get_pixel20(x, y);
            samples[num++] = p;
        }
    }

    CHECK(num>0, "no masked columns");
    int new_black = median_int_wirth(samples, num);

    free(samples); samples = 0;

    int black_delta = raw_info.black_level - new_black;

    printf("Black adjust    : %d\n", (int)black_delta);
    raw_info.black_level -= black_delta;
    raw_info.white_level -= black_delta;

    return 1;
}

static void compute_black_noise(int x1, int x2, int y1, int y2, int dx, int dy, double* out_mean, double* out_stdev, int (*raw_get_pixel)(int x, int y))
{
    long long black = 0;
    int num = 0;
    /* compute average level */
    for (int y = y1; y < y2; y += dy)
    {
        for (int x = x1; x < x2; x += dx)
        {
            black += raw_get_pixel(x, y);
            num++;
        }
    }

    double mean = (double) black / num;

    /* compute standard deviation */
    double stdev = 0;
    for (int y = y1; y < y2; y += dy)
    {
        for (int x = x1; x < x2; x += dx)
        {
            double dif = raw_get_pixel(x, y) - mean;
            stdev += dif * dif;
        }
    }
    stdev /= (num-1);
    stdev = sqrt(stdev);

    if (num == 0)
    {
        mean = raw_info.black_level;
        stdev = 8; /* default to 11 stops of DR */
    }

    *out_mean = mean;
    *out_stdev = stdev;
}

/* quick check to see if this looks like a HDR frame */
static int hdr_check()
{
    int black = raw_info.black_level;
    int white = raw_info.white_level;

    /* ignore the last half-stop (we don't know the white level accurately at this point) */
    white = (white - black) * 0.707 + black;

    int w = raw_info.width;
    int h = raw_info.height;

    static double raw2ev[16384];

    for (int i = 0; i < 16384; i++)
        raw2ev[i] = log2(MAX(1, i - black));

    double avg_ev = 0;
    int num = 0;
    for (int y = 2; y < h-2; y ++)
    {
        for (int x = 2; x < w-2; x ++)
        {
            int p = raw_get_pixel16(x, y);
            int p2 = raw_get_pixel16(x, y+2);
            if ((p > black+32 || p2 > black+32) && p < white && p2 < white)
            {
                avg_ev += ABS(raw2ev[p2] - raw2ev[p]);
                num++;
            }
        }
    }

    if (!num) return 0;
    avg_ev /= num;

    if (avg_ev > 0.5)
        return 1;

    return 0;
}
static int identify_bright_and_dark_fields(int rggb)
{
    /* first we need to know which lines are dark and which are bright */
    /* the pattern is not always the same, so we need to autodetect it */

    /* it may look like this */                       /* or like this */
    /*
               ab cd ef gh  ab cd ef gh               ab cd ef gh  ab cd ef gh

            0  RG RG RG RG  RG RG RG RG            0  rg rg rg rg  rg rg rg rg
            1  gb gb gb gb  gb gb gb gb            1  gb gb gb gb  gb gb gb gb
            2  rg rg rg rg  rg rg rg rg            2  RG RG RG RG  RG RG RG RG
            3  GB GB GB GB  GB GB GB GB            3  GB GB GB GB  GB GB GB GB
            4  RG RG RG RG  RG RG RG RG            4  rg rg rg rg  rg rg rg rg
            5  gb gb gb gb  gb gb gb gb            5  gb gb gb gb  gb gb gb gb
            6  rg rg rg rg  rg rg rg rg            6  RG RG RG RG  RG RG RG RG
            7  GB GB GB GB  GB GB GB GB            7  GB GB GB GB  GB GB GB GB
            8  RG RG RG RG  RG RG RG RG            8  rg rg rg rg  rg rg rg rg
    */

    /* white level is not yet known, just use a rough guess */
    int white = 10000;
    int black = raw_info.black_level;

    int w = raw_info.width;
    int h = raw_info.height;

    /* build 4 little histograms */
    int hist_size = 16384 * sizeof(int);
    int* hist[4];
    for (int i = 0; i < 4; i++)
    {
        hist[i] = malloc(hist_size);
        memset(hist[i], 0, hist_size);
    }

    int y0 = (raw_info.active_area.y1 + 3) & ~3;

    /* to simplify things, analyze an identical number of bright and dark lines */
    for (int y = y0; y < h/4*4; y++)
    {
        for (int x = 0; x < w; x++)
        {
            if ((x%2) != (y%2))
            {
                /* only check the green pixels */
                hist[y%4][raw_get_pixel16(x,y) & 16383]++;
            }
        }
    }

    int hist_total = 0;
    for (int i = 0; i < 16384; i++)
        hist_total += hist[0][i];



    /* choose the highest percentile that is not overexposed */
    /* but not higher than 99.8, to keep a tiny bit of robustness (specular highlights may play dirty tricks) */
    int acc[4] = {0};
    int raw[4] = {0};
    int off[4] = {0};
    int ref;
    int ref_max = hist_total * 0.998;
    int ref_off = hist_total * 0.05;
    for (ref = 0; ref < ref_max; ref++)
    {

        for (int i = 0; i < 4; i++)
        {
            while (acc[i] < ref)
            {
                acc[i] += hist[i][raw[i]];
                raw[i]++;

            }
        }

        if (ref < ref_off)
        {
            if (MAX(MAX(raw[0], raw[1]), MAX(raw[2], raw[3])) < black + (white-black) / 4)
            {
                /* try to remove the black offset by estimating it from relatively dark pixels */
                off[0] = raw[0];
                off[1] = raw[1];
                off[2] = raw[2];
                off[3] = raw[3];
            }
        }

        if ((raw[0] >= white) + (raw[1] >= white) + (raw[2] >= white) + (raw[3] >= white) >= 2)
        {
            /* stop when at least two accumulators reach clipping */
            break;
        }
    }

    for (int i = 0; i < 4; i++)
    {
        free(hist[i]); hist[i] = 0;
    }

    /* remove black offsets */
    raw[0] -= off[0];
    raw[1] -= off[1];
    raw[2] -= off[2];
    raw[3] -= off[3];

    /* very crude way to compute median */
    int sorted_bright[4];
    memcpy(sorted_bright, raw, sizeof(sorted_bright));
    {
        for (int i = 0; i < 4; i++)
        {
            for (int j = i+1; j < 4; j++)
            {
                if (sorted_bright[i] > sorted_bright[j])
                {
                    double aux = sorted_bright[i];
                    sorted_bright[i] = sorted_bright[j];
                    sorted_bright[j] = aux;
                }
            }
        }
    }
    double median_bright = (sorted_bright[1] + sorted_bright[2]) / 2;

    for (int i = 0; i < 4; i++)
        is_bright[i] = raw[i] > median_bright;

    printf("ISO pattern     : %c%c%c%c %s\n", is_bright[0] ? 'B' : 'd', is_bright[1] ? 'B' : 'd', is_bright[2] ? 'B' : 'd', is_bright[3] ? 'B' : 'd', rggb ? "RGGB" : "GBRG");

    if (is_bright[0] + is_bright[1] + is_bright[2] + is_bright[3] != 2)
    {
        printf("Bright/dark detection error\n");
        return 0;
    }

    if (is_bright[0] == is_bright[2] || is_bright[1] == is_bright[3])
    {
        printf("Interlacing method not supported\n");
        return 0;
    }
    return 1;
}

#if 0
typedef int (*CritFunc)(int);
// crit returns negative if the tested value is too high, positive if too low, 0 if perfect

static int bin_search(int lo, int hi, CritFunc crit)
{
    if (lo >= hi-1) return lo;
    int m = (lo+hi)/2;
    int c = crit(m);
    if (c == 0) return m;
    if (c > 0) return bin_search(m, hi, crit);
    return bin_search(lo, m, crit);
}
#endif

static int mean2(int a, int b, int white, int* err);

static int match_exposures(double* corr_ev, int* white_darkened)
{
    /* guess ISO - find the factor and the offset for matching the bright and dark images */
    int black20 = raw_info.black_level;
    int white20 = MIN(raw_info.white_level, *white_darkened);
    int black = black20/16;
    int white = white20/16;
    int clip0 = white - black;
    int clip  = clip0 * 0.95;    /* there may be nonlinear response in very bright areas */

    int w = raw_info.width;
    int h = raw_info.height;
    int y0 = raw_info.active_area.y1 + 2;

    /* quick interpolation for matching */
    int* dark   = malloc(w * h * sizeof(dark[0]));
    int* bright = malloc(w * h * sizeof(bright[0]));
    memset(dark, 0, w * h * sizeof(dark[0]));
    memset(bright, 0, w * h * sizeof(bright[0]));

    for (int y = y0; y < h-2; y += 3)
    {
        int* native = BRIGHT_ROW ? bright : dark;
        int* interp = BRIGHT_ROW ? dark : bright;

        for (int x = 0; x < w; x += 3)
        {
            int pa = raw_get_pixel_20to16(x, y-2) - black;
            int pb = raw_get_pixel_20to16(x, y+2) - black;
            int pn = raw_get_pixel_20to16(x, y) - black;
            int pi = (pa + pb + 1) / 2;
            if (pa >= clip || pb >= clip) pi = clip0;               /* pixel too bright? discard */
            if (pi >= clip) pn = clip0;                             /* interpolated pixel not good? discard the other one too */
            interp[x + y * w] = pi;
            native[x + y * w] = pn;
        }
    }

    /*
     * Robust line fit (match unclipped data):
     * - use (median_bright, median_dark) as origin
     * - select highlights between 98 and 99.9th percentile to find the slope (ISO)
     * - choose the slope that explains the largest number of highlight points (inspired from RANSAC)
     *
     * Rationale:
     * - exposure matching is important to be correct in bright_highlights (which are combined with dark_midtones)
     * - low percentiles are likely affected by noise (this process is essentially a histogram matching)
     * - as ad-hoc as it looks, it's the only method that passed all the test samples so far.
     */
    int nmax = (w+2) * (h+2) / 9;   /* downsample by 3x3 for speed */
    int * tmp = malloc(nmax * sizeof(tmp[0]));

    /* median_bright */
    int n = 0;
    for (int y = y0; y < h-2; y += 3)
    {
        for (int x = 0; x < w; x += 3)
        {
             int b = bright[x + y*w];
             if (b >= clip) continue;
             tmp[n++] = b;
        }
    }
    if (n < 128) { free(tmp); free(dark); free(bright); return 0; }
    int bmed = median_int_wirth(tmp, n);



    /* also compute the range for bright pixels (used to find the slope) */
    int b_lo = kth_smallest_int(tmp, n, (long long)n*98/100);
    int b_hi = kth_smallest_int(tmp, n, n*99.9/100);

    /* median_dark */
    n = 0;
    for (int y = y0; y < h-2; y += 3)
    {
        for (int x = 0; x < w; x += 3)
        {
             int d = dark[x + y*w];
             int b = bright[x + y*w];
             if (b >= clip) continue;
             tmp[n++] = d;
        }
    }
    int dmed = median_int_wirth(tmp, n);



    /* select highlights used to find the slope (ISO) */
    /* (98th percentile => up to 2% highlights) */
    int hi_nmax = nmax/50+1;
    int hi_n = 0;
    int* hi_dark = malloc(hi_nmax * sizeof(hi_dark[0]));
    int* hi_bright = malloc(hi_nmax * sizeof(hi_bright[0]));

    for (int y = y0; y < h-2; y += 3)
    {
        for (int x = 0; x < w; x += 3)
        {
             int d = dark[x + y*w];
             int b = bright[x + y*w];
             if (b >= b_hi) continue;
             if (b <= b_lo) continue;
             if (hi_n >= hi_nmax) break;
             hi_dark[hi_n] = d;
             hi_bright[hi_n] = b;
             hi_n++;
             if (hi_n >= hi_nmax) break;
        }
    }

    double a = 0;
    double b = 0;

    int best_score = 0;
    for (double ev = 0; ev < 6; ev += 0.002)
    {
        double test_a = pow(2, -ev);
        double test_b = dmed - bmed * test_a;

        int score = 0;
        for (int i = 0; i < hi_n; i++)
        {
            int d = hi_dark[i];
            int b = hi_bright[i];
            int e = d - (b*test_a + test_b);
            if (ABS(e) < 50) score++;
        }
        if (score > best_score)
        {
            best_score = score;
            a = test_a;
            b = test_b;

        }
    }
    free(hi_dark); hi_dark = 0;
    free(hi_bright); hi_bright = 0;
    free(tmp); tmp = 0;

    free(dark);
    free(bright);

    if (!(a > 0)) return 0;
    /* apply the correction */
    double b20 = b * 16;
    for (int y = 0; y < h; y ++)
    {
        for (int x = 0; x < w; x ++)
        {
            int p = raw_get_pixel32(x, y);
            if (p == 0) continue;

            if (BRIGHT_ROW)
            {
                /* bright exposure: darken and apply the black offset (fixme: why not half?) */
                p = (p - black20) * a + black20 + b20*a;
            }
            else
            {
                p = p - b20 + b20*a;
            }

            /* out of range? */
            /* note: this breaks M24-1127 */
            p = COERCE(p, 0, 0xFFFFF);

            raw_set_pixel20(x, y, p);
        }
    }
    *white_darkened = (white20 - black20 + b20) * a + black20;


    double factor = 1/a;
    if (factor < 1.2 || !isfinite(factor))
    {
        printf("Doesn't look like interlaced ISO\n");
        factor = 1;
        return 0;
    }

    *corr_ev = log2(factor);

    printf("ISO difference  : %.2f EV (%d)\n", log2(factor), (int)round(factor*100));
    printf("Black delta     : %.2f\n", b/4); /* we want to display black delta for the 14-bit original data, but we have computed it from 16-bit data */
    return 1;
}

static int mean2(int a, int b, int white, int* err)
{
    if (a >= white || b >= white)
    {
        if (err) *err = 10000000;
        return white;
    }

    int m = (a + b) / 2;

    if (err)
        *err = ABS(a - b);

    return m;
}

static int mean3(int a, int b, int c, int white, int* err)
{
    int m = (a + b + c) / 3;

    if (err)
        *err = MAX(MAX(ABS(a - m), ABS(b - m)), ABS(c - m));

    if (a >= white || b >= white || c >= white)
        return MAX(m, white);

    return m;
}

/* various chroma smooth filters */
/* (trick to avoid duplicate code) */

#define CHROMA_SMOOTH_2X2
#include "chroma_smooth.c"
#undef CHROMA_SMOOTH_2X2

#define CHROMA_SMOOTH_3X3
#include "chroma_smooth.c"
#undef CHROMA_SMOOTH_3X3

#define CHROMA_SMOOTH_5X5
#include "chroma_smooth.c"
#undef CHROMA_SMOOTH_5X5

static void chroma_smooth(uint32_t * inp, uint32_t * out, int* raw2ev, int* ev2raw)
{
    switch (chroma_smooth_method)
    {
        case 2:
            chroma_smooth_2x2(inp, out, raw2ev, ev2raw);
            break;
        case 3:
            chroma_smooth_3x3(inp, out, raw2ev, ev2raw);
            break;
        case 5:
            chroma_smooth_5x5(inp, out, raw2ev, ev2raw);
            break;
    }
}

static inline int FC(int row, int col)
{
    if ((row%2) == 0 && (col%2) == 0)
        return 0;  /* red */
    else if ((row%2) == 1 && (col%2) == 1)
        return 2;  /* blue */
    else
        return 1;  /* green */
}

static void find_and_fix_bad_pixels(int dark_noise, int bright_noise, int* raw2ev, int* ev2raw)
{
    int w = raw_info.width;
    int h = raw_info.height;

    int black = raw_info.black_level;

    (void)bright_noise; (void)ev2raw;
    printf("Looking for hot/cold pixels...\n");

    /* hot pixel map */
    uint32_t* hotpixel = malloc(w * h * sizeof(uint32_t));
    memset(hotpixel, 0, w * h * sizeof(uint32_t));

    int hot_pixels = 0;
    int cold_pixels = 0;

    /* really dark pixels (way below the black level) are probably noise */
    /* there might be dark pixels not that much below the black level, but they need further checking */
    int cold_thr = MAX(0, black - dark_noise*8);
    int maybe_cold_thr = black + dark_noise*2;

    for (int y = 6; y < h-6; y ++)
    {
        for (int x = 6; x < w-6; x ++)
        {
            int p = raw_get_pixel20(x, y);

            int is_hot = 0;
            int is_cold = (p < cold_thr);
            int maybe_cold = (p < maybe_cold_thr);

            /* we don't have no hot pixels on the bright exposure */
            /* but we may have cold pixels */
            if (!BRIGHT_ROW || maybe_cold)
            {
                /* let's look at the neighbours: is this pixel clearly brigher? (isolated) */
                int neighbours[100];
                int k = 0;
                int fc0 = FC(x, y);
                int b0 = is_bright[y%4];
                int max = 0;
                for (int i = -4; i <= 4; i++)
                {
                    /* only look at pixels of the same brightness */
                    if (is_bright[(y+i)%4] != b0)
                        continue;

                    for (int j = -4; j <= 4; j++)
                    {
                        if (i == 0 && j == 0)
                            continue;

                        /* only look at pixels of the same color */
                        if (FC(x+j, y+i) != fc0)
                            continue;

                        int p = raw_get_pixel20(x+j, y+i);
                        neighbours[k++] = -p;
                        max = MAX(max, p);
                    }

                    /* this difference will only get lower, so if it's already too low (see below), stop scanning */
                    /* (don't stop scanning if the pixel is cold, since we'll need this info to interpolate it) */
                    if (raw2ev[p] - raw2ev[max] <= EV_RESOLUTION && !maybe_cold)
                        break;
                }

                is_hot = (raw2ev[p] - raw2ev[max] > EV_RESOLUTION) && (max > black + 8*dark_noise);

                if (maybe_cold)
                {
                    /* there may be cold pixels very close to black level */
                    /* heuristic: if it's much darker than the brightest neighbour, it's a cold pixel */
                    is_cold |= (raw2ev[max] - raw2ev[p] > EV_RESOLUTION * 10);
                }

                if (fix_bad_pixels == 2)    /* aggressive */
                {
                    int third_max = -kth_smallest_int(neighbours, k, 2);
                    is_hot = ((raw2ev[p] - raw2ev[max] > EV_RESOLUTION/4) && (max > black + 8*dark_noise))
                          || (raw2ev[p] - raw2ev[third_max] > EV_RESOLUTION/2);
                }

                if (is_hot)
                {
                    hot_pixels++;
                    hotpixel[x + y*w] = -kth_smallest_int(neighbours, k, 2);
                }

                if (is_cold)
                {
                    cold_pixels++;
                    hotpixel[x + y*w] = -median_int_wirth(neighbours, k);
                }
            }
        }
    }

    /* apply the correction */
    for (int y = 0; y < h; y ++)
        for (int x = 0; x < w; x ++)
            if (hotpixel[x + y*w])
                raw_set_pixel20(x, y, (int)hotpixel[x + y*w]);

    if (hot_pixels)
        printf("Hot pixels      : %d\n", hot_pixels);

    if (cold_pixels)
        printf("Cold pixels     : %d\n", cold_pixels);

    free(hotpixel);
}

/* soft-film curve from ufraw-mod */
static int hdr_interpolate()
{
    int w = raw_info.width;
    int h = raw_info.height;

    /* RGGB or GBRG? */
    int rggb = sensor_rggb; /* from decoded file, not visual inference */

    if (!rggb) /* this code assumes RGGB, so we need to skip one line */
    {
        raw_info.buffer += raw_info.pitch;
        raw_info.active_area.y1++;
        raw_info.active_area.y2--;
        raw_info.jpeg.y++;
        raw_info.jpeg.height -= 3;
        raw_info.height--;
        h--;
    }

    if (!identify_bright_and_dark_fields(rggb))
    {
        return 0;
    }

    int ret = 1;

    /* will use 20-bit processing and 16-bit output, instead of 14 */
    raw_info.black_level *= 64;
    raw_info.white_level *= 64;

    int black = raw_info.black_level;
    int white = raw_info.white_level;

    int white_bright = white;
    white_detect(&white, &white_bright);
    white *= 64;
    white_bright *= 64;
    raw_info.white_level = white;

    /* for fast EV - raw conversion */
    static int raw2ev[1<<20];   /* EV x EV_RESOLUTION */
    static int ev2raw_0[24*EV_RESOLUTION];

    /* handle sub-black values (negative EV) */
    int* ev2raw = ev2raw_0 + 10*EV_RESOLUTION;

    for (int i = 0; i < 1<<20; i++)
    {
        double signal = MAX(i/64.0 - black/64.0, -1023);
        if (signal > 0)
            raw2ev[i] = (int)round(log2(1+signal) * EV_RESOLUTION);
        else
            raw2ev[i] = -(int)round(log2(1-signal) * EV_RESOLUTION);
    }

    for (int i = -10*EV_RESOLUTION; i < 0; i++)
    {
        ev2raw[i] = COERCE(black+64 - round(64*pow(2, ((double)-i/EV_RESOLUTION))), 0, black);
    }

    for (int i = 0; i < 14*EV_RESOLUTION; i++)
    {
        ev2raw[i] = COERCE(black-64 + round(64*pow(2, ((double)i/EV_RESOLUTION))), black, (1<<20)-1);

        if (i >= raw2ev[white])
        {
            ev2raw[i] = MAX(ev2raw[i], white);
        }
    }

    /* keep "bad" pixels, if any */
    ev2raw[raw2ev[0]] = 0;
    ev2raw[raw2ev[0]] = 0;

    /* check raw <--> ev conversion */

    double noise_std[4];
    double noise_avg;
    for (int y = 0; y < 4; y++)
        compute_black_noise(8, raw_info.active_area.x1 - 8, raw_info.active_area.y1/4*4 + 20 + y, raw_info.active_area.y2 - 20, 1, 4, &noise_avg, &noise_std[y], raw_get_pixel16);

    printf("Noise levels    : %.02f %.02f %.02f %.02f (14-bit)\n", noise_std[0], noise_std[1], noise_std[2], noise_std[3]);
    double dark_noise = MIN(MIN(noise_std[0], noise_std[1]), MIN(noise_std[2], noise_std[3]));
    double bright_noise = MAX(MAX(noise_std[0], noise_std[1]), MAX(noise_std[2], noise_std[3]));
    if (!(dark_noise > 0)) return 0;
    double dark_noise_ev = log2(dark_noise);
    double bright_noise_ev = log2(bright_noise);

    /* promote from 14 to 20 bits (original raw buffer holds 14-bit values stored as uint16_t) */
    void* raw_buffer_16 = raw_info.buffer;
    uint32_t * raw_buffer_32 = malloc(w * h * sizeof(raw_buffer_32[0]));

    for (int y = 0; y < h; y ++)
        for (int x = 0; x < w; x ++)
            raw_buffer_32[x + y*w] = raw_get_pixel_14to20(x, y);

    raw_info.buffer = raw_buffer_32;
    for (int y = 0; y < h; y ++)
        for (int x = 0; x < w; x ++)
            raw_set_pixel32(x, y, raw_buffer_32[x + y*w]);

    /* we have now switched to 20-bit, update noise numbers */
    dark_noise *= 64;
    bright_noise *= 64;
    dark_noise_ev += 6;
    bright_noise_ev += 6;

    /* dark and bright exposures, interpolated */
    uint32_t* dark   = malloc(w * h * sizeof(uint32_t));
    uint32_t* bright = malloc(w * h * sizeof(uint32_t));
    memset(dark, 0, w * h * sizeof(uint32_t));
    memset(bright, 0, w * h * sizeof(uint32_t));

    /* fullres image (minimizes aliasing) */
    uint32_t* fullres = malloc(w * h * sizeof(uint32_t));
    memset(fullres, 0, w * h * sizeof(uint32_t));
    uint32_t* fullres_smooth = fullres;

    /* halfres image (minimizes noise and banding) */
    uint32_t* halfres = malloc(w * h * sizeof(uint32_t));
    memset(halfres, 0, w * h * sizeof(uint32_t));
    uint32_t* halfres_smooth = halfres;

    /* overexposure map */
    uint16_t* overexposed = 0;

    uint16_t* alias_map = malloc(w * h * sizeof(uint16_t));
    memset(alias_map, 0, w * h * sizeof(uint16_t));

    /* fullres mixing curve */
    static double fullres_curve[1<<20];

    const double fullres_start = 4;
    const double fullres_transition = 4;
    const double fullres_thr = 0.8;

    for (int i = 0; i < (1<<20); i++)
    {
        double ev2 = log2(MAX(i/64.0 - black/64.0, 1));
        double c2 = -cos(COERCE(ev2 - fullres_start, 0, fullres_transition)*M_PI/fullres_transition);
        double f = (c2+1) / 2;
        fullres_curve[i] = f;
    }

    /* estimate ISO difference between bright and dark exposures */
    double corr_ev = 0;
    int white_darkened = white_bright;
    int ok = match_exposures(&corr_ev, &white_darkened);
    if (!ok || white_darkened <= black || white_darkened >= (1<<20)) goto err;

    /* run a second black subtract pass, to fix whatever our funky processing may do to blacks */
    black_subtract_simple(raw_info.active_area.x1, raw_info.active_area.y1);

    /* estimate dynamic range */
    double lowiso_dr = log2(white - black) - dark_noise_ev;
    double highiso_dr = log2(white_bright - black) - bright_noise_ev;
    printf("Dynamic range   : %.02f (+) %.02f => %.02f EV (in theory)\n", lowiso_dr, highiso_dr, highiso_dr + corr_ev);

    /* correction factor for the bright exposure, which was just darkened */
    double corr = pow(2, corr_ev);

    /* update bright noise measurements, so they can be compared after scaling */
    bright_noise /= corr;
    bright_noise_ev -= corr_ev;

    if (fix_bad_pixels)
    {
        /* best done before interpolation */
        find_and_fix_bad_pixels(dark_noise, bright_noise, raw2ev, ev2raw);
    }

    {
        printf("Interpolation   : mean23\n");
        for (int y = 2; y < h-2; y ++)
        {
            uint32_t* native = BRIGHT_ROW ? bright : dark;
            uint32_t* interp = BRIGHT_ROW ? dark : bright;
            int is_rg = (y % 2 == 0); /* RG or GB? */
            int white = !BRIGHT_ROW ? white_darkened : raw_info.white_level;

            for (int x = 2; x < w-3; x += 2)
            {

                /* red/blue: interpolate from (x,y+2) and (x,y-2) */
                /* green: interpolate from (x+1,y+1),(x-1,y+1),(x,y-2) or (x+1,y-1),(x-1,y-1),(x,y+2), whichever has the correct brightness */

                int s = (is_bright[y%4] == is_bright[(y+1)%4]) ? -1 : 1;

                if (is_rg)
                {
                    int ra = raw_get_pixel32(x, y-2);
                    int rb = raw_get_pixel32(x, y+2);
                    int ri = mean2(raw2ev[ra], raw2ev[rb], raw2ev[white], 0);

                    int ga = raw_get_pixel32(x+1+1, y+s);
                    int gb = raw_get_pixel32(x+1-1, y+s);
                    int gc = raw_get_pixel32(x+1, y-2*s);
                    int gi = mean3(raw2ev[ga], raw2ev[gb], raw2ev[gc], raw2ev[white], 0);

                    interp[x   + y * w] = ev2raw[ri];
                    interp[x+1 + y * w] = ev2raw[gi];
                }
                else
                {
                    int ba = raw_get_pixel32(x+1  , y-2);
                    int bb = raw_get_pixel32(x+1  , y+2);
                    int bi = mean2(raw2ev[ba], raw2ev[bb], raw2ev[white], 0);

                    int ga = raw_get_pixel32(x+1, y+s);
                    int gb = raw_get_pixel32(x-1, y+s);
                    int gc = raw_get_pixel32(x, y-2*s);
                    int gi = mean3(raw2ev[ga], raw2ev[gb], raw2ev[gc], raw2ev[white], 0);

                    interp[x   + y * w] = ev2raw[gi];
                    interp[x+1 + y * w] = ev2raw[bi];
                }

                native[x   + y * w] = raw_get_pixel32(x, y);
                native[x+1 + y * w] = raw_get_pixel32(x+1, y);
            }
        }
    }

    /* border interpolation */
    for (int y = 0; y < 3; y ++)
    {
        uint32_t* native = BRIGHT_ROW ? bright : dark;
        uint32_t* interp = BRIGHT_ROW ? dark : bright;

        for (int x = 0; x < w; x ++)
        {
            interp[x + y * w] = raw_get_pixel32(x, y+2);
            native[x + y * w] = raw_get_pixel32(x, y);
        }
    }

    for (int y = h-4; y < h; y ++)
    {
        uint32_t* native = BRIGHT_ROW ? bright : dark;
        uint32_t* interp = BRIGHT_ROW ? dark : bright;

        for (int x = 0; x < w; x ++)
        {
            interp[x + y * w] = raw_get_pixel32(x, y-2);
            native[x + y * w] = raw_get_pixel32(x, y);
        }
    }

    for (int y = 2; y < h; y ++)
    {
        uint32_t* native = BRIGHT_ROW ? bright : dark;
        uint32_t* interp = BRIGHT_ROW ? dark : bright;

        for (int x = 0; x < 2; x ++)
        {
            interp[x + y * w] = raw_get_pixel32(x, y-2);
            native[x + y * w] = raw_get_pixel32(x, y);
        }

        for (int x = w-3; x < w; x ++)
        {
            interp[x + y * w] = raw_get_pixel32(x-2, y-2);
            native[x + y * w] = raw_get_pixel32(x-2, y);
        }
    }

    if (use_stripe_fix)
    {
        printf("Horizontal stripe fix...\n");
        int* delta = malloc(w * sizeof(delta[0]));

        /* adjust dark lines to match the bright ones */
        for (int y = raw_info.active_area.y1; y < raw_info.active_area.y2; y ++)
        {
            /* apply a constant offset (estimated from unclipped areas) */
            int delta_num = 0;
            for (int x = raw_info.active_area.x1; x < raw_info.active_area.x2; x ++)
            {
                int b = bright[x + y*w];
                int d = dark[x + y*w];
                if (MAX(b,d) < white_darkened)
                {
                    delta[delta_num++] = b - d;
                }
            }

            if (delta_num < 200)
            {

                continue;
            }

            /* compute median difference */
            int med_delta = median_int_wirth(delta, delta_num);

            if (ABS(med_delta) > 200*16)
            {
                printf("%d: offset too large (%d)\n", y, med_delta);
                continue;
            }

            /* shift the dark lines */
            for (int x = 0; x < w; x ++)
            {
                dark[x + y*w] = COERCE(dark[x + y*w] + med_delta, 0, 0xFFFFF);
            }
        }
        free(delta);
    }

    /* reconstruct a full-resolution image (discard interpolated fields whenever possible) */
    /* this has full detail and lowest possible aliasing, but it has high shadow noise and color artifacts when high-iso starts clipping */
    if (use_fullres)
    {
        printf("Full-res reconstruction...\n");
        for (int y = 0; y < h; y ++)
        {
            for (int x = 0; x < w; x ++)
            {
                if (BRIGHT_ROW)
                {
                    int f = bright[x + y*w];
                    /* if the brighter copy is overexposed, the guessed pixel for sure has higher brightness */
                    fullres[x + y*w] = f < white_darkened ? f : MAX(f, (int)dark[x + y*w]);
                }
                else
                {
                    fullres[x + y*w] = dark[x + y*w];
                }
            }
        }
    }

    /* mix the two images */
    /* highlights:  keep data from dark image only */
    /* shadows:     keep data from bright image only */
    /* midtones:    mix data from both, to bring back the resolution */

    /* estimate ISO overlap */
    /*
      ISO 100:       ###...........  (11 stops)
      ISO 1600:  ####..........      (10 stops)
      Combined:  XX##..............  (14 stops)
    */
    double clipped_ev = corr_ev;
    double overlap = lowiso_dr - clipped_ev;

    /* you get better colors, less noise, but a little more jagged edges if we underestimate the overlap amount */
    /* maybe expose a tuning factor? (preference towards resolution or colors) */
    overlap -= MIN(3, overlap - 3);

    printf("ISO overlap     : %.1f EV (approx)\n", overlap);

    if (overlap < 0.5)
    {
        printf("Overlap error\n");
        goto err;
    }
    else if (overlap < 2)
    {
        printf("Overlap too small, use a smaller ISO difference for better results.\n");
    }

    printf("Half-res blending...\n");

    /* mixing curve */
    double max_ev = log2(white/64 - black/64);
    static double mix_curve[1<<20];

    for (int i = 0; i < 1<<20; i++)
    {
        double ev = log2(MAX(i/64.0 - black/64.0, 1)) + corr_ev;
        double c = -cos(MAX(MIN(ev-(max_ev-overlap),overlap),0)*M_PI/overlap);
        double k = (c+1) / 2;
        mix_curve[i] = k;
    }

    for (int y = 0; y < h; y ++)
    {
        for (int x = 0; x < w; x ++)
        {
            /* bright and dark source pixels  */
            /* they may be real or interpolated */
            /* they both have the same brightness (they were adjusted before this loop), so we are ready to mix them */
            int b = bright[x + y*w];
            int d = dark[x + y*w];

            /* go from linear to EV space */
            int bev = raw2ev[b];
            int dev = raw2ev[d];

            /* blending factor */
            double k = COERCE(mix_curve[b & 0xFFFFF], 0, 1);

            /* mix bright and dark exposures */
            int mixed = bev * (1-k) + dev * k;
            halfres[x + y*w] = ev2raw[mixed];
        }
    }

    if (chroma_smooth_method)
    {
        printf("Chroma smoothing...\n");

        if (use_fullres)
        {
            fullres_smooth = malloc(w * h * sizeof(uint32_t));
            memcpy(fullres_smooth, fullres, w * h * sizeof(uint32_t));
        }

        halfres_smooth = malloc(w * h * sizeof(uint32_t));
        memcpy(halfres_smooth, halfres, w * h * sizeof(uint32_t));

        chroma_smooth(fullres, fullres_smooth, raw2ev, ev2raw);
        chroma_smooth(halfres, halfres_smooth, raw2ev, ev2raw);
    }

    /* trial and error - too high = aliasing, too low = noisy */
    int ALIAS_MAP_MAX = 15000;

    if (use_alias_map)
    {
        printf("Building alias map...\n");

        uint16_t* alias_aux = malloc(w * h * sizeof(uint16_t));

        /* build the aliasing maps (where it's likely to get aliasing) */
        /* do this by comparing fullres and halfres images */
        /* if the difference is small, we'll prefer halfres for less noise, otherwise fullres for less aliasing */
        for (int y = 0; y < h; y ++)
        {
            for (int x = 0; x < w; x ++)
            {
                /* do not compute alias map where we'll use fullres detail anyway */
                if (fullres_curve[bright[x + y*w]] > fullres_thr)
                    continue;

                int f = fullres_smooth[x + y*w];
                int h = halfres_smooth[x + y*w];
                int fe = raw2ev[f];
                int he = raw2ev[h];
                int e_lin = ABS(f - h); /* error in linear space, for shadows (downweights noise) */
                e_lin = MAX(e_lin - dark_noise*3/2, 0);
                int e_log = ABS(fe - he); /* error in EV space, for highlights (highly sensitive to noise) */
                alias_map[x + y*w] = MIN(MIN(e_lin/2, e_log/16), 65530);
            }
        }

        memcpy(alias_aux, alias_map, w * h * sizeof(uint16_t));

        printf("Filtering alias map...\n");
        for (int y = 6; y < h-6; y ++)
        {
            for (int x = 6; x < w-6; x ++)
            {
                /* do not compute alias map where we'll use fullres detail anyway */
                if (fullres_curve[bright[x + y*w]] > fullres_thr)
                    continue;

                /* use 5th max (out of 37) to filter isolated pixels */

                int neighbours[] = {
                                                                              -alias_map[x-2 + (y-6) * w], -alias_map[x+0 + (y-6) * w], -alias_map[x+2 + (y-6) * w],
                                                 -alias_map[x-4 + (y-4) * w], -alias_map[x-2 + (y-4) * w], -alias_map[x+0 + (y-4) * w], -alias_map[x+2 + (y-4) * w], -alias_map[x+4 + (y-4) * w],
                    -alias_map[x-6 + (y-2) * w], -alias_map[x-4 + (y-2) * w], -alias_map[x-2 + (y-2) * w], -alias_map[x+0 + (y-2) * w], -alias_map[x+2 + (y-2) * w], -alias_map[x+4 + (y-2) * w], -alias_map[x+6 + (y-2) * w],
                    -alias_map[x-6 + (y+0) * w], -alias_map[x-4 + (y+0) * w], -alias_map[x-2 + (y+0) * w], -alias_map[x+0 + (y+0) * w], -alias_map[x+2 + (y+0) * w], -alias_map[x+4 + (y+0) * w], -alias_map[x+6 + (y+0) * w],
                    -alias_map[x-6 + (y+2) * w], -alias_map[x-4 + (y+2) * w], -alias_map[x-2 + (y+2) * w], -alias_map[x+0 + (y+2) * w], -alias_map[x+2 + (y+2) * w], -alias_map[x+4 + (y+2) * w], -alias_map[x+6 + (y+2) * w],
                                                 -alias_map[x-4 + (y+4) * w], -alias_map[x-2 + (y+4) * w], -alias_map[x+0 + (y+4) * w], -alias_map[x+2 + (y+4) * w], -alias_map[x+4 + (y+4) * w],
                                                                              -alias_map[x-2 + (y+6) * w], -alias_map[x+0 + (y+6) * w], -alias_map[x+2 + (y+6) * w],
                };

                /* code generation & unoptimized version */
                /*
                int neighbours[50];
                int k = 0;
                for (int i = -3; i <= 3; i++)
                {
                    for (int j = -3; j <= 3; j++)
                    {

                        printf("-alias_map[x%+d + (y%+d) * w], ", j*2, i*2);
                    }
                    printf("\n");
                }
                exit(1);
                */

                alias_aux[x + y * w] = -kth_smallest_int(neighbours, COUNT(neighbours), 5);
            }
        }

        printf("Smoothing alias map...\n");
        /* gaussian blur */
        for (int y = 6; y < h-6; y ++)
        {
            for (int x = 6; x < w-6; x ++)
            {
                /* do not compute alias map where we'll use fullres detail anyway */
                if (fullres_curve[bright[x + y*w]] > fullres_thr)
                    continue;

    /* code generation
                const int blur[4][4] = {
                    {1024,  820,  421,  139},
                    { 820,  657,  337,  111},
                    { 421,  337,  173,   57},
                    { 139,  111,   57,    0},
                };
                const int blur_unique[] = {1024, 820, 657, 421, 337, 173, 139, 111, 57};

                for (int k = 0; k < COUNT(blur_unique); k++)
                {
                    int c = 0;
                    printf("(");
                    for (int dy = -3; dy <= 3; dy++)
                    {
                        for (int dx = -3; dx <= 3; dx++)
                        {
                            c += alias_aux[x + dx + (y + dy) * w] * blur[ABS(dx)][ABS(dy)] / 1024;
                            if (blur[ABS(dx)][ABS(dy)] == blur_unique[k])
                                printf("alias_aux[x%+d + (y%+d) * w] + ", dx, dy);
                        }
                    }
                    printf("\b\b\b) * %d / 1024 + \n", blur_unique[k]);
                }
                exit(1);
    */
                /* optimizing... the brute force way */
                int c =
                    (alias_aux[x+0 + (y+0) * w])+
                    (alias_aux[x+0 + (y-2) * w] + alias_aux[x-2 + (y+0) * w] + alias_aux[x+2 + (y+0) * w] + alias_aux[x+0 + (y+2) * w]) * 820 / 1024 +
                    (alias_aux[x-2 + (y-2) * w] + alias_aux[x+2 + (y-2) * w] + alias_aux[x-2 + (y+2) * w] + alias_aux[x+2 + (y+2) * w]) * 657 / 1024 +
                    (alias_aux[x+0 + (y-2) * w] + alias_aux[x-2 + (y+0) * w] + alias_aux[x+2 + (y+0) * w] + alias_aux[x+0 + (y+2) * w]) * 421 / 1024 +
                    (alias_aux[x-2 + (y-2) * w] + alias_aux[x+2 + (y-2) * w] + alias_aux[x-2 + (y-2) * w] + alias_aux[x+2 + (y-2) * w] + alias_aux[x-2 + (y+2) * w] + alias_aux[x+2 + (y+2) * w] + alias_aux[x-2 + (y+2) * w] + alias_aux[x+2 + (y+2) * w]) * 337 / 1024 +
                    (alias_aux[x-2 + (y-2) * w] + alias_aux[x+2 + (y-2) * w] + alias_aux[x-2 + (y+2) * w] + alias_aux[x+2 + (y+2) * w]) * 173 / 1024 +
                    (alias_aux[x+0 + (y-6) * w] + alias_aux[x-6 + (y+0) * w] + alias_aux[x+6 + (y+0) * w] + alias_aux[x+0 + (y+6) * w]) * 139 / 1024 +
                    (alias_aux[x-2 + (y-6) * w] + alias_aux[x+2 + (y-6) * w] + alias_aux[x-6 + (y-2) * w] + alias_aux[x+6 + (y-2) * w] + alias_aux[x-6 + (y+2) * w] + alias_aux[x+6 + (y+2) * w] + alias_aux[x-2 + (y+6) * w] + alias_aux[x+2 + (y+6) * w]) * 111 / 1024 +
                    (alias_aux[x-2 + (y-6) * w] + alias_aux[x+2 + (y-6) * w] + alias_aux[x-6 + (y-2) * w] + alias_aux[x+6 + (y-2) * w] + alias_aux[x-6 + (y+2) * w] + alias_aux[x+6 + (y+2) * w] + alias_aux[x-2 + (y+6) * w] + alias_aux[x+2 + (y+6) * w]) * 57 / 1024;
                alias_map[x + y * w] = c;
            }
        }

        /* make it grayscale */
        for (int y = 2; y < h-2; y += 2)
        {
            for (int x = 2; x < w-2; x += 2)
            {
                int a = alias_map[x   +     y * w];
                int b = alias_map[x+1 +     y * w];
                int c = alias_map[x   + (y+1) * w];
                int d = alias_map[x+1 + (y+1) * w];
                int C = MAX(MAX(a,b), MAX(c,d));

                C = MIN(C, ALIAS_MAP_MAX);

                alias_map[x   +     y * w] =
                alias_map[x+1 +     y * w] =
                alias_map[x   + (y+1) * w] =
                alias_map[x+1 + (y+1) * w] = C;
            }
        }

        free(alias_aux);
    }

    /* where the image is overexposed? */
    overexposed = malloc(w * h * sizeof(uint16_t));
    memset(overexposed, 0, w * h * sizeof(uint16_t));

    for (int y = 0; y < h; y ++)
    {
        for (int x = 0; x < w; x ++)
        {
            overexposed[x + y * w] = (int)bright[x + y * w] >= white_darkened || (int)dark[x + y * w] >= white ? 100 : 0;
        }
    }

    /* "blur" the overexposed map */
    uint16_t* over_aux = malloc(w * h * sizeof(uint16_t));
    memcpy(over_aux, overexposed, w * h * sizeof(uint16_t));

    for (int y = 3; y < h-3; y ++)
    {
        for (int x = 3; x < w-3; x ++)
        {
            overexposed[x + y * w] =
                (over_aux[x+0 + (y+0) * w])+
                (over_aux[x+0 + (y-1) * w] + over_aux[x-1 + (y+0) * w] + over_aux[x+1 + (y+0) * w] + over_aux[x+0 + (y+1) * w]) * 820 / 1024 +
                (over_aux[x-1 + (y-1) * w] + over_aux[x+1 + (y-1) * w] + over_aux[x-1 + (y+1) * w] + over_aux[x+1 + (y+1) * w]) * 657 / 1024 +

                0;
        }
    }

    free(over_aux); over_aux = 0;

    /* let's check the ideal noise levels (on the halfres image, which in black areas is identical to the bright one) */
    for (int y = 3; y < h-2; y ++)
        for (int x = 2; x < w-2; x ++)
            raw_set_pixel32(x, y, bright[x + y*w]);
    compute_black_noise(8, raw_info.active_area.x1 - 8, raw_info.active_area.y1 + 20, raw_info.active_area.y2 - 20, 1, 1, &noise_avg, &noise_std[0], raw_get_pixel32);
    double ideal_noise_std = noise_std[0];

    printf("Final blending...\n");
    for (int y = 0; y < h; y ++)
    {
        for (int x = 0; x < w; x ++)
        {
            /* high-iso image (for measuring signal level) */
            int b = bright[x + y*w];

            /* half-res image (interpolated and chroma filtered, best for low-contrast shadows) */
            int hr = halfres_smooth[x + y*w];

            /* full-res image (non-interpolated, except where one ISO is blown out) */
            int fr = fullres[x + y*w];

            /* full res with some smoothing applied to hide aliasing artifacts */
            int frs = fullres_smooth[x + y*w];

            /* go from linear to EV space */
            int hrev = raw2ev[hr];
            int frev = raw2ev[fr];
            int frsev = raw2ev[frs];

            int output = hrev;

            if (use_fullres)
            {
                /* blending factor */
                double f = fullres_curve[b & 0xFFFFF];

                double c = 0;
                if (use_alias_map)
                {
                    int co = alias_map[x + y*w];
                    c = COERCE(co / (double) ALIAS_MAP_MAX, 0, 1);
                }

                double ovf = COERCE(overexposed[x + y*w] / 200.0, 0, 1);
                c = MAX(c, ovf);

                double noisy_or_overexposed = MAX(ovf, 1-f);

                /* use data from both ISOs in high-detail areas, even if it's noisier (less aliasing) */
                f = MAX(f, c);

                /* use smoothing in noisy near-overexposed areas to hide color artifacts */
                double fev = noisy_or_overexposed * frsev + (1-noisy_or_overexposed) * frev;

                /* limit the use of fullres in dark areas (fixes some black spots, but may increase aliasing) */
                int sig = (dark[x + y*w] + bright[x + y*w]) / 2;
                f = MAX(0, MIN(f, (double)(sig - black) / (4*dark_noise)));

                /* blend "half-res" and "full-res" images smoothly to avoid banding*/
                output = hrev * (1-f) + fev * f;

                /* show full-res map (for debugging) */

                /* show alias map (for debugging) */

                /* safeguard */
                output = COERCE(output, -10*EV_RESOLUTION, 14*EV_RESOLUTION-1);
            }

            /* back to linear space and commit */
            raw_set_pixel32(x, y, ev2raw[output]);
        }
    }

    /* let's see how much dynamic range we actually got */
    compute_black_noise(8, raw_info.active_area.x1 - 8, raw_info.active_area.y1 + 20, raw_info.active_area.y2 - 20, 1, 1, &noise_avg, &noise_std[0], raw_get_pixel32);
    printf("Noise level     : %.02f (20-bit), ideally %.02f\n", noise_std[0], ideal_noise_std);
    printf("Dynamic range   : %.02f EV (cooked)\n", log2(white - black) - log2(noise_std[0]));

    /* run a final black subtract pass, to fix whatever our funky processing may do to blacks */
    black_subtract_simple(raw_info.active_area.x1, raw_info.active_area.y1);
    white = raw_info.white_level;
    black = raw_info.black_level;

    /* go back from 20-bit to 16-bit output */
    raw_info.buffer = raw_buffer_16;
    raw_info.black_level /= 16;
    raw_info.white_level /= 16;

    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++)
            raw_set_pixel_20to16_rand(x, y, raw_buffer_32[x + y*w]);

    if (!rggb) /* back to GBRG */
    {
        raw_info.buffer -= raw_info.pitch;
        raw_info.active_area.y1--;
        raw_info.active_area.y2++;
        raw_info.jpeg.y--;
        raw_info.jpeg.height += 3;
        raw_info.height++;
        h++;
    }

    goto cleanup;

err:
    ret = 0;

cleanup:
    free(dark);
    free(bright);
    free(fullres);
    free(halfres);
    free(overexposed);
    free(alias_map);
    free(raw_buffer_32);
    if (fullres_smooth && fullres_smooth != fullres) free(fullres_smooth);
    if (halfres_smooth && halfres_smooth != halfres) free(halfres_smooth);
    return ret;
}

/* Little-endian input header followed by a full 14-bit mosaic in u16.
 * The parent validates file type, model, CFA and row-pair evidence. */
int main(void)
{
    uint32_t header[7];
    CHECK(fread(header,4,7,stdin)==7, "short header");
    int w=header[0], h=header[1], left=header[2], top=header[3];
    CHECK(w>=256 && w<=6144 && !(w%4) && h>=256 && h<=4096 &&
          left>=40 && left<=128 && !(left%2) && top>=24 && top<=96 &&
          header[4]<=1 && header[5]>=512 && header[5]<=4096 &&
          header[6]>=10000 && header[6]<16384, "invalid geometry or levels");
    sensor_rggb=header[4];
    raw_info.black_level=header[5]; raw_info.white_level=header[6];
    raw_info.width=w; raw_info.height=h;
    raw_info.pitch=2*w; raw_info.frame_size=2*w*h;
    raw_info.active_area.x1=left; raw_info.active_area.y1=top;
    raw_info.active_area.x2=w; raw_info.active_area.y2=h;
    raw_info.jpeg.width=w-left; raw_info.jpeg.height=h-top;
    uint16_t *buf=malloc(2*w*h);
    CHECK(fread(buf,2,w*h,stdin)==(size_t)w*h,"short frame");
    for (int i=0;i<w*h;i++) CHECK(buf[i]<16384, "not a 14-bit frame");
    raw_info.buffer=buf;
    fast_randn_init();
    CHECK(hdr_check(), "unconfirmed Dual ISO");
    CHECK(black_subtract(left,top), "black correction failed");
    CHECK(raw_info.black_level >= 512 && raw_info.black_level <= 4096, "invalid measured black");
    CHECK(hdr_interpolate(), "inconclusive or unsupported interlace");
    uint32_t levels[2]={raw_info.black_level,raw_info.white_level};
    CHECK(fwrite(levels,4,2,stdout)==2 && fwrite(buf,2,w*h,stdout)==(size_t)w*h,
          "incomplete output");
    free(buf);
    return fflush(stdout)!=0;
}
