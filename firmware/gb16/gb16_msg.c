/* gb16_msg.c -- the messages of the mount computer as numbers, and the queue in which they wait for the event log.  In BOTH programs: OnStepX turns a
 * text into its number, the Smart Web Server turns the number back into the text.  So one short line over the serial link is enough.
 * Plain C99, tested on a PC by ../test/test_evlog.py, which also checks that every message in the code stands in this table.
 * The numbers are written into the log: add new ones at the end, never re-use or change one.  SPDX-License-Identifier: GPL-3.0-or-later */
#include "gb16_core.h"
#include <string.h>

typedef struct { int16_t code; int8_t axis, urgent; const char *text; } msg_t;     /* urgent: something stopped or is not safe */
static const msg_t MSG[] = {
    {GB16_EV_OTHER, 0, 1, "a message without a number"},                                          /*  0 */
    {GB16_EV_FAULT_STALL, 0, 1, "obstruction: drivers off"},                                      /*  1 */
    {GB16_EV_LOOP, 0, 1, "Cage clamp open or red lock in: motors off"},                           /*  2 */
    {GB16_EV_LOOP, 0, 0, "Clamps closed, lock out: press Resume"},                                /*  3 */
    {GB16_EV_LOOP, 0, 1, "CAGE LOOSE: close the clamps, do not lift it off"},                     /*  4 */
    {GB16_EV_LOOP, 0, 0, "Cage clamp open or red lock in: motors stay off"},                      /*  5 */
    {GB16_EV_ENCODER, 0, 1, "Axis encoder not answering: stopped"},                               /*  6 */
    {GB16_EV_ENCODER, 0, 0, "Axis encoder not answering: motors stay off"},                       /*  7 */
    {GB16_EV_ENCODER, 0, 0, "Axis encoder not answering: go-to refused"},                         /*  8 */
    {GB16_EV_ANVIL_LOST, 2, 1, "Right arm not seated: altitude locked"},                              /*  9 */
    {GB16_EV_SUN_REFUSED, 0, 1, "Sun within 15 deg: stopped"},                                    /* 10 */
    {GB16_EV_SUN_REFUSED, 0, 0, "Too close to the Sun (target)"},                                 /* 11 */
    {GB16_EV_SUN_REFUSED, 0, 0, "Too close to the Sun (path)"},                                   /* 12 */
    {GB16_EV_LIMIT, 2, 1, "Altitude limit: stopped"},                                             /* 13 */
    {GB16_EV_LIMIT, 2, 0, "Altitude limit"},                                                      /* 14 */
    {GB16_EV_DRIVER, 0, 1, "a motor driver does not answer"},                                     /* 15 */
    {GB16_EV_DRIVER, 0, 1, "a motor driver did not switch on"},                                   /* 16 */
    {GB16_EV_DRIVER, 0, 1, "a motor driver did not switch off: switch the power off"},            /* 17 */
    {GB16_EV_DRIVER, 0, 1, "a motor driver has restarted: switch the telescope off and on"},      /* 18 */
    {GB16_EV_DRIVER, 0, 1, "a motor driver is too hot"},                                          /* 19 */
    {GB16_EV_DRIVER, 0, 1, "a motor or its cable has a short circuit"},                           /* 20 */
    {GB16_EV_DRIVER, 0, 1, "a motor driver reports a fault"},                                     /* 21 */
    {GB16_EV_MOTORS_ON, 0, 0, "Motors on"},                                                       /* 22 */
    {GB16_EV_REFUSED, 0, 0, "Motors off after the safety loop opened: press Resume"},             /* 23 */
    {GB16_EV_REFUSED, 0, 0, "Motors off after a driver fault: press Resume"},                     /* 24 */
    {GB16_EV_REFUSED, 0, 0, "Motors off after an obstruction: press Resume"},                     /* 25 */
    {GB16_EV_REFUSED, 0, 0, "Motors off: go-to dropped"},                                         /* 26 */
    {GB16_EV_REFUSED, 0, 0, "The last movement does not end: go-to dropped"},                     /* 27 */
    {GB16_EV_REFUSED, 0, 0, "No date/time/site: go-to refused"},                                  /* 28 */
    {GB16_EV_REFUSED, 0, 0, "Below the horizon: go-to refused"},                                  /* 29 */
    {GB16_EV_REFUSED, 0, 0, "Outside the limits: go-to refused"},                                 /* 30 */
    {GB16_EV_REFUSED, 0, 0, "Motors or time not ready: go-to refused"},                           /* 31 */
    {GB16_EV_REFUSED, 0, 0, "A motor driver reports a fault: go-to refused"},                     /* 32 */
    {GB16_EV_REFUSED, 0, 0, "Still moving: go-to refused"},                                       /* 33 */
    {GB16_EV_REFUSED, 0, 0, "Go-to refused"},                                                     /* 34 */
    {GB16_EV_REFUSED, 0, 0, "Not needed: the encoders know the position"},                        /* 35 */
    {GB16_EV_SETTINGS, 0, 1, "Settings could not be saved"},                                      /* 36 */
};
#define N_MSG ((int32_t)(sizeof MSG / sizeof MSG[0]))
static const msg_t *get(int32_t id) { return &MSG[id > 0 && id < N_MSG ? id : 0]; }

int32_t gb16_msg_id(const char *text)
{
    int32_t i;
    for (i = 1; i < N_MSG; i++) if (strcmp(text, MSG[i].text) == 0) return i;
    return 0;
}
const char *gb16_msg_text(int32_t id) { return get(id)->text; }
int32_t gb16_msg_code(int32_t id) { return get(id)->code; }
int32_t gb16_msg_axis(int32_t id) { return get(id)->axis; }
int32_t gb16_msg_urgent(int32_t id) { return get(id)->urgent; }

/* The last GB16_EVQ_N messages, on the mount computer.  A message that comes again within 10 s is kept once: a held handset key can repeat it many times
 * a second and would push out what matters. */
void gb16_evq_add(gb16_evq_t *q, int32_t id, uint32_t now_ms)
{
    gb16_evq_item_t *last = &q->item[q->n % GB16_EVQ_N];
    if (q->n > 0 && last->id == id && now_ms - last->ms < 10000u) return;
    q->n += 1;
    q->item[q->n % GB16_EVQ_N].id = id;
    q->item[q->n % GB16_EVQ_N].ms = now_ms;
}
/* the oldest one still held with a number above 'after'; returns its number, 0 = none */
uint32_t gb16_evq_next(const gb16_evq_t *q, uint32_t after, gb16_evq_item_t *out)
{
    uint32_t k = after + 1;
    if (after >= q->n) return 0;
    if (q->n - k >= GB16_EVQ_N) k = q->n - GB16_EVQ_N + 1;
    *out = q->item[k % GB16_EVQ_N];
    return k;
}
