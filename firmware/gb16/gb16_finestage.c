/* gb16_finestage.c -- P3-TUB-3 (D-012) fine correction stage, DRV3 (x) and DRV4 (y), TMC5160 in its own positioning mode
 * over SPI.  Port of controls/gb16_finestage.py (FineStage.update, interpolate) with the thermal-gradient terms extended
 * from one (right - left shell) to three (D-027: T_X right-left, T_Y top-bottom, T_Z front-back per m), because the
 * calibration acceptance is set per gradient term.
 *
 * The stage stays DISABLED (no SPI write, no motion) while GB16_FS_*_USTEP_PER_UM is 0: the actuator is not chosen
 * (OI-047, H-018).  This file does not enable it.
 *
 * TMC5160 register used: XTARGET.  Its address (0x2D) and the RAMPMODE/VMAX/AMAX set-up done once by the glue are as
 * understood from the TMC5160 register map [HUMAN H-4: confirm against the ADI TMC5160A data sheet before the first build].
 */
#include "gb16_core.h"

#define GB16_TMC_XTARGET 0x2D

void gb16_fs_init(gb16_fs_t *f)
{
    int32_t a, i, j;
    for (a = 0; a < 2; a++) {
        for (i = 0; i < GB16_FS_ALT_NODES; i++) {
            for (j = 0; j < GB16_FS_T_NODES; j++) f->tab[a][i][j] = 0;
        }
        for (i = 0; i < 3; i++) f->grad[a][i] = 0.0f;
        f->trim[a] = 0.0f;
        f->ustep_per_um[a] = 0.0f;   /* GB16_FS_X/Y_USTEP_PER_UM 0.0: disabled until the actuator is chosen */
        f->pos[a] = 0.0f;
    }
    f->stroke_um[0] = 250.0f;        /* GB16_FS_X_STROKE_UM */
    f->stroke_um[1] = 150.0f;        /* GB16_FS_Y_STROKE_UM */
    f->deadband_um[0] = 0.36f;       /* GB16_FS_X_DEADBAND_UM */
    f->deadband_um[1] = 0.95f;       /* GB16_FS_Y_DEADBAND_UM */
    f->moves = 0;
    f->limited = 0;
    f->enabled = 0;
    f->en_s = 0.0f;                  /* rev L P5-SAF-15b: drivers off (EN high) until a move is written */
    f->en_timeouts = 0;
}

float gb16_fs_interp(const gb16_fs_t *f, int32_t axis, float alt_deg, float t_c)
{
    float a = alt_deg, t = t_c, u, v;
    int32_t i, j;
    float amax = GB16_FS_ALT_STEP * (float)(GB16_FS_ALT_NODES - 1);
    float tmax = GB16_FS_T_MIN_C + GB16_FS_T_STEP_C * (float)(GB16_FS_T_NODES - 1);
    if (a < 0.0f) a = 0.0f;
    if (a > amax) a = amax;
    if (t < GB16_FS_T_MIN_C) t = GB16_FS_T_MIN_C;
    if (t > tmax) t = tmax;
    i = (int32_t)(a / GB16_FS_ALT_STEP);
    j = (int32_t)((t - GB16_FS_T_MIN_C) / GB16_FS_T_STEP_C);
    if (i > GB16_FS_ALT_NODES - 2) i = GB16_FS_ALT_NODES - 2;
    if (j > GB16_FS_T_NODES - 2) j = GB16_FS_T_NODES - 2;
    u = (a - GB16_FS_ALT_STEP * (float)i) / GB16_FS_ALT_STEP;
    v = (t - (GB16_FS_T_MIN_C + GB16_FS_T_STEP_C * (float)j)) / GB16_FS_T_STEP_C;
    return GB16_FS_LSB_UM * ((1.0f - u) * (1.0f - v) * (float)f->tab[axis][i][j] + u * (1.0f - v) * (float)f->tab[axis][i + 1][j]
                             + (1.0f - u) * v * (float)f->tab[axis][i][j + 1] + u * v * (float)f->tab[axis][i + 1][j + 1]);
}

/* one GB16_FS_UPDATE_S step.  gx: T_right - T_left (K); gy: T_top - T_bottom (K); gz: (T_front - T_back) per m (K/m).
 * Returns the number of axes moved; f->limited is set when a target is beyond the stroke (reported to the user). */
int32_t gb16_fs_update(gb16_fs_t *f, float alt_deg, float t_c, float gx, float gy, float gz, int32_t slewing)
{
    int32_t k, moved = 0;
    float want, lim;
    f->enabled = (f->ustep_per_um[0] > 0.0f) && (f->ustep_per_um[1] > 0.0f);
    if (!f->enabled || slewing) return 0;
    f->limited = 0;
    for (k = 0; k < 2; k++) {
        want = gb16_fs_interp(f, k, alt_deg, t_c) + f->grad[k][0] * gx + f->grad[k][1] * gy + f->grad[k][2] * gz + f->trim[k];
        lim = f->stroke_um[k];
        if (want > lim) {
            want = lim;
            f->limited = 1;
        } else if (want < -lim) {
            want = -lim;
            f->limited = 1;
        }
        if (fabsf(want - f->pos[k]) > f->deadband_um[k]) {
            f->pos[k] = want;
            f->moves += 1;
            moved += 1;
            gb16_hal_tmc_write(3 + k, GB16_TMC_XTARGET, (int32_t)lroundf(want * f->ustep_per_um[k]));
        }
    }
    return moved;
}
