// The store calls a gun "currently sold out" while its default ammo is locked, and the MP5's (= the Vector's) is locked
// until the story unlocks it. Only the answer changes, the save's unlocks do not.
// It also works with scripts\\kriss_vector_preview.luau: the store script makes its display guns 80 m below its camera and lifts
// the selected one into view with a deferred move that no position question shows. So the plugin reports each display gun
// and where it is moved to; the move itself is left alone, the store goes on from where the gun is.
#include <windows.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
struct sv { const char* p; size_t n; };
struct hook_desc { uint32_t size, flags; uint64_t rva; void* detour; void** original; const uint8_t* expected; uint32_t expected_len, reserved; };
struct host_api { uint32_t size; uint16_t major, minor; void* ctx; int (*log)(void*, int, const sv*); void* skip[12];
                  int (*emit)(void*, sv, sv, uint32_t); void* skip2[11]; // +0x78
                  int (*register_hook)(void*, const hook_desc*, uint64_t*); };  // +0xD8
struct plugin_info { uint32_t size; uint16_t major, minor; sv name, version, author; };
static_assert(offsetof(host_api, emit) == 0x78 && offsetof(host_api, register_hook) == 0xD8 && sizeof(hook_desc) == 0x30 && sizeof(plugin_info) == 0x38);

static const host_api* g_host;
static void say(const char* m) { sv s{m, strlen(m)}; g_host->log(g_host->ctx, 2, &s); }
static constexpr uint32_t AMMO = 0x7CBC35A1; // weaponspec 0x9B877501's default ammo item
static constexpr uint8_t UNLOCKED = 2, ON_SALE = 8;
// bool has_flag(unlock table, item, flag mask). The game has it twice: for the store's menu and for the purchase.
typedef bool (*flag_fn)(void*, uint32_t, uint8_t);
static const uint8_t MENU[] = {0x53,0x48,0x83,0xec,0x20,0x83,0x79,0x04,0x00,0x44,0x89,0xc3,0x74,0x0e};
static const uint8_t BUY[] = {0x53,0x48,0x83,0xec,0x20,0x83,0x79,0x04,0x00,0x44,0x89,0xc3,0x7e,0x0e};
static flag_fn g_menu, g_buy;
static bool open(uint32_t item, uint8_t mask) { return item == AMMO && (mask & (UNLOCKED | ON_SALE)); }
static bool menu(void* t, uint32_t item, uint8_t mask) { return g_menu(t, item, mask) || open(item, mask); }
static bool buy(void* t, uint32_t item, uint8_t mask) { return g_buy(t, item, mask) || open(item, mask); }

struct call { uint64_t* args; uint64_t* result; int32_t argc; };
typedef void (*native_fn)(call*);
static native_fn g_keys, g_move, g_add;
static const uint8_t KEYS[] = {0x56,0x57,0x48,0x83,0xec,0x38,0x83,0x79,0x10,0x00,0x48,0x89,0xce,0x78};
static const uint8_t MOVE[] = {0x56,0x57,0x48,0x83,0xec,0x58,0x83,0x79,0x10,0x00,0x48,0x89,0xce,0x78};
struct gun { char id[33]; uint64_t h[2]; float at[3]; };
static gun g_guns[16]; static uint32_t g_next; // the last 16 display guns
static gun* known(const uint64_t* h) {
    for (gun& g : g_guns) if (g.h[0] && g.h[0] == h[0] && g.h[1] == h[1]) return &g;
    return nullptr;
}
// The game's script array: count +8, bytes per entry +16, entries from +40, each starts with the item's id.
// Sends "<gun> all|add A B ..": what the gun wears (parts, colours, wraps).
static void items(const char* id, const char* how, const uint8_t* a) {
    if (!a) return;
    uint32_t n, step; memcpy(&n, a + 8, 4); memcpy(&step, a + 16, 4);
    if (!n || n > 64 || step < 4 || step > 64) return;
    char m[700]; int at = snprintf(m, sizeof m, "\"%s %s", id, how);
    for (uint32_t i = 0; i < n; i++) { uint32_t v; memcpy(&v, a + 40 + i * step, 4); at += snprintf(m + at, sizeof m - at, " %08X", v); }
    m[at++] = '"';
    g_host->emit(g_host->ctx, {"kriss_vector:store_items", 24}, {m, (size_t)at}, 1);
}
static void add(call* c) {
    const gun* g = c->argc >= 3 ? known(c->args) : nullptr;
    if (g) items(g->id, "add", (const uint8_t*)c->args[2]);
    g_add(c);
}
// The store asks for the modifier keys of each display gun right after making it. Argument 1 = its handle, two slots.
static void keys(call* c) {
    if (c->argc >= 2 && c->args[0]) {
        gun* g = known(c->args);
        if (!g) {
            g = &g_guns[g_next++ % 16]; *g = {}; memcpy(g->h, c->args, 16);
            for (int i = 0; i < 16; i++) snprintf(g->id + 2 * i, 3, "%02X", ((const uint8_t*)c->args)[i]);
        }
        char m[40]; const int n = snprintf(m, sizeof m, "\"%s\"", g->id);
        g_host->emit(g_host->ctx, {"kriss_vector:store_gun", 22}, {m, (size_t)n}, 1); // 1 = next tick
    }
    const gun* g = c->argc >= 3 ? known(c->args) : nullptr;
    uint8_t** list = g ? (uint8_t**)c->args[2] : nullptr;
    g_keys(c);
    if (list && (c->result[0] & 1)) items(g->id, "all", *list);
}
// (entity: two slots, x + y in one slot, z, ...)
static void move(call* c) {
    gun* g = c->argc >= 4 ? known(c->args) : nullptr;
    if (!g) return g_move(c);
    float to[3]; memcpy(to, c->args + 2, sizeof to);
    if (memcmp(to, g->at, sizeof to)) {
        memcpy(g->at, to, sizeof to);
        char m[120]; const int n = snprintf(m, sizeof m, "\"%s %.4f %.4f %.4f\"", g->id, to[0], to[1], to[2]);
        if (n > 0 && n < (int)sizeof m) g_host->emit(g_host->ctx, {"kriss_vector:store_pos", 22}, {m, (size_t)n}, 1);
    }
    g_move(c);
}

extern "C" __declspec(dllexport) int vise_plugin_init(const host_api* h, plugin_info* info) {
    if (!h || !info) return 1;
    if (h->major != 1 || h->minor < 6 || h->size < sizeof *h) return 2;
    *info = {sizeof *info, 1, 6, {"kriss_store", 11}, {"2.4.0", 5}, {"KRISS Vector", 12}};
    g_host = h;
    const hook_desc hooks[] = {
        {sizeof(hook_desc), 0, 0x93e920, (void*)menu, (void**)&g_menu, MENU, sizeof MENU, 0},
        {sizeof(hook_desc), 0, 0x6132b0, (void*)buy, (void**)&g_buy, BUY, sizeof BUY, 0},
        {sizeof(hook_desc), 0, 0x4a848b0, (void*)keys, (void**)&g_keys, KEYS, sizeof KEYS, 0},
        {sizeof(hook_desc), 0, 0x4a7e7c0, (void*)add, (void**)&g_add, KEYS, sizeof KEYS, 0},
        {sizeof(hook_desc), 0, 0x3cd7220, (void*)move, (void**)&g_move, MOVE, sizeof MOVE, 0},
    };
    for (auto& d : hooks) {
        uint64_t handle = 0;
        if (int st = h->register_hook(h->ctx, &d, &handle)) { say("kriss_store: not hooked, store stays as it was"); return st; }
    }
    say("kriss_store: ready, ammo on sale");
    return 0;
}
extern "C" __declspec(dllexport) void vise_plugin_shutdown(const host_api*) {} // VISE removes the hook itself
