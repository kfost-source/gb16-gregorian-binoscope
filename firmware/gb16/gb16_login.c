/* gb16_login.c -- see gb16_login.h.  GPL-3.0-or-later */
#include "gb16_core.h"
#include "gb16_login.h"

/* takes the same time wherever the two differ */
static int32_t same(const char *a, const char *b, size_t n)
{
    uint8_t d = 0;
    size_t i;
    for (i = 0; i < n; i++) d |= (uint8_t)(a[i] ^ b[i]);
    return d == 0;
}

int32_t gb16_login_try(gb16_login_t *l, const char *password, const char *given, uint32_t addr, uint64_t now, const uint8_t rnd[16], char out[GB16_LOGIN_TOKEN])
{
    static const char hex[] = "0123456789abcdef";
    int32_t i, k = 0, a = -1;
    size_t n;
    out[0] = 0;
    for (i = 0; i < GB16_LOGIN_ADDR; i++)
        if (l->wrong[i].used && l->wrong[i].addr == addr) {
            if (now - l->wrong[i].at < GB16_LOGIN_WAIT_MS) return GB16_LOGIN_BUSY;
            a = i;
        }
    n = given ? strlen(given) : 0;
    if (!gb16_cred_ok(password) || n != strlen(password) || !same(given, password, n)) {
        if (a < 0)                                              /* a free place, or the oldest */
            for (a = 0, i = 0; i < GB16_LOGIN_ADDR; i++) {
                if (!l->wrong[i].used) { a = i; break; }
                if (l->wrong[i].at < l->wrong[a].at) a = i;
            }
        l->wrong[a].addr = addr; l->wrong[a].at = now; l->wrong[a].used = 1;
        return GB16_LOGIN_WRONG;
    }
    if (a >= 0) l->wrong[a].used = 0;
    for (i = 0; i < GB16_LOGIN_SLOTS; i++) {
        if (!l->who[i].token[0] || now - l->who[i].since >= GB16_LOGIN_MS) { k = i; break; }
        if (l->who[i].since < l->who[k].since) k = i;
    }
    for (i = 0; i < 16; i++) { l->who[k].token[2 * i] = hex[rnd[i] >> 4]; l->who[k].token[2 * i + 1] = hex[rnd[i] & 15]; }
    l->who[k].token[32] = 0;
    l->who[k].since = now;
    memcpy(out, l->who[k].token, GB16_LOGIN_TOKEN);
    return GB16_LOGIN_OK;
}

/* the place of the token in the cookie line; every cookie of our name is looked at */
static int32_t find(gb16_login_t *l, const char *c, uint64_t now)
{
    static const char name[] = GB16_LOGIN_COOKIE "=";
    const size_t nn = sizeof(name) - 1;
    int32_t i, hit = -1;
    while (c && *c) {
        while (*c == ' ' || *c == ';') c++;
        if (strncmp(c, name, nn) == 0) {
            const char *v = c + nn;
            if (strcspn(v, "; ") == GB16_LOGIN_TOKEN - 1)
                for (i = 0; i < GB16_LOGIN_SLOTS; i++)
                    if (l->who[i].token[0] && now - l->who[i].since < GB16_LOGIN_MS && same(v, l->who[i].token, GB16_LOGIN_TOKEN - 1)) hit = i;
        }
        c = strchr(c, ';');
    }
    return hit;
}

int32_t gb16_login_ok(gb16_login_t *l, const char *cookies, uint64_t now) { return find(l, cookies, now) >= 0; }

void gb16_login_out(gb16_login_t *l, const char *cookies, uint64_t now)
{
    int32_t i = find(l, cookies, now);
    if (i >= 0) memset(&l->who[i], 0, sizeof(l->who[i]));
}
