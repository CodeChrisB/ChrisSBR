--!strict
-- Which of our parts shows what the game has fitted. Shared by kriss_vector.luau (hand, back) and kriss_vector_preview.luau (store).
local M = {}
M.SUPPRESSORS = { 0xE08CC7D5, 0xEE1562E6 }
local FITS: { [number]: string } = {
    [0xAAAA9AF9] = "magsm", [0xFA3C2134] = "mag", [0xF111BDC7] = "magmed", -- 15, 30, 40 rounds
    [0xB1907884] = "stock", [0xBB150CD0] = "stockl", [0xA093831E] = "stocku", -- standard, light, heavy
    [0x43ADD3E3] = "rmr", [0xE67F1983] = "aim", [0xE50A1916] = "rmrf", [0xF434376A] = "aimf", -- micro: Stiff Tip, Flexor, Brighthour, Convert
    [0x7DCDE75B] = "barska", [0x5ED6296C] = "acog", [0x7579A82D] = "eo", [0x6372841F] = "eof", -- red dot: Stiff Tip, Flexor; holo: Convert, Brighthour
    [0x899B9E02] = "trigger", [0x1D930FCF] = "triggerc",
    [0xE08CC7D5] = "supp", [0xEE1562E6] = "suppl", -- Aftermath, Deever Tech
    [0x6A8AF0CD] = "gripa", [0x16C7752B] = "gript", [0xF3A382F8] = "grip", [0xDEC7852C] = "gripf", -- compact: Treadbound, Alpha; tactical: Treadbound, Aftermath
    [0xD28899AB] = "laser", [0x9C85ADA2] = "laserf", -- Brighthour, Aftermath
    [0x44EC8F8D] = "rail", [0xFF378D1E] = "pgrip", -- tactical handguard and pistol grip; the standard ones are the body as it is
}
-- The store's colours: "synthetic primary" is the body, "synthetic secondary" the stock. A colour counts as a fitted part named
-- "body:teal_blue"; the part is then the prop kv_body_teal_blue. Same list in tools/build_assets.py.
M.COLOURS = { "aluminum_gray", "antique_yellow", "battleship_gray", "brick_red", "cobalt_blue", "coyote_beige", "dark_bronze_brown", "dirt_brown",
    "dune_beige", "engine_gray", "foliage_green", "galaxy_blue", "glacier_blue", "gull_gray", "iron_gray", "lake_blue", "light_bronze_brown",
    "military_green", "panther_black", "plum_purple", "ranger_green", "raspberry_pink", "red_fox_orange", "sapphire_blue", "shark_gray",
    "sierra_brown", "stealth_black", "sunset_orange", "teal_blue", "titanium_gray", "tungsten_gray", "wasabi_green", "woodland_green" }
local AREAS = { { "body", "primary" }, { "stock", "secondary" } }
for _, a in AREAS do
    for _, c in M.COLOURS do
        for _, alt in { "", "_alt" } do
            FITS[vise.joaat("weapondeco_material_synthetic" .. a[2] .. "_tint_wpn_" .. c .. alt)] = a[1] .. ":" .. c
        end
    end
end
-- One part of each group at a time; the first four groups are never empty and start with what is there without a fitted part.
M.GROUPS = {
    { "mag", "magmed", "magsm" }, { "stock", "stockl", "stocku" }, { "sight", "rmr", "aim", "rmrf", "aimf", "barska", "acog", "eo", "eof" },
    { "trigger", "triggerc" }, { "supp", "suppl" }, { "grip", "gript", "gripf", "gripa" }, { "laser", "laserf" }, { "rail" }, { "pgrip" },
}
-- Metres up: the foregrip models end 6 to 8 mm under the body (its underside is at z 0.010 to 0.012), so they hung in the air.
M.LIFT = { grip = 0.009, gript = 0.009, gripf = 0.009, gripa = 0.009 } :: { [string]: number }
M.ALWAYS = { "body", "handle", "bolt", "barrel" }
M.NAMES = table.clone(M.ALWAYS) -- every part
for _, g in M.GROUPS do
    for _, n in g do
        table.insert(M.NAMES, n)
    end
end
table.insert(M.NAMES, "fold") -- the iron sights laid flat, under any other sight

export type Set = { [string]: boolean }
function M.name(item: number): string?
    return FITS[item]
end
-- Asks a weapon object; nil = it does not say (every MP5 has at least a magazine)
function M.on_object(gun: string): Set?
    local found: Set, any = {}, false
    for item, name in FITS do
        if vise.native.call("WEAPON::_IS_WEAPON_MOD_ON_WEAPON_OBJECT", "h,u32->b", gun, item) then
            found[name], any = true, true
        end
    end
    return if any then found else nil
end
-- fitted parts -> the parts to show, and the changing ones of them as a text for storage, log and event
function M.wear(found: Set): (Set, string)
    local on: Set, list: { string } = {}, {}
    for _, n in M.ALWAYS do
        on[n] = true
    end
    for i, g in M.GROUPS do
        local pick: string? = if i <= 4 then g[1] else nil
        for _, n in g do
            if found[n] then
                pick = n
                break
            end
        end
        if pick then
            on[pick] = true
            table.insert(list, pick)
        end
    end
    for _, a in AREAS do
        for _, c in M.COLOURS do
            local n = a[1] .. ":" .. c
            if found[n] then
                on[n] = true
                table.insert(list, n)
                break
            end
        end
    end
    on.fold = not on.sight
    return on, table.concat(list, ",")
end
-- Of the Vectors owned: the one worth carrying (most extra parts, among equals the one carried already) and the carried one.
export type Own = { id: buffer, carried: boolean, fitted: Set }
function M.choose(guns: { Own }): (Own?, Own?)
    local best: Own?, carried: Own?, most = nil, nil, -1
    for _, g in guns do
        local score = if g.carried then 0.5 else 0
        for n in g.fitted do
            score += if n == "mag" or n == "stock" or n == "trigger" then 0 else 1
        end
        if score > most then
            best, most = g, score
        end
        if g.carried then
            carried = g
        end
    end
    return best, carried
end
-- DELETE_OBJECT does nothing, without an error, on an object that no script owns, and props lose their owner now and then
-- (seen live: the 40 round magazine stayed on the gun under the 15 round one). So it is claimed first.
function M.delete(h: string)
    vise.native.call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", h, true, true)
    vise.native.call("OBJECT::DELETE_OBJECT", "buf->", buffer.fromstring(h))
end
-- The prop for a part in its colour.
function M.model(name: string, on: Set): string
    local area = if name == "body" then "body:" elseif string.sub(name, 1, 5) == "stock" then "stock:" else nil
    for _, c in M.COLOURS do
        if area and on[area .. c] then
            return "kv_" .. name .. "_" .. c
        end
    end
    return "kv_" .. name
end
function M.add_colours(from: Set, to: Set)
    for n in from do
        if string.find(n, ":", 1, true) then
            to[n] = true
        end
    end
end
function M.parse(list: string): Set
    local found: Set = {}
    for _, n in string.split(list, ",") do
        found[n] = true
    end
    return found
end
return M
