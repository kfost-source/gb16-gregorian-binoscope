/* gb16_login.h -- who is logged in to the telescope's web pages.  Plain C99, no heap: the same file runs on the ESP32
 * (gb16_login_sws_glue.cpp) and in the PC test (../test/test_login.py).  GPL-3.0-or-later
 *
 * A right password gives the browser a random 128-bit token, kept in a cookie.  Tokens live in memory only: switching the
 * telescope off logs everybody out.  There is no default password: without the unit's own one, nobody can log in. */
#ifndef GB16_LOGIN_H
#define GB16_LOGIN_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define GB16_LOGIN_SLOTS    8                   /* browsers at once; one more logs the oldest out */
#define GB16_LOGIN_MS       43200000u           /* 12 hours */
#define GB16_LOGIN_WAIT_MS  1000u               /* after a wrong password this address waits this long */
#define GB16_LOGIN_ADDR     8
#define GB16_LOGIN_TOKEN    33                  /* 32 hexadecimal digits and the end */
#define GB16_LOGIN_COOKIE   "gb16login"
#define GB16_LOGIN_OK       1
#define GB16_LOGIN_WRONG    0
#define GB16_LOGIN_BUSY     (-1)
typedef struct {
    struct { char token[GB16_LOGIN_TOKEN]; uint64_t since; } who[GB16_LOGIN_SLOTS];
    struct { uint32_t addr; uint64_t at; int32_t used; } wrong[GB16_LOGIN_ADDR];
} gb16_login_t;
/* now: milliseconds since power-up, 64 bits, so that it never starts again at zero.  rnd: 16 fresh random bytes.
 * GB16_LOGIN_OK writes the new token to out */
int32_t gb16_login_try(gb16_login_t *l, const char *password, const char *given, uint32_t addr, uint64_t now, const uint8_t rnd[16], char out[GB16_LOGIN_TOKEN]);
/* cookies: the browser's whole Cookie line.  -> 1 when it holds a valid token */
int32_t gb16_login_ok(gb16_login_t *l, const char *cookies, uint64_t now);
void gb16_login_out(gb16_login_t *l, const char *cookies, uint64_t now);
#ifdef __cplusplus
}
#endif
#endif
