--!strict
-- The store lifts its own MP5 object before the camera (gun list and MODIFY page). plugin\kriss_store.asi reports the store's
-- guns and where each one is moved to. This makes the MP5 invisible and puts the Vector's parts there.
-- (Asking the game for the gun's position does not work: it keeps answering the place 80 m below.)
local Parts = require("kriss_vector_parts")
local PAINTS = require("kriss_vector_paints")
local N = vise.native.call
local STOCK = string.lower(vise.mm3_64("w_smg_vomfeuer_01"))
local BLUR = 0x6F9D18D6 -- the store's screen effect: blurs and darkens everything but its own gun
local KEEP = 15 -- seconds the hidden parts stay for the next look
local NEXT_GUN = 3 -- seconds after our gun in which another one must come to get the blur back; later = the store was left
local NEAR = 3 -- metres from the camera: the shown gun is about 1.1 off, the others wait 80 below

type Part = { name: string, model: string, h: string?, asked: number, at: { number }, seen: boolean, look: string }
local parts: { Part } = {}
local clock, gone_at, next_look = 0, -100, 0
local target: Gun? = nil
type Gun = { id: string, h: string, mine: boolean?, at: number, pos: { number }?, turn: number, near: boolean?, hidden: number }
local guns: { Gun } = {} -- the store's display guns, newest last; it can make the same one twice
local cleared = false -- we switched the blur off
local list = "" -- what the gun in the hand wears, told by kriss_vector.luau
local last = ""
local turns = 0 -- counts moves

local function ok(h: any): boolean
    return type(h) == "string" and vise.native.handle_valid(h) and N("ENTITY::DOES_ENTITY_EXIST", "h->b", h)
end
local function drop()
    for _, p in parts do
        if ok(p.h) then
            Parts.delete(p.h :: string)
        end
    end
    parts = {}
end
local function show(p: Part, on: boolean)
    if p.seen ~= on then
        p.seen = on
        N("ENTITY::SET_ENTITY_VISIBLE", "h,b->", p.h, on)
    end
end
local function unhide()
    for _, g in guns do
        if g.mine and ok(g.h) then
            N("ENTITY::SET_ENTITY_ALPHA", "h,i32,b->", g.h, 255, false)
            N("ENTITY::SET_ENTITY_VISIBLE", "h,b->", g.h, true)
        end
    end
end
local function let_go()
    for _, p in parts do
        if ok(p.h) then
            show(p, false)
            N("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", p.h, true) -- hidden ones must not fall
        end
    end
    target, gone_at = nil, clock
end
vise.events.on("kriss_vector:parts", function(now: any)
    if type(now) == "string" then
        list = now
    end
end)
vise.events.on("kriss_vector:store_gun", function(id: any)
    if type(id) == "string" and #id == 32 then
        for i, g in guns do
            if g.id == id then
                return
            end
        end
        local h = string.gsub(id, "%x%x", function(b) return string.char(tonumber(b, 16) :: number) end)
        table.insert(guns, { id = id, h = h, mine = nil, at = clock, pos = nil, turn = 0, near = nil, hidden = 0 })
        if #guns > 16 then
            table.remove(guns, 1)
        end
    end
end)
vise.events.on("kriss_vector:store_pos", function(s: any)
    local id, x, y, z = string.match(tostring(s), "^(%x+) (%S+) (%S+) (%S+)$")
    for _, g in guns do
        if g.id == id then
            turns += 1
            g.turn = turns
            g.pos = { tonumber(x) or 0, tonumber(y) or 0, tonumber(z) or 0 }
        end
    end
end)

-- Everything on a store gun, colours too: "id all A B .." = the whole list, "id add A .." = fitted later. IS_WEAPON_MOD_ON.. may not know colours.
local on_it: { [string]: Parts.Set } = {}
local logged: Parts.Set = {}
vise.events.on("kriss_vector:store_items", function(s: any)
    local id, how, items = string.match(tostring(s), "^(%x+) (%a+)(.*)$")
    if not id then
        return
    end
    local now: Parts.Set, new = if how == "add" then on_it[id] or {} else {}, ""
    for hex in string.gmatch(items, "%x+") do
        local item = tonumber(hex, 16) :: number
        local name = Parts.name(item)
        if name then
            now[name] = true
        end
        if not logged[hex] and #new < 170 then
            logged[hex] = true
            new ..= string.format(" %s %s;", hex, name or PAINTS[item] or "?")
        end
    end
    on_it[id] = now
    if new ~= "" then
        vise.log("kriss_vector: store item, " .. how .. ":" .. new)
    end
end)

-- Which display gun is before the camera now? Ours, or another one: then the store's blur has to come back, it does not do that itself.
local function look()
    local x, y, z = N("CAMERA::GET_FINAL_RENDERED_CAM_COORD", "->v3")
    local best: Gun? = nil -- of those near the camera the one moved last
    for i = #guns, 1, -1 do
        local g = guns[i]
        if not ok(g.h) then
            if clock - g.at > 2 then
                table.remove(guns, i)
            end
        else
            if g.mine == nil then
                g.mine = string.lower(tostring(N("ENTITY::GET_ENTITY_MODEL", "h->u64", g.h))) == STOCK and not N("ENTITY::IS_ENTITY_ATTACHED", "h->b", g.h) -- attached = in somebody's hand
                if g.mine then
                    vise.log("kriss_vector: the store has an MP5")
                end
            end
            -- both, and again whenever the store undoes it
            if g.mine and (N("ENTITY::GET_ENTITY_ALPHA", "h->i32", g.h) ~= 0 or N("ENTITY::IS_ENTITY_VISIBLE", "h->b", g.h)) then
                g.hidden += 1
                N("ENTITY::SET_ENTITY_ALPHA", "h,i32,b->", g.h, 0, false)
                N("ENTITY::SET_ENTITY_VISIBLE", "h,b->", g.h, false)
                if g.hidden == 2 or g.hidden == 100 then
                    vise.log("kriss_vector: store MP5 hidden " .. g.hidden .. " times")
                end
            end
            local p = g.pos
            if p then
                local d = math.sqrt((p[1] - x) ^ 2 + (p[2] - y) ^ 2 + (p[3] - z) ^ 2)
                if g.mine and g.near ~= (d < NEAR) then
                    g.near = d < NEAR
                    vise.log(string.format("kriss_vector: store MP5 %s is %.2f m from the camera", string.sub(g.id, 17), d))
                end
                if d < NEAR and (best == nil or g.turn > best.turn) then
                    best = g
                end
            end
        end
    end
    local h = if best and best.mine then best else nil
    if h ~= target then
        if target ~= nil then
            let_go()
        end
        target, last, next_look = h, "", 0
        if h then
            local rx, ry, rz = N("ENTITY::GET_ENTITY_ROTATION", "h,i32->v3", h.h, 2)
            vise.log(string.format("kriss_vector: the store shows the Vector, turned %.2f %.2f %.2f", rx, ry, rz))
        end
    end
    if h == nil and best and cleared and clock - gone_at < NEXT_GUN then
        cleared = false
        N("GRAPHICS::_PLAY_ANIMPOSTFX_STACKHASH", "u32->", BLUR)
    end
end

-- The create call gives no handle: each part is made far below the gun and looked up there.
-- Only what is worn is made, the rest when it is tried on. False until the body is there.
local worn: Parts.Set = Parts.wear({})
local function ready(x: number, y: number, z: number): boolean
    if #parts == 0 then
        for i, n in Parts.NAMES do
            table.insert(parts, { name = n, model = "", h = nil, asked = -100, at = { x, y, z - 12 - i }, seen = false, look = "" })
        end
    end
    for _, p in parts do
        if p.look ~= last then
            p.look = last
            local name = Parts.model(p.name, worn)
            if name ~= "kv_" .. p.name and not N("STREAMING::IS_MODEL_VALID", "u64->b", vise.mm3_64(name)) then
                name = "kv_" .. p.name
            end
            if name == "kv_body" or name == "kv_stock" then
                name = "kv_shop_" .. p.name -- the shop's light bleaches the sand colour: a stronger coloured copy
            end
            if vise.mm3_64(name) ~= p.model then
                if ok(p.h) then
                    Parts.delete(p.h :: string)
                end
                p.h, p.model, p.asked, p.seen = nil, vise.mm3_64(name), -100, false
            end
        end
        if not worn[p.name] or ok(p.h) then
            continue
        end
        p.h = nil
        if not N("STREAMING::HAS_MODEL_LOADED", "u64->b", p.model) then
            N("STREAMING::REQUEST_MODEL", "u64->", p.model)
        elseif clock - p.asked > 4 then
            p.asked = clock
            N("VISE::_CREATE_OBJECT", "u64,v3,b->i32", p.model, p.at[1], p.at[2], p.at[3], false)
        else
            for _, mission in { true, false } do
                local h = N("OBJECT::GET_CLOSEST_OBJECT_OF_TYPE", "v3,f32,u64,u64,b->h", p.at[1], p.at[2], p.at[3], 3, p.model, 0, mission)
                if ok(h) then
                    p.h, p.seen = h, true
                    N("ENTITY::SET_ENTITY_LOD_DIST", "h,i32->", h, 400) -- kriss_vector.luau knows by this number that the part is not its own
                    N("ENTITY::SET_ENTITY_COLLISION", "h,b,b,b->", h, false, false, false)
                    N("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", h, true)
                    show(p, false)
                    break
                end
            end
        end
    end
    return ok(parts[1].h)
end

-- What the display gun wears, also while the MODIFY page only tries something on.
local function look_at(gun: Gun)
    if clock < next_look then
        return
    end
    next_look = clock + 0.2
    local found = Parts.on_object(gun.h)
    if found then
        Parts.add_colours(on_it[gun.id] or {}, found)
    end
    local s = if found then "object " else "hand " -- the object does not say: take what the gun in the hand wears
    local on, now = Parts.wear(found or Parts.parse(list))
    worn = on
    s ..= now
    if s ~= last then
        last = s
        vise.log("kriss_vector: store gun wears, by " .. s)
    end
end

local function tick()
    look()
    local gun = target
    if gun == nil or gun.pos == nil then
        if #parts > 0 and clock - gone_at > KEEP then
            drop()
        end
        cleared = cleared and clock - gone_at < NEXT_GUN
        return
    end
    local x, y, z = gun.pos[1], gun.pos[2], gun.pos[3]
    look_at(gun)
    if not ready(x, y, z) then
        return
    end
    local rx, ry, rz = N("ENTITY::GET_ENTITY_ROTATION", "h,i32->v3", gun.h, 2)
    for _, p in parts do
        if not ok(p.h) then
            continue
        end
        N("ENTITY::SET_ENTITY_ROTATION", "h,v3,i32,b->", p.h, rx, ry, rz, 2, false)
        local lift, ux, uy, uz = Parts.LIFT[p.name], 0, 0, 0
        if lift then -- along the gun's own up
            local ax, ay, az = N("ENTITY::GET_OFFSET_FROM_ENTITY_IN_WORLD_COORDS", "h,v3->v3", p.h, 0, 0, 0)
            local bx, by, bz = N("ENTITY::GET_OFFSET_FROM_ENTITY_IN_WORLD_COORDS", "h,v3->v3", p.h, 0, 0, lift)
            ux, uy, uz = bx - ax, by - ay, bz - az
        end
        N("ENTITY::_SET_ENTITY_COORDS_NO_OFFSET_DEFERRED", "h,v3,b,b,b,f32->", p.h, x + ux, y + uy, z + uz, false, false, true, -1) -- the store's own call
        if not p.seen then
            N("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", p.h, false) -- the store's own guns are not frozen while shown
        end
        show(p, worn[p.name] == true)
    end
    if N("GRAPHICS::_IS_ANIMPOSTFX_STACKHASH_PLAYING", "u32->b", BLUR) then
        cleared = true
        N("GRAPHICS::_STOP_ANIMPOSTFX_STACKHASH", "u32->", BLUR)
    end
end

local failed = 0
vise.on_tick(function(dt: number)
    clock += math.clamp(dt, 0, 0.1)
    if failed >= 3 or not (#guns > 0 or target or cleared or #parts > 0) or not vise.native.available() then
        return
    end
    local fine, err = pcall(tick)
    if not fine then
        failed += 1
        vise.log("kriss_vector: store preview error: " .. tostring(err))
        if failed >= 3 then
            pcall(unhide)
            pcall(let_go)
            pcall(drop)
        end
    end
end)
vise.on_unload(function()
    if vise.native.available() then
        pcall(unhide)
        pcall(let_go)
        pcall(drop)
    end
end)
