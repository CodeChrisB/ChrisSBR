--!strict
-- Chriss SBR 2 0.3.0 for GTA VI 1.0.2.1 (VISE). Credits: see README.txt.
-- The game's MP5 ("Vom Feuer VF5") becomes the Vector: name, picture and look. It stays the game's own gun, so the store's
-- MODIFY page, magazines, suppressors and saves work by themselves. Its stock model is
-- hidden and props are pinned to it: body, stock, sight, barrel and the moving trigger, handle, bolt, mag. Moving a part = pinning it anew
-- with another offset. Gun space: metres, +x muzzle, +y left, +z up, origin = pistol grip.

local MenuBridge = require("menu_bridge")
local Parts = require("kriss_vector_parts")
local N = vise.native.call

local GUN = vise.joaat("weaponspec_smg_compact_default") -- the MP5, also the text label of its name
local ACQUIRE_REASON = 0xE5191663
local L_HAND = vise.joaat("skel_l_hand")
local MAG_DOWN = { -0.297, 0, -0.955 } -- the way the magazine slides out
local MAG_GRAB = { 0.112, 0, -0.165 } -- where a hand holds it
local GRAB_NEAR = 0.15 -- wrist to magazine
local L_PALM = vise.joaat("PH_L_Hand")
local PALM = { 0.262, 0.008, -0.01 } -- under the barrel; the MP5 pose alone puts the palm at x 0.16, in the magazine well
local BOLT_BACK, BOLT_S = 0.045, 0.07
local HANDLE_BACK = 0.05
-- With a foregrip the game closes the hand to a fist by itself, so the palm goes BESIDE the grip (y), never into its middle.
local GRIP_PALM = { 0.262, 0.026, -0.037 }
local ANGLED_PALM = { 0.24, 0.036, -0.021 } -- gripa
local MAGS = Parts.GROUPS[1]

type V = { number }
type Part = { name: string, model: string, h: string?, asked: number, at: V, on: string?, off: V, shown: boolean? }
local PARTS: { Part } = {}
for _, n in Parts.NAMES do
    table.insert(PARTS, { name = n, model = vise.mm3_64("kv_" .. n), h = nil, asked = -100, at = { 0, 0, 0 }, on = nil, off = { 0, 0, 0 }, shown = nil })
end

local clock = 0
local function say(m: string)
    vise.log("kriss_vector: " .. m)
end
local function get(key: string, default: number): number
    local v = tonumber(vise.storage.get(key))
    return if v ~= nil and v == v then v else default
end
-- fine tuning, changed in the VISE Menu
local tune: { [string]: number } = {}
for k, d in { x = 0, y = 0, z = 0, turn = 0, shot = 1, reload = 1, hand = 0, always = 0 } do
    tune[k] = get(k, d)
end
local turn_known = get("turn_known", 0) == 1
local function keep(k: string, v: number)
    tune[k] = v
    vise.storage.set(k, tostring(v))
end

local function ok(h: any): boolean
    return type(h) == "string" and vise.native.handle_valid(h) and N("ENTITY::DOES_ENTITY_EXIST", "h->b", h)
end
local function where(h: string, x: number, y: number, z: number): V
    local a, b, c = N("ENTITY::GET_OFFSET_FROM_ENTITY_IN_WORLD_COORDS", "h,v3->v3", h, x, y, z)
    return { a, b, c }
end
-- gun space <-> the stock weapon's own axes: a turn about z, `tune.turn` quarters
local function to_weapon(v: V): V
    local a = tune.turn * math.pi / 2
    local c, s = math.cos(a), math.sin(a)
    return { v[1] * c - v[2] * s, v[1] * s + v[2] * c, v[3] }
end
local function to_gun(v: V): V
    local a = tune.turn * math.pi / 2
    local c, s = math.cos(a), math.sin(a)
    return { v[1] * c + v[2] * s, v[2] * c - v[1] * s, v[3] }
end

-- ---------------------------------------------------------------- the weapon

local reg: any = nil
local next_try = 3
local want_give, want_equip = false, false
local wanted, next_own, fill_on_draw = false, 5, false -- for carry_own: asked for in the menu
local swapping, tries, seen_guns, seen_kinds, none_since = false, 0, "", "", -1
local ammo_tries, ammo_asked = 0, 0
local had_room = true
local missing_since = -1 -- the inventory says carried, the character does not have it

local function register()
    if reg ~= nil or clock < next_try then
        return
    end
    next_try = clock + 1.5
    if N("VISE::_TEXT_SET", "u64,buf->i32", GUN, buffer.fromstring("Chriss SBR 2\0")) == 1 then
        reg = { weapon_hash = GUN, item_hash = GUN }
        say(string.format("the MP5 0x%08X is the Vector now", GUN))
    end
end

local BACK = { 9, 10 } -- where a long gun hangs (WEAPON_ATTACH_POINT_RIFLE, _RIFLE_ALTERNATE); 0 is the hand
local function weapon_at(ped: string, point: number): number
    local b = buffer.create(16)
    return if N("WEAPON::GET_CURRENT_PED_WEAPON", "h,buf,i32,b->b", ped, b, point, false) then buffer.readu32(b, 0) else 0
end
local function in_hand(ped: string): number
    return weapon_at(ped, 0)
end
local function clip_now(ped: string): number?
    local guid, n = buffer.create(16), buffer.create(4)
    if N("WEAPON::_GET_CURRENT_PED_WEAPON_GUID", "h,buf->b", ped, guid)
        and N("WEAPON::GET_AMMO_IN_CLIP_BY_INVENTORY_UID", "h,buf,buf->b", ped, n, guid) then
        return buffer.readi32(n, 0)
    end
    return nil
end

local function fill_ammo(ped: string): boolean
    local guid, limit = buffer.create(16), buffer.create(4)
    if in_hand(ped) ~= reg.weapon_hash or not N("WEAPON::_GET_CURRENT_PED_WEAPON_GUID", "h,buf->b", ped, guid) then
        return false
    end
    local ammo = N("WEAPON::_GET_CURRENT_AMMO_TYPE_FROM_GUID", "h,buf->u32", ped, guid)
    if ammo == 0 then
        ammo = N("WEAPON::_GET_DEFAULT_AMMO_TYPE_FOR_WEAPON", "u32->u32", reg.weapon_hash)
    end
    if ammo == 0 or not N("WEAPON::GET_MAX_AMMO_BY_TYPE", "h,buf,u32->b", ped, limit, ammo) then
        return false
    end
    local most = buffer.readi32(limit, 0)
    if most <= 0 then
        return false
    end
    if N("WEAPON::GET_PED_AMMO_BY_TYPE", "h,u32->i32", ped, ammo) < most then
        if ammo_asked ~= ammo then -- asked once, the game books it some ticks later
            N("WEAPON::SET_PED_AMMO_BY_TYPE", "h,u32,i32,u32->", ped, ammo, most, ACQUIRE_REASON)
            ammo_asked = ammo
        end
        return false
    end
    local clip = N("WEAPON::GET_MAX_AMMO_IN_CLIP", "h,u32->i32", ped, reg.weapon_hash)
    return clip > 0 and N("WEAPON::SET_AMMO_IN_CLIP", "h,buf,i32->b", ped, guid, math.min(clip, most))
end

-- Takes every Vector out of the inventory. The game removes by GUID, so the gun is drawn first and checked to be ours.
local remove_until, next_remove = 0, 0
local function remove(ped: string)
    if reg == nil or clock >= remove_until or clock < next_remove then
        return
    end
    next_remove = clock + 0.7
    if not N("WEAPON::HAS_PED_GOT_WEAPON", "h,u32,i32,b->b", ped, reg.weapon_hash, 0, false) then
        remove_until = 0
        say("removed, none left")
        return
    end
    local guid = buffer.create(16)
    if in_hand(ped) ~= reg.weapon_hash then
        N("WEAPON::SET_CURRENT_PED_WEAPON", "h,u32,b,i32,b,b,i32->", ped, reg.weapon_hash, true, 0, false, false, 0)
    elseif N("WEAPON::_GET_CURRENT_PED_WEAPON_GUID", "h,buf->b", ped, guid) then
        say("remove: " .. tostring(N("WEAPON::_REMOVE_WEAPON_FROM_PED_BY_GUID", "h,buf,u32->i32", ped, guid, vise.joaat("REMOVE_REASON_DEFAULT"))))
    end
end

local function requests(ped: string)
    if reg == nil then
        return
    end
    if want_give then
        want_give = false
        wanted, next_own, tries = true, 0, 0 -- carry_own brings the owned one, or a new one if there is none
        want_equip, ammo_tries, ammo_asked = true, 300, 0
    end
    if want_equip and N("WEAPON::HAS_PED_GOT_WEAPON", "h,u32,i32,b->b", ped, reg.weapon_hash, 0, false) then
        want_equip = false
        N("WEAPON::SET_CURRENT_PED_WEAPON", "h,u32,b,i32,b,b,i32->", ped, reg.weapon_hash, true, 0, false, false, 0)
    end
    if ammo_tries > 0 and not want_equip then
        ammo_tries = if fill_ammo(ped) then 0 else ammo_tries - 1
    end
end

-- ---------------------------------------------------------------- the parts

local told: { [string]: boolean } = {}
local function once(key: string, m: string)
    if not told[key] then
        told[key] = true
        say(m)
    end
end

-- Attachments: read from the gun and kept for later.
local on_gun, fitted = Parts.wear(Parts.parse(vise.storage.get("fitted") or ""))
local others = "" -- all items on the gun with their flag byte (1 = fitted, 0 = only bought), for the log
-- The gun is a tree of items: gun > base part > fitted parts. Counts what it saw, 0 = could not be read.
local function walk(inv: number, id: buffer, depth: number, found: { [string]: boolean }): number
    local o, seen = buffer.create(256), 0
    if not N("INVENTORY::INVENTORY_GET_INVENTORY_ITEM", "i32,buf,buf,b->b", inv, id, o, false) then
        return 0
    end
    for i = 0, math.min(buffer.readu32(o, 0x38), 40) - 1 do
        local c = buffer.create(256)
        if N("INVENTORY::_INVENTORY_GET_INVENTORY_ITEM_CHILD", "i32,buf,i32,buf->b", inv, id, i, c) then
            seen += 1
            local n = Parts.name(buffer.readu32(c, 0x10))
            if n and buffer.readu8(c, 0x28) ~= 0 then -- 0 = bought, but another one is fitted (seen: mag 0, magmed 1)
                found[n] = true
            end
            others ..= string.format(" %s:%d", n or string.format("%08X", buffer.readu32(c, 0x10)), buffer.readu8(c, 0x28))
            if depth < 2 then
                local key = buffer.create(32)
                buffer.copy(key, 0, c, 0, 16)
                seen += walk(inv, key, depth + 1, found)
            end
        end
    end
    return seen
end
-- The game knows guns the player OWNS (pathset_weapon, kept in the save and changed by the store) and guns he CARRIES. After
-- loading, the Vector is owned but not carried. So: carry the owned one with the most attachments; hand over a new one only
-- when none is owned (menu switch "always"). Before 0.2.1 a new bare one was handed over at each start, those can still be there.
local OWNED = vise.joaat("pathset_weapon")
local racks: { buffer } = {} -- the containers that hold a Vector, found once by going through the inventory from its 13 roots
local next_search = 0
local function each_child(inv: number, id: buffer, f: (buffer) -> ()): number
    local o, n = buffer.create(256), 0
    if N("INVENTORY::INVENTORY_GET_INVENTORY_ITEM", "i32,buf,buf,b->b", inv, id, o, false) then
        n = math.min(buffer.readu32(o, 0x38), 400)
        for i = 0, n - 1 do
            local c = buffer.create(256)
            if N("INVENTORY::_INVENTORY_GET_INVENTORY_ITEM_CHILD", "i32,buf,i32,buf->b", inv, id, i, c) then
                f(c)
            end
        end
    end
    return n
end
local function search(inv: number)
    racks, next_search = {}, clock + 20
    local seen, info = 0, ""
    local function go(id: buffer, depth: number, root: number)
        local held = false
        seen += each_child(inv, id, function(c: buffer)
            if buffer.readu32(c, 0x10) == GUN then
                held = true
                info ..= string.format(" root %d depth %d slot %08X id %08X%08X;", root, depth, buffer.readu32(c, 0x24), buffer.readu32(c, 0), buffer.readu32(c, 4))
            elseif depth < 3 and seen < 2000 then
                local key = buffer.create(32)
                buffer.copy(key, 0, c, 0, 16)
                go(key, depth + 1, root)
            end
        end)
        if held then
            table.insert(racks, id)
        end
    end
    for root = 0, 12 do
        local id = buffer.create(32)
        if root ~= 4 and N("INVENTORY::_INVENTORY_FIND_GUID_AT_SLOT", "i32,i32,buf->b", inv, root, id) then -- 4 = clothes, thousands
            go(id, 1, root)
        end
    end
    once("search" .. info, string.format("inventory: %d items, Vector:%s", seen, if info == "" then " none" else info))
end
local function own_guns(inv: number): { Parts.Own }
    local list: { Parts.Own } = {}
    local function look()
        list = {}
        local had: { [string]: boolean } = {} -- the same rack is reached from more than one root
        for _, rack in racks do
            each_child(inv, rack, function(c: buffer)
                local guid = buffer.readstring(c, 0, 16)
                if buffer.readu32(c, 0x10) == GUN and not had[guid] then
                    had[guid] = true
                    local id, tree = buffer.create(32), {}
                    buffer.copy(id, 0, c, 0, 16)
                    others = ""
                    walk(inv, id, 1, tree)
                    once("items" .. others, "owned gun has:" .. string.sub(others, 1, 600))
                    table.insert(list, { id = id, carried = buffer.readu8(c, 0x28) ~= 0, fitted = tree })
                end
            end)
        end
    end
    look()
    local count = N("INVENTORY::_INVENTORY_GET_ITEM_QUANTITY_IN_PATHSET", "i32,u32,u32->i32", inv, GUN, OWNED)
    if #list < math.max(count, 1) and clock >= next_search then
        search(inv)
        look()
    end
    if #list == 0 and count > 0 then
        error("the game counts " .. count .. " owned, none found", 0) -- stops here: an empty list would hand over one more
    end
    return list
end
local function carry_own(ped: string)
    if reg == nil or remove_until > clock or clock < next_own then
        return
    end
    next_own = clock + 2
    if N("ENTITY::IS_ENTITY_DEAD", "h->b", ped) then
        tries = 0 -- a new life, new tries
        return
    end
    if N("PED::IS_PED_IN_ANY_VEHICLE", "h,b->b", ped, false) or tries >= 6 then
        return
    end
    local inv = N("INVENTORY::_INVENTORY_GET_INVENTORY_ID_FROM_PED", "h->i32", ped)
    local guns, s, kinds = own_guns(inv), "", ""
    local best, carried = Parts.choose(guns)
    for _, g in guns do
        local _, parts = Parts.wear(g.fitted)
        s ..= string.format(" %s%s;", if g.carried then "CARRIED " else "", parts)
        kinds ..= parts .. ";"
    end
    if kinds ~= seen_kinds then -- without "carried": that changes with every try
        seen_kinds, tries = kinds, 0
    end
    if s ~= seen_guns then
        seen_guns = s
        say("owned:" .. (if s == "" then " none" else s))
    end
    if best then
        none_since = -1
    end
    -- Dying takes the gun off the character but leaves its "carried" mark set (seen live 2026-12-28), and equipping a marked
    -- one does nothing. So: after 5 s without it take the mark off, the next round puts the gun on again.
    if carried == nil or N("WEAPON::HAS_PED_GOT_WEAPON", "h,u32,i32,b->b", ped, reg.weapon_hash, 0, false) then
        missing_since = -1
    elseif missing_since < 0 then
        missing_since = clock
    end
    -- Two long guns fit on the back. With both places taken the game says yes to everything and hands over nothing: wait.
    local room = best == nil or missing_since < 0 and carried ~= nil or N("WEAPON::_GET_PED_HAS_SPACE_FOR_WEAPON_GUID", "h,buf->b", ped, best.id)
    if room ~= had_room then
        had_room = room
        say(if room then "room for the gun" else "no room for the gun: put one of the two long guns away, then it comes back")
    end
    if not room then
        wanted, swapping, tries = false, false, 0
        return
    end
    if carried and missing_since >= 0 and (wanted or tune.always == 1) and (wanted or clock - missing_since > 5) then
        tries += 1
        say("marked as carried but gone, taken off the list: " .. tostring(N("INVENTORY::_INVENTORY_EQUIP_ITEM_WITH_GUID", "i32,buf,b,u32->i32", inv, carried.id, false, 0)))
        swapping, wanted, next_own = true, false, clock + 0.5
    elseif carried and best and best ~= carried then -- first put the bare one away, the next round takes the other
        tries += 1
        say("put away the bare one: " .. tostring(N("INVENTORY::_INVENTORY_EQUIP_ITEM_WITH_GUID", "i32,buf,b,u32->i32", inv, carried.id, false, 0)))
        swapping, next_own = true, clock + 0.5
    elseif carried == nil and best and (swapping or wanted or tune.always == 1) then
        tries += 1
        fill_on_draw = not swapping
        say("carry the own one: " .. tostring(N("INVENTORY::_INVENTORY_EQUIP_ITEM_WITH_GUID", "i32,buf,b,u32->i32", inv, best.id, true, 0)))
    elseif best == nil and none_since < 0 then
        none_since = clock -- the save may still be loading
    elseif best == nil and (wanted or clock - none_since > 15) and (wanted or tune.always == 1) and not N("WEAPON::HAS_PED_GOT_WEAPON", "h,u32,i32,b->b", ped, reg.weapon_hash, 0, false) then
        tries += 1
        fill_on_draw, wanted, next_own = true, false, clock + 10
        say("none owned, handed over: " .. tostring(N("VISE::_GIVE_ITEM_TO_PED", "h,u32,i32,i32->i32", ped, reg.item_hash, 1, 2)))
    else
        swapping, wanted = false, wanted and best == nil
        if carried and missing_since < 0 then
            tries = 0
        end
    end
end

-- The store has no way to take a suppressor off. So: aim and press D-pad left (or K). It stays bought and fitted in the
-- inventory, only the gun object loses the part, again after each time the game makes that object anew.
local taken_off = get("taken_off", 0)
local function on_weapon(weapon: string, item: number): boolean
    return N("WEAPON::_IS_WEAPON_MOD_ON_WEAPON_OBJECT", "h,u32->b", weapon, item)
end
local function keep_off(weapon: string)
    if taken_off ~= 0 and on_weapon(weapon, taken_off) then
        N("WEAPON::_REMOVE_WEAPON_OBJECT_COMPONENT", "h,u32->b", weapon, taken_off)
    end
end
local next_look = 0
local function switch_suppressor(weapon: string)
    if not (vise.input.pad_is_down("LT") and vise.input.pad_just_pressed("DPAD_LEFT") or vise.input.just_pressed("K")) then
        return
    end
    local was = taken_off
    taken_off = 0
    if was ~= 0 then
        local list = buffer.create(48) -- the game's script array: count at 8, bytes per entry at 16, entries from 40
        buffer.writeu32(list, 8, 1)
        buffer.writeu32(list, 12, 1)
        buffer.writeu32(list, 16, 4)
        buffer.writeu32(list, 40, was)
        N("WEAPON::_ADD_WEAPON_OBJECT_COMPONENTS", "h,buf->b", weapon, list)
    else
        for _, item in Parts.SUPPRESSORS do
            if on_weapon(weapon, item) then
                taken_off = item
            end
        end
        keep_off(weapon)
    end
    vise.storage.set("taken_off", tostring(taken_off))
    next_look = clock + 0.2
    say(string.format("suppressor %s", if taken_off ~= 0 then "off" elseif was ~= 0 then "on" else "switch: none fitted"))
end
local dressed = false -- the parts have the right colour
local looked: string? = nil -- the gun object the log line below was written for
local function look_at_gun(ped: string, weapon: string, held: boolean)
    if clock < next_look then
        return
    end
    next_look = clock + 0.5
    keep_off(weapon)
    local found, how = Parts.on_object(weapon), "object"
    local id = buffer.create(32)
    if held and N("WEAPON::_GET_CURRENT_PED_WEAPON_GUID", "h,buf->b", ped, id) then
        local tree = {}
        others = ""
        local seen = walk(N("INVENTORY::_INVENTORY_GET_INVENTORY_ID_FROM_PED", "h->i32", ped), id, 1, tree)
        if taken_off ~= 0 then
            tree.supp, tree.suppl = nil, nil
        end
        if found == nil and seen > 0 then
            found, how = tree, "inventory"
        end
        if found then
            Parts.add_colours(tree, found)
        end
        if looked ~= weapon then -- tells two Vectors in the inventory apart
            looked = weapon
            local _, a = Parts.wear(found or {})
            local _, b = Parts.wear(tree)
            say(string.format("in hand: gun %08X%08X, %d items, by %s %s, by inventory %s", buffer.readu32(id, 0), buffer.readu32(id, 4), seen, how, a, b))
            say("also on it:" .. string.sub(others, 1, 600))
        end
    end
    if found == nil then
        return
    end
    local on, now = Parts.wear(found)
    if now ~= fitted then
        on_gun, fitted, dressed = on, now, false
        vise.storage.set("fitted", now)
        vise.events.emit("kriss_vector:parts", now)
        say("fitted, by " .. how .. ": " .. now)
    end
end

local function drop_part(p: Part)
    if p.h ~= nil and ok(p.h) then
        Parts.delete(p.h)
    end
    p.h, p.on, p.shown = nil, nil, nil
end

-- Makes the props that are missing. The create call gives no handle, so the object is looked for where it was asked for.
local function dress()
    dressed = true
    for _, p in PARTS do
        local name = Parts.model(p.name, on_gun)
        local model = vise.mm3_64(name)
        if model ~= p.model and name ~= "kv_" .. p.name and not N("STREAMING::IS_MODEL_VALID", "u64->b", model) then
            once(name, name .. " is not known, restart the game")
            model = vise.mm3_64("kv_" .. p.name)
        end
        if model ~= p.model then
            drop_part(p)
            p.model, p.asked = model, -100
        end
    end
end
-- Once after loading: parts an earlier run left on the gun.
local swept = false
local function sweep(ped: string)
    swept = true
    local at = where(ped, 0, 0, 0)
    for _, p in PARTS do
        for _ = 1, 4 do
            local h = N("OBJECT::GET_CLOSEST_OBJECT_OF_TYPE", "v3,f32,u64,u64,b->h", at[1], at[2], at[3], 3, vise.mm3_64("kv_" .. p.name), 0, false)
            if not ok(h) or N("ENTITY::GET_ENTITY_LOD_DIST", "h->i32", h) == 400 then
                break
            end
            say("left over: " .. p.name)
            Parts.delete(h)
        end
    end
end
local function ready(ped: string): boolean
    if not swept then
        sweep(ped)
        return false -- the next tick makes the new ones
    end
    if not dressed then
        dress()
    end
    local all = true
    for i, p in PARTS do
        if not on_gun[p.name] then
            drop_part(p)
            continue
        end
        if p.h ~= nil and not ok(p.h) then
            p.h, p.on, p.shown = nil, nil, nil
        end
        if p.h == nil then
            if not N("STREAMING::IS_MODEL_VALID", "u64->b", p.model) then
                once(p.name, "model kv_" .. p.name .. " is not known: mods\\stream\\addon is read at game start, restart the game")
                if p.name == "body" then
                    return false
                end
                continue
            end
            all = false
            if not N("STREAMING::HAS_MODEL_LOADED", "u64->b", p.model) then
                N("STREAMING::REQUEST_MODEL", "u64->", p.model)
            elseif clock - p.asked > 6 then
                p.at, p.asked = where(ped, 0, 0, 2.2 + i % 10 * 0.3), clock
                N("VISE::_CREATE_OBJECT", "u64,v3,b->i32", p.model, p.at[1], p.at[2], p.at[3], false)
            else
                for _, mission in { true, false } do
                    local h = N("OBJECT::GET_CLOSEST_OBJECT_OF_TYPE", "v3,f32,u64,u64,b->h", p.at[1], p.at[2], p.at[3], 3, p.model, 0, mission)
                    -- 400 = made by kriss_vector_preview for the store counter, which hides and deletes its parts again
                    if ok(h) and N("ENTITY::GET_ENTITY_LOD_DIST", "h->i32", h) ~= 400 then
                        p.h, p.on, p.shown = h, nil, nil
                        N("ENTITY::SET_ENTITY_COLLISION", "h,b,b,b->", h, false, false, false)
                        break
                    end
                end
            end
        end
    end
    return all
end

local function pin(p: Part, weapon: string, x: number, y: number, z: number)
    local d = math.abs(p.off[1] - x) + math.abs(p.off[2] - y) + math.abs(p.off[3] - z)
    if p.on == weapon and d < 0.0004 then
        return
    end
    local o = to_weapon({ x + tune.x, y + tune.y, z + tune.z })
    N("ENTITY::ATTACH_ENTITY_TO_ENTITY", "h,h,i32,v3,v3,b,b,b,b,i32->", p.h, weapon, -1, o[1], o[2], o[3], 0, 0, tune.turn * math.pi / 2, false, false, false, false, 2)
    p.on, p.off = weapon, { x, y, z }
end
local function repin()
    for _, p in PARTS do
        p.on = nil
    end
end
local function show(p: Part, on: boolean)
    if p.shown ~= on then
        p.shown = on
        N("ENTITY::SET_ENTITY_VISIBLE", "h,b->", p.h, on)
    end
end

-- ---------------------------------------------------------------- movement and sound

local gun: string? = nil -- the stock weapon object that wears the parts
local clip: number? = nil
local shot_at = -10
local rl = { on = false, t = 0, state = "in", empty = false, anchor = { 0, 0, 0 } :: V, far = 0, off = { 0, 0, 0 } :: V, charge = -1, released = false }
local reload_s = get("reload_s", 2.3)

local function sound(name: string, volume: number)
    if gun ~= nil then
        local p = where(gun, 0, 0, 0)
        vise.audio.play_at("kriss_vector/" .. name .. ".wav", p[1], p[2], p[3], { volume = volume, near = 3, far = if name == "fire" then 90 else 15 })
    end
end
local function click(name: string)
    if tune.reload == 1 then
        sound(name, 0.7)
    end
end

local function seat()
    rl.state = "seated"
    click("mag_in")
    if rl.empty then
        rl.charge = 0
        rl.released = false
        click("charge_back")
    end
end

-- The magazine goes where the left hand goes, so it fits whatever reload the game plays.
local function reload(ped: string, weapon: string, dt: number)
    local now = N("PED::IS_PED_RELOADING", "h->b", ped)
    if now and not rl.on then
        rl.on, rl.t, rl.state, rl.far, rl.charge, rl.empty = true, 0, "in", 0, -1, (clip or 1) == 0
        click("start")
    elseif not now and rl.on then
        rl.on = false
        if rl.state == "seated" and rl.t > 0.8 and rl.t < 6 then
            reload_s = rl.t
            vise.storage.set("reload_s", string.format("%.2f", rl.t))
        elseif rl.state == "out" or rl.state == "slide" then
            seat()
        end
    end
    if rl.on then
        rl.t += dt
        local bone = N("PED::GET_PED_BONE_INDEX", "h,u32->i32", ped, L_HAND)
        local hand: V? = nil
        if bone >= 0 then
            local x, y, z = N("ENTITY::GET_WORLD_POSITION_OF_ENTITY_BONE", "h,i32->v3", ped, bone)
            local a, b, c = N("ENTITY::GET_OFFSET_FROM_ENTITY_GIVEN_WORLD_COORDS", "h,v3->v3", weapon, x, y, z)
            local g = to_gun({ a, b, c })
            hand = { g[1] - tune.x, g[2] - tune.y, g[3] - tune.z }
        end
        local h = hand
        if rl.state == "in" then
            local near = h ~= nil and math.sqrt((h[1] - MAG_GRAB[1]) ^ 2 + (h[2] - MAG_GRAB[2]) ^ 2 + (h[3] - MAG_GRAB[3]) ^ 2) < GRAB_NEAR
            if h ~= nil and near and rl.t > 0.1 then
                rl.state, rl.anchor = "out", h
                click("mag_out")
            elseif rl.t > reload_s * 0.4 then -- the hand never came near: a plain slide out and in
                rl.state, rl.far = "slide", rl.t
                click("mag_out")
            end
        elseif rl.state == "out" and h ~= nil then
            local d = { h[1] - rl.anchor[1], h[2] - rl.anchor[2], h[3] - rl.anchor[3] }
            local dist = math.sqrt(d[1] ^ 2 + d[2] ^ 2 + d[3] ^ 2)
            rl.far = math.max(rl.far, dist)
            local along = math.max(0, d[1] * MAG_DOWN[1] + d[2] * MAG_DOWN[2] + d[3] * MAG_DOWN[3])
            -- in the well it can only slide; further out it is free
            local free = math.clamp((dist - 0.08) / 0.06, 0, 1)
            for i = 1, 3 do
                rl.off[i] = MAG_DOWN[i] * along * (1 - free) + d[i] * free
            end
            if rl.far > 0.12 and dist < 0.045 then
                seat()
            end
        elseif rl.state == "slide" then
            local k = (rl.t - rl.far) / math.max(0.4, reload_s * 0.4)
            local out = 0.22 * math.sin(math.pi * math.clamp(k, 0, 1))
            rl.off = { MAG_DOWN[1] * out, 0, MAG_DOWN[3] * out }
            if k >= 1 then
                seat()
            end
        end
    end
    if rl.state == "seated" or not rl.on then
        local k = math.max(0, 1 - dt / 0.04) -- the last bit into the well
        rl.off = { rl.off[1] * k, rl.off[2] * k, rl.off[3] * k }
    end
end

-- Front hand: the game's arm reach pulls the left palm to PALM. The target is corrected by what the palm really does.
local fix: V = { 0, 0, 0 }
local calm = 0
local BUSY = { "PED::IS_PED_RELOADING", "TASK::IS_PED_SPRINTING", "PED::IS_PED_SWIMMING", "PED::IS_PED_CLIMBING", "PED::IS_PED_VAULTING",
    "PED::IS_PED_JUMPING", "PED::IS_PED_FALLING", "PED::IS_PED_RAGDOLL", "PED::IS_PED_IN_MELEE_COMBAT" }
local function front_hand(ped: string, weapon: string, dt: number)
    local busy = rl.charge >= 0 or N("PED::IS_PED_IN_ANY_VEHICLE", "h,b->b", ped, false)
    for _, name in BUSY do
        busy = busy or N(name, "h->b", ped)
    end
    local bone = N("PED::GET_PED_BONE_INDEX", "h,u32->i32", ped, L_PALM)
    if busy or bone < 0 then
        calm = 0
        return -- not asked again = the game lets the arm go by itself
    end
    local x, y, z = N("ENTITY::GET_WORLD_POSITION_OF_ENTITY_BONE", "h,i32->v3", ped, bone)
    local a, b, c = N("ENTITY::GET_OFFSET_FROM_ENTITY_GIVEN_WORLD_COORDS", "h,v3->v3", weapon, x, y, z)
    local g = to_gun({ a, b, c })
    local palm = if on_gun.gripa then ANGLED_PALM elseif on_gun.grip or on_gun.gript or on_gun.gripf then GRIP_PALM else PALM
    local want = { palm[1] + tune.x + tune.hand, palm[2] + tune.y, palm[3] + tune.z }
    -- far away = the hand is busy with something of its own (drawing the gun, waving, a phone)
    if math.abs(g[1] - want[1]) + math.abs(g[2] - want[2]) + math.abs(g[3] - want[3]) > 0.26 then
        calm = 0
        return
    end
    calm += dt
    if calm < 0.25 then
        return
    end
    if calm > 0.6 then -- the reach has blended in: correct slowly
        for i = 1, 3 do
            fix[i] = math.clamp(fix[i] + (want[i] - g[i]) * math.min(1, dt * 3), -0.08, 0.08)
        end
    end
    local o = to_weapon({ want[1] + fix[1], want[2] + fix[2], want[3] + fix[3] })
    -- 3 = left arm, flag 4 is the one that moved it (0 and 1 did nothing clear), blend in/out in ms
    N("PED::SET_IK_TARGET", "h,i32,h,i32,v3,i32,i32,i32->", ped, 3, weapon, -1, o[1], o[2], o[3], 4, 150, 150)
end

local function handle_back(dt: number): number
    if rl.charge < 0 then
        return 0
    end
    rl.charge += dt
    local t = rl.charge
    if t >= 0.25 and not rl.released then
        rl.released = true
        click("charge_release")
    end
    if t > 0.31 then
        rl.charge = -1
        return 0
    end
    return HANDLE_BACK * (if t < 0.17 then t / 0.17 elseif t < 0.25 then 1 else (0.31 - t) / 0.06)
end

-- Which way does the stock gun point in its own axes? Known at the first shot: the barrel then looks where the ped does.
local function learn_turn(ped: string, weapon: string)
    turn_known = true
    local o, a = where(ped, 0, 0, 0), where(ped, 0, 1, 0)
    local g = where(weapon, 0, 0, 0)
    local best, quarter, up = -2, 0, 0
    for q, d in { { 1, 0 }, { 0, 1 }, { -1, 0 }, { 0, -1 } } do
        local w = where(weapon, d[1], d[2], 0)
        local dot = (w[1] - g[1]) * (a[1] - o[1]) + (w[2] - g[2]) * (a[2] - o[2])
        if dot > best then
            best, quarter = dot, q - 1
        end
    end
    up = where(weapon, 0, 0, 1)[3] - g[3]
    say(string.format("barrel is weapon axis %d (fit %.2f), up fit %.2f", quarter, best, up))
    if best < 0.7 or up < 0.7 then
        return -- crouched, leaning or an odd model: keep what is set
    end
    vise.storage.set("turn_known", "1")
    keep("turn", quarter)
    repin()
end

local function bare(weapon: string?) -- the stock model comes back
    if weapon ~= nil and ok(weapon) then
        N("ENTITY::SET_ENTITY_ALPHA", "h,i32,b->", weapon, 255, false)
        N("ENTITY::SET_ENTITY_VISIBLE", "h,b->", weapon, true)
    end
end

local function undress()
    bare(gun)
    gun, clip = nil, nil
    rl.on, rl.state, rl.charge = false, "in", -1
    for _, p in PARTS do
        drop_part(p)
        p.asked = -100
    end
end

local next_back = 0
local function dress(ped: string, dt: number)
    if reg == nil then
        return
    end
    local held = in_hand(ped) == reg.weapon_hash
    local point: number? = if held then 0 else nil
    if not held and clock >= next_back then -- bought or loaded, it hangs on the back before it was ever in the hand
        next_back = clock + 0.5
        for _, at in BACK do
            if weapon_at(ped, at) == reg.weapon_hash then
                point = at
                break
            end
        end
    end
    if point then
        local w = N("WEAPON::GET_CURRENT_PED_WEAPON_ENTITY_INDEX", "h,i32->h", ped, point)
        if ok(w) and w ~= gun then
            bare(gun)
            gun, clip = w, nil
            if fill_on_draw then
                fill_on_draw, ammo_tries, ammo_asked = false, 300, 0
            end
            say("worn by model " .. tostring(N("ENTITY::GET_ENTITY_MODEL", "h->u64", w)) .. " at point " .. point)
        end
    end
    -- put away or dropped, the same object stays dressed for as long as it exists
    local weapon = gun
    if weapon == nil then
        return
    elseif not ok(weapon) then
        undress()
        return
    end
    if held then
        switch_suppressor(weapon)
    end
    look_at_gun(ped, weapon, held)
    if not ready(ped) then
        return
    end
    if held then
        local n = clip_now(ped)
        local firing = N("PED::IS_PED_SHOOTING", "h->b", ped)
        if (n ~= nil and clip ~= nil and n < clip) or (n == nil and firing and clock - shot_at > 0.07) then
            shot_at = clock
            if tune.shot == 1 then
                sound(if on_gun.supp or on_gun.suppl then "fire_supp" else "fire", 0.55)
            end
            if firing and not turn_known then
                learn_turn(ped, weapon)
            end
        end
        reload(ped, weapon, dt)
        front_hand(ped, weapon, dt)
        clip = n or clip
    else
        rl.on, rl.state, rl.off = false, "in", { 0, 0, 0 }
    end
    local since = clock - shot_at
    local empty = held and clip == 0 and rl.charge < 0 and rl.state ~= "seated"
    local back = if empty then 1 elseif since < BOLT_S then 1 - math.abs(since / BOLT_S * 2 - 1) else 0
    -- the bolt is open at the moment of the shot already, so that one tick shows it
    if since == 0 then
        back = 1
    end
    local handle = handle_back(dt)
    local body = N("ENTITY::IS_ENTITY_VISIBLE", "h->b", ped)
    for _, p in PARTS do
        if p.h == nil then
            continue -- an attachment that is not fitted
        end
        if p.name == "bolt" then
            pin(p, weapon, -math.max(back * BOLT_BACK, handle), 0, 0)
        elseif p.name == "handle" then
            pin(p, weapon, -handle, 0, 0)
        elseif p.name == "trigger" or p.name == "triggerc" then
            pin(p, weapon, if since < 0.12 then -0.004 else 0, 0, 0)
        elseif table.find(MAGS, p.name) then
            pin(p, weapon, rl.off[1], rl.off[2], rl.off[3])
        else
            pin(p, weapon, 0, 0, Parts.LIFT[p.name] or 0)
        end
        show(p, body)
    end
    -- transparent, not SET_ENTITY_VISIBLE false: the attached parts would vanish with it
    if N("ENTITY::GET_ENTITY_ALPHA", "h->i32", weapon) ~= 0 then
        N("ENTITY::SET_ENTITY_ALPHA", "h,i32,b->", weapon, 0, false)
    end
end

-- ---------------------------------------------------------------- menu and loop

local bridge = MenuBridge.new()
local page = bridge:add_menu("kriss_vector", "Chriss SBR 2", "Get the gun, sounds, fine tuning")
page:add_action("give", "Give me the Chriss SBR 2", "Adds it to your weapons with full ammo.", function()
    want_give = true
end)
page:add_action("remove", "Remove the Chriss SBR 2", "Takes it out of your weapons. Save the game afterwards.", function()
    keep("always", 0)
    want_give, want_equip, remove_until = false, false, clock + 15
end)
page:add_toggle("always", "Always have the SBR 2", "You get it back whenever it is missing, also after loading.", tune.always == 1, function(on: boolean)
    keep("always", if on then 1 else 0)
end)
page:add_action("ammo", "Fill ammo", "Works while you hold it.", function()
    ammo_tries, ammo_asked = 300, 0
end)
page:add_toggle("shot", "SBR 2 shot sound", "Played on top of the game's own shot.", tune.shot == 1, function(on: boolean)
    keep("shot", if on then 1 else 0)
end)
page:add_toggle("reload", "SBR 2 reload sounds", "Magazine and charging handle.", tune.reload == 1, function(on: boolean)
    keep("reload", if on then 1 else 0)
end)
for _, m in { { "x", 0.005, "forward" }, { "x", -0.005, "back" }, { "z", 0.005, "up" }, { "z", -0.005, "down" }, { "y", 0.005, "left" }, { "y", -0.005, "right" } } do
    local axis, step, word = m[1] :: string, m[2] :: number, m[3] :: string
    page:add_action("move_" .. word, "Move gun " .. word .. " 5 mm", "Fits the model to the hands. Kept.", function()
        keep(axis, math.clamp(tune[axis] + step, -0.3, 0.3))
        repin()
    end)
end
for _, m in { { 0.01, "forward" }, { -0.01, "back" } } do
    local step, word = m[1] :: number, m[2] :: string
    page:add_action("hand_" .. word, "Front hand " .. word .. " 1 cm", "Where the left hand holds the gun. Kept.", function()
        keep("hand", math.clamp(tune.hand + step, -0.1, 0.08))
    end)
end
page:add_action("turn", "Turn gun 90 degrees", "Only if it points the wrong way.", function()
    turn_known = true
    vise.storage.set("turn_known", "1")
    keep("turn", (tune.turn + 1) % 4)
    repin()
end)
page:add_action("reset", "Reset fine tuning", "Place and turn back to the start.", function()
    for _, k in { "x", "y", "z", "turn", "hand" } do
        keep(k, 0)
    end
    turn_known = false
    vise.storage.set("turn_known", "0")
    repin()
end)
bridge:sync(true)
vise.events.emit("kriss_vector:parts", fitted)

local owner: string? = nil
local failed = 0
vise.on_tick(function(dt: number)
    bridge:poll()
    if bridge:is_dirty() then
        bridge:sync(false)
    end
    if not vise.native.available() then
        return
    end
    local ped = N("PLAYER::PLAYER_PED_ID", "->h")
    if not ok(ped) or N("CAMERA::IS_SCREEN_FADED_OUT", "->b") then
        return
    end
    dt = math.clamp(dt, 0, 0.1)
    clock += dt
    if failed >= 3 then
        return
    end
    local fine, err = pcall(function()
        if owner ~= ped then -- other character: start anew
            if owner ~= nil then
                undress()
            end
            owner = ped
            racks, next_search, next_own, tries, swapping = {}, 0, clock + 5, 0, false -- the other one has guns of their own
            say("player model " .. tostring(N("ENTITY::GET_ENTITY_MODEL", "h->u64", ped)))
        end
        register()
        local read, why = pcall(carry_own, ped)
        if not read then
            next_own = math.huge
            say("carry_own: " .. tostring(why))
        end
        requests(ped)
        remove(ped)
        dress(ped, dt)
    end)
    if not fine then
        failed += 1
        say("error " .. failed .. " of 3: " .. tostring(err))
        pcall(undress)
    end
end)

vise.on_unload(function(reason: string)
    if reason ~= "shutdown" then
        pcall(undress)
    end
    vise.menu.sync('{"menus":[]}')
end)
say("0.3.0 loaded")
