#include <stdio.h>
#include "kriss_store.cpp"
static char sent[800]; static int emits; static int em(void*, sv, sv v, uint32_t) { memcpy(sent, v.p, v.n); sent[v.n] = 0; emits++; return 0; }
static int passed; static float z_seen; static void native(call* c) { passed++; memcpy(&z_seen, c->args + 3, 4); }
static int hooks; static int lg(void*, int, const sv*) { return 0; }
static uint8_t flags; static bool flag(void*, uint32_t, uint8_t m) { return flags & m; }
static int hk(void*, const hook_desc* d, uint64_t*) { *d->original = hooks++ >= 2 ? (void*)native : (void*)flag; return 0; }
#define CHECK(x) if (!(x)) { printf("FAILED %s\n", #x); return 1; }
int main() {
    host_api h{}; h.size = sizeof h; h.major = 1; h.minor = 6; h.log = lg; h.emit = em; h.register_hook = hk; plugin_info i{};
    CHECK(vise_plugin_init(&h, &i) == 0); CHECK(hooks == 5);
    const flag_fn both[] = {menu, buy};
    for (flag_fn f : both) {
        flags = 0; CHECK(f(0, AMMO, 2)); CHECK(f(0, AMMO, 8)); CHECK(!f(0, AMMO, 1)); CHECK(!f(0, 0x9B877501, 8)); CHECK(!f(0, 5, 2));
        flags = 1; CHECK(f(0, AMMO, 1)); CHECK(f(0, 5, 1));
    }
    uint64_t a[8] = {0x4EA290812337AE71, 0x202546B311BF5}; uint64_t none = 0; call c{a, &none, 8};
    const float at[3] = {-1125.5f, 1326.75f, 6.25f}; memcpy(a + 2, at, 12);
    move(&c); CHECK(emits == 0 && passed == 1 && z_seen == 6.25f); // not a display gun: only passed on
    keys(&c); CHECK(!strcmp(sent, "\"71AE37238190A24EF51B316B54020200\"") && passed == 2);
    move(&c); CHECK(!strcmp(sent, "\"71AE37238190A24EF51B316B54020200 -1125.5000 1326.7500 6.2500\"") && z_seen == 6.25f && emits == 2);
    move(&c); CHECK(emits == 2); // same place: said once
    CHECK(!memcmp(a + 2, at, 12)); // the store's own numbers are left alone
    uint8_t arr[60]{}, *parr = arr; const uint32_t two = 2, step = 4, it[] = {0xE08CC7D5, 0x5746A2B0};
    memcpy(arr + 8, &two, 4); memcpy(arr + 16, &step, 4); memcpy(arr + 40, it, 8);
    uint64_t b[4] = {a[0], a[1], (uint64_t)&parr}, yes = 1; call k{b, &yes, 3}; keys(&k);
    CHECK(!strcmp(sent, "\"71AE37238190A24EF51B316B54020200 all E08CC7D5 5746A2B0\""));
    b[2] = (uint64_t)arr; add(&k); CHECK(strstr(sent, " add E08CC7D5 5746A2B0\"")); emits = 2;
    yes = 0; b[2] = (uint64_t)&parr; keys(&k); CHECK(emits == 3); emits = 2; // no answer: only the gun itself is told
    c.argc = 1; keys(&c); move(&c); CHECK(emits == 2);
    h.minor = 5; CHECK(vise_plugin_init(&h, &i) == 2);
    puts("OK");
}
