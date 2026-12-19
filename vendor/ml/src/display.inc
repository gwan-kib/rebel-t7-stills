/** \file
 * Lens focus and zoom related things
 */
/*
 * Copyright (C) 2009 Trammell Hudson <hudson+ml@osresearch.net>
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
/* Extracted from Magic Lantern src/lens.c, display lookup only. */
static const uint16_t values_iso[] =
        {0,100,110,115,125,140,160,170,185,200,
         220,235,250,280,320,350,380,400,435,470,
         500,560,640,700,750,800,860,930,1000,1100,
         1250,1400,1500,1600,1750,1900,2000,2250,2500,2800,
         3000,3200,3500,3750,4000,4500,5000,5500,6000,6400,
         12800,25600};
static const uint16_t values_shutter[] =
        {0, 320, 320, 320, 250, 200, 200, 200, 200, 160,
         160, 160, 125, 100, 100, 100, 100,  80,  80,  80,
         60,  60,  50,  50,  50,  40,  40,  40,  32,  30,
         25,  25,  25,  20,  20,  20,  16,  15,  13,  13,
         13,  10,  10,  10,   8,   7,   6,   6,   6,   5,
         5,   5,   4,   3,   3,   3,   3,   4,   4,   4,
         5,   6,   6,   6,   6,   8,   8,   8,  10,  10,
         13,  13,  13,  15,  15,  15,  20,  20,  25,  27,
         28,  30,  35,  38,  40,  45,  50,  55,  58,  60,
         70,  80,  80,  90, 100, 110, 120, 125, 140, 150,
         160, 180, 200, 215, 235, 250, 280, 300, 320, 350,
         400, 430, 470, 500, 560, 600, 640, 750, 800, 850,
         900,1000,1100,1200,1250,1500,1600,1700,1900,2000,
         2300,2400,2500,3000,3200,3500,3800,4000,4500,4800,
         5000,6000,6400,7200,7800,8000};
