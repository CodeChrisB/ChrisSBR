local T = require("vise_test")
-- fake_out_buf counts argument slots from 1, and a handle or v3 takes two: the first buf after a handle is slot 3.
-- Fake game: ped = 1, stock weapon object = 2, props = 3 (one handle serves all eight).
local HASH = vise.joaat("weaponspec_smg_compact_default")
local ATTACH = "ENTITY::ATTACH_ENTITY_TO_ENTITY"
local SIG = "h,h,i32,v3,v3,b,b,b,b,i32"
local function game()
    T.fake("ENTITY::IS_ENTITY_ATTACHED", "b", true) -- in a hand: not for the store preview, which runs here too
    T.fake("VISE::_TEXT_SET", "i32", 1)
    T.fake("PLAYER::PLAYER_PED_ID", "h", 1)
    T.fake("ENTITY::DOES_ENTITY_EXIST", "b", true)
    T.fake("ENTITY::IS_ENTITY_VISIBLE", "b", true)
    T.fake("ENTITY::GET_ENTITY_ALPHA", "i32", 255)
    T.fake("STREAMING::IS_MODEL_VALID", "b", true)
    T.fake("STREAMING::HAS_MODEL_LOADED", "b", true)
    T.fake("OBJECT::GET_CLOSEST_OBJECT_OF_TYPE", "h", 3)
    T.fake("WEAPON::GET_CURRENT_PED_WEAPON", "b", true)
    T.fake_out_buf("WEAPON::GET_CURRENT_PED_WEAPON", 3, "u32", HASH)
    T.fake("WEAPON::GET_CURRENT_PED_WEAPON_ENTITY_INDEX", "h", 2)
    T.fake("WEAPON::_GET_CURRENT_PED_WEAPON_GUID", "b", true)
    T.fake("WEAPON::GET_AMMO_IN_CLIP_BY_INVENTORY_UID", "b", true)
    T.fake_out_buf("WEAPON::GET_AMMO_IN_CLIP_BY_INVENTORY_UID", 3, "i32", 30)
    T.fake("PED::GET_PED_BONE_INDEX", "i32", 5)
    T.fake("ENTITY::GET_OFFSET_FROM_ENTITY_GIVEN_WORLD_COORDS", "v3", 0.3, 0, 0)
end
local function pins(): any return T.calls(ATTACH, SIG) end
local function low(): number
    local z = 0
    for _, c in pins() do z = math.min(z, c[4].z) end
    return z
end

T.test("the MP5 gets the name and wears all eight parts, stock model hidden", function()
    game()
    T.wait(5000)
    T.logged("the MP5 0x9B877501 is the Vector now")
    T.assert_not_called("VISE::_ITEM_OWN_KIT") -- the MP5 kit gives magazine size and ammo: without it both are 0
    T.equal(T.log_count("error"), 0)
    T.equal(#pins(), 8)
    for _, c in pins() do
        T.equal(c[1], 3)
        T.equal(c[2], 2)
        T.near(c[4].x, 0)
    end
    -- transparent only: hiding it with SET_ENTITY_VISIBLE hides the attached parts too (seen live)
    local v = T.calls("ENTITY::SET_ENTITY_ALPHA", "h,i32,b")
    T.equal(v[#v][1], 2)
    T.equal(v[#v][2], 0)
    for _, c in T.calls("ENTITY::SET_ENTITY_VISIBLE", "h,b") do T.equal(c[2], true) end
end)

T.test("front hand: reaches under the barrel, lets go while reloading", function()
    T.reset(); game()
    T.fake("ENTITY::GET_OFFSET_FROM_ENTITY_GIVEN_WORLD_COORDS", "v3", 0.16, 0, -0.02)
    T.wait(1000)
    local c = T.calls("PED::SET_IK_TARGET", "h,i32,h,i32,v3,i32,i32,i32")
    T.truthy(#c > 10, #c)
    T.equal(c[#c][2], 3)
    T.truthy(c[#c][5].x > 0.262 and c[#c][5].x <= 0.343, c[#c][5].x)
    T.reset(); game()
    T.fake("PED::IS_PED_RELOADING", "b", true)
    T.fake("ENTITY::GET_OFFSET_FROM_ENTITY_GIVEN_WORLD_COORDS", "v3", 0.16, 0, -0.02)
    T.wait(500)
    T.assert_not_called("PED::SET_IK_TARGET")
    T.fake("PED::IS_PED_RELOADING", "b", false)
    T.wait(1500)
end)

T.test("a shot kicks the bolt and it comes back", function()
    T.reset(); game()
    T.wait(200)
    T.reset(); game()
    T.fake_out_buf("WEAPON::GET_AMMO_IN_CLIP_BY_INVENTORY_UID", 3, "i32", 29)
    T.wait(400)
    local x = 0
    for _, c in pins() do x = math.min(x, c[4].x) end
    T.near(x, -0.045, 0.001)
    T.near(pins()[#pins()][4].x, 0, 0.001)
end)

T.test("reload: the magazine leaves with the hand and is seated when it returns", function()
    T.reset(); game()
    T.fake_out_buf("WEAPON::GET_AMMO_IN_CLIP_BY_INVENTORY_UID", 3, "i32", 0)
    T.wait(300)
    T.fake("PED::IS_PED_RELOADING", "b", true)
    T.fake("ENTITY::GET_OFFSET_FROM_ENTITY_GIVEN_WORLD_COORDS", "v3", 0.112, 0, -0.165) -- grabs it
    T.wait(200)
    T.fake("ENTITY::GET_OFFSET_FROM_ENTITY_GIVEN_WORLD_COORDS", "v3", 0.0, 0.1, -0.45) -- away
    T.wait(200)
    T.near(low(), -0.285, 0.002)
    T.reset(); game()
    T.fake("PED::IS_PED_RELOADING", "b", true)
    T.fake("ENTITY::GET_OFFSET_FROM_ENTITY_GIVEN_WORLD_COORDS", "v3", 0.112, 0, -0.165) -- back in, then the handle
    T.wait(500)
    local x = 0
    for _, c in pins() do x = math.min(x, c[4].x) end
    T.near(x, -0.05, 0.004)
    T.fake("PED::IS_PED_RELOADING", "b", false)
    T.wait(600)
    T.reset(); game()
    T.wait(300)
    T.near(low(), 0, 0.002)
    T.equal(T.log_count("error"), 0)
end)

T.test("reload where the hand never comes near still moves the magazine", function()
    T.reset(); game()
    T.fake("PED::IS_PED_RELOADING", "b", true)
    T.wait(1500)
    T.truthy(low() < -0.15, low())
    T.fake("PED::IS_PED_RELOADING", "b", false)
    T.wait(500)
end)

T.test("gun object gone: parts are deleted, and hot reload gives the stock model back", function()
    T.reset(); game()
    T.wait(200)
    T.reload("kriss_vector")
    T.wait(100)
    T.equal(T.call_count("OBJECT::DELETE_OBJECT"), 8)
    T.equal(T.call_count("ENTITY::SET_ENTITY_AS_MISSION_ENTITY"), 8) -- without it the delete can do nothing
    T.equal(T.log_count("error"), 0)
end)

T.test("not handed over by itself, and nothing is removed unasked", function()
    T.reset(); game()
    T.fake("WEAPON::HAS_PED_GOT_WEAPON", "b", false)
    T.wait(12000)
    T.assert_not_called("VISE::_GIVE_ITEM_TO_PED")
    T.assert_not_called("WEAPON::_REMOVE_WEAPON_FROM_PED_BY_GUID")
end)

T.test("on the back and never held yet: wears the parts too", function()
    T.reset()
    T.reload("kriss_vector")
    game()
    T.fake_seq("WEAPON::GET_CURRENT_PED_WEAPON", "b", { false, true }) -- not in the hand, but at the next point asked for: the back
    T.wait(5000)
    T.logged("at point 9")
    T.equal(#pins(), 8)
end)

T.test("parts of the store preview are left alone", function()
    T.reset()
    T.reload("kriss_vector")
    game()
    T.fake("ENTITY::GET_ENTITY_LOD_DIST", "i32", 400)
    T.wait(5000)
    T.logged("worn by model")
    T.equal(#pins(), 0)
end)

-- The test tool gives a 64-bit model id back as a rounded number.
local function made(name: string): boolean
    local h = vise.mm3_64("kv_" .. name)
    local id = tonumber(string.sub(h, 3, 10), 16) :: number * 4294967296 + (tonumber(string.sub(h, 11, 18), 16) :: number)
    for _, c in T.calls("VISE::_CREATE_OBJECT", "u64,v3,b") do
        if math.abs(c[1] / id - 1) < 1e-13 then return true end
    end
    return false
end

local function fit(part: number, only_bought: boolean?)
    local b: { number } = table.create(256, 0)
    for i = 0, 3 do b[0x11 + i] = bit32.extract(part, i * 8, 8) end
    b[0x29] = if only_bought then 0 else 1
    T.fake("INVENTORY::INVENTORY_GET_INVENTORY_ITEM", "b", true)
    local n: { number } = table.create(256, 0)
    n[0x39] = 1
    T.fake_out_buf("INVENTORY::INVENTORY_GET_INVENTORY_ITEM", 3, "bytes", n)
    T.fake("INVENTORY::_INVENTORY_GET_INVENTORY_ITEM_CHILD", "b", true)
    T.fake_out_buf("INVENTORY::_INVENTORY_GET_INVENTORY_ITEM_CHILD", 4, "bytes", b)
end

T.test("every look: one part per group, iron sights fold under another sight", function()
    local P = require("kriss_vector_parts")
    local on, list = P.wear({ acog = true, stocku = true, magsm = true, gripa = true, laserf = true, triggerc = true })
    T.equal(list, "magsm,stocku,acog,triggerc,gripa,laserf")
    T.truthy(on.fold and on.body and not on.sight and not on.stock and not on.supp)
    on, list = P.wear({})
    T.equal(list, "mag,stock,sight,trigger")
    T.truthy(not on.fold)
    T.equal(#P.NAMES, 32)
end)

T.test("what the store fitted is shown, and goes again when it is taken off", function()
    T.reset(); game()
    T.wait(1000)
    T.truthy(not made("supp") and not made("magmed"), "nothing fitted yet")
    T.clear_events()
    fit(0xE08CC7D5)
    T.wait(3000)
    T.truthy(made("supp"), "suppressor")
    T.equal(T.events("kriss_vector:parts")[1].payload, "mag,stock,sight,trigger,supp")
    fit(0xF111BDC7)
    T.wait(3000)
    T.truthy(made("magmed"), "40 round magazine")
    T.equal(T.events("kriss_vector:parts")[2].payload, "magmed,stock,sight,trigger")
    T.fake("INVENTORY::INVENTORY_GET_INVENTORY_ITEM", "b", false) -- not readable for a moment: nothing changes
    T.wait(1500)
    T.equal(#T.events("kriss_vector:parts"), 2)
    fit(0xFA3C2134)
    T.wait(1500)
    T.equal(T.events("kriss_vector:parts")[3].payload, "mag,stock,sight,trigger")
    fit(0xE08CC7D5, true)
    T.wait(1500)
    T.equal(#T.events("kriss_vector:parts"), 3, "bought but not fitted is not shown")
    T.equal(T.log_count("error"), 0)
end)

T.test("suppressor: aim + D-pad left takes it off the gun, the same puts it back", function()
    local ON, ADD, REMOVE = "WEAPON::_IS_WEAPON_MOD_ON_WEAPON_OBJECT", "WEAPON::_ADD_WEAPON_OBJECT_COMPONENTS", "WEAPON::_REMOVE_WEAPON_OBJECT_COMPONENT"
    T.reset(); game()
    T.wait(600)
    T.fake(ON, "b", true)
    T.pad_press("DPAD_LEFT") -- not aiming: nothing
    T.wait(300)
    T.assert_not_called(REMOVE)
    T.pad_hold("LT")
    T.pad_press("DPAD_LEFT")
    T.wait(50)
    T.logged("suppressor off")
    T.equal(T.calls(REMOVE, "h,u32")[1][2], 0xEE1562E6)
    T.assert_not_called(ADD)
    T.fake(ON, "b", false)
    T.pad_press("DPAD_LEFT")
    T.wait(50)
    T.logged("suppressor on")
    T.equal(T.call_count(ADD), 1)
    T.pad_release("LT")
    T.equal(T.log_count("error"), 0)
end)

T.test("front hand on a foregrip: the palm goes beside it, not into it", function()
    T.reset()
    T.reload("kriss_vector")
    game()
    fit(0x16C7752B)
    T.fake("ENTITY::GET_OFFSET_FROM_ENTITY_GIVEN_WORLD_COORDS", "v3", 0.19, 0.04, -0.02)
    T.wait(5000)
    local c = T.calls("PED::SET_IK_TARGET", "h,i32,h,i32,v3,i32,i32,i32")
    T.near(c[1][5].x, 0.262, 0.001)
    T.near(c[1][5].y, 0.026, 0.001)
    local up = 0
    for _, p in pins() do up = math.max(up, p[4].z) end
    T.near(up, 0.009, 0.0001) -- the grip touches the body
end)

T.test("colours: the store's ids, one per area, next to the fitted parts", function()
    local P = require("kriss_vector_parts")
    T.equal(P.name(0x00C68EDE), "stock:dune_beige") -- seen in the game: 9D70DBEB 00C68EDE Dune
    local on, list = P.wear({ stocku = true, ["body:teal_blue"] = true, ["stock:brick_red"] = true })
    T.equal(list, "mag,stocku,sight,trigger,body:teal_blue,stock:brick_red")
    T.equal(P.model("body", on), "kv_body_teal_blue")
    T.equal(P.model("stocku", on), "kv_stocku_brick_red")
    T.equal(P.model("mag", on), "kv_mag")
    T.reset(); game()
    fit(vise.joaat("weapondeco_material_syntheticprimary_tint_wpn_teal_blue"))
    T.wait(3000)
    T.truthy(made("body_teal_blue"), "painted body made")
    fit(0xFA3C2134)
    T.wait(3000)
    T.equal(T.log_count("error"), 0)
end)

T.test("two Vectors: the one with attachments is chosen, not the bare one that is carried", function()
    local P = require("kriss_vector_parts")
    local bare = { id = buffer.create(1), carried = true, fitted = { mag = true, stock = true, trigger = true } }
    local mine = { id = buffer.create(1), carried = false, fitted = { magmed = true, stocku = true, supp = true } }
    local a, b = P.choose({ bare, mine })
    T.truthy(a == mine and b == bare)
    mine.carried, bare.carried = true, false
    a, b = P.choose({ bare, mine })
    T.truthy(a == mine and b == mine)
    a, b = P.choose({})
    T.truthy(a == nil and b == nil)
end)

local EQUIP, GIVE = "INVENTORY::_INVENTORY_EQUIP_ITEM_WITH_GUID", "VISE::_GIVE_ITEM_TO_PED"
local function always()
    T.reset()
    T.storage_seed("kriss_vector", { always = "1" })
    T.reload("kriss_vector")
    game()
    T.fake("WEAPON::HAS_PED_GOT_WEAPON", "b", false)
end
local function owns(carried: boolean) -- one Vector, found again under every inventory root, as in the game
    always()
    local item: { number } = table.create(256, 0)
    for i = 0, 3 do item[0x11 + i] = bit32.extract(HASH, i * 8, 8) end
    item[0x29] = if carried then 1 else 0
    local rack: { number } = table.create(256, 0)
    rack[0x39] = 1
    T.fake("INVENTORY::_INVENTORY_FIND_GUID_AT_SLOT", "b", true)
    T.fake("INVENTORY::_INVENTORY_GET_ITEM_QUANTITY_IN_PATHSET", "i32", 1)
    T.fake("INVENTORY::INVENTORY_GET_INVENTORY_ITEM", "b", true)
    T.fake_out_buf("INVENTORY::INVENTORY_GET_INVENTORY_ITEM", 3, "bytes", rack)
    T.fake("INVENTORY::_INVENTORY_GET_INVENTORY_ITEM_CHILD", "b", true)
    T.fake_out_buf("INVENTORY::_INVENTORY_GET_INVENTORY_ITEM_CHILD", 4, "bytes", item)
end
T.test("owned but not carried (after loading): the own one is put on, no new one is made", function()
    owns(false)
    T.wait(6000)
    T.truthy(T.call_count(EQUIP) >= 1, "equip")
    T.equal(T.calls(EQUIP, "i32,buf,b,u32")[1][3], true)
    T.assert_not_called(GIVE)
    T.equal(T.log_count("error"), 0)
end)
T.test("the carried one found twice is still one gun: it is not swapped for itself", function()
    owns(true)
    T.wait(8000)
    T.logged("owned: CARRIED")
    T.assert_not_called(EQUIP)
    T.assert_not_called(GIVE)
end)
T.test("character switch: the guns are searched again, not taken from the other one", function()
    owns(true)
    T.wait(8000)
    local before = T.call_count("INVENTORY::_INVENTORY_FIND_GUID_AT_SLOT")
    T.wait(4000)
    T.equal(T.call_count("INVENTORY::_INVENTORY_FIND_GUID_AT_SLOT"), before)
    T.fake("PLAYER::PLAYER_PED_ID", "h", 9)
    T.wait(8000)
    T.truthy(T.call_count("INVENTORY::_INVENTORY_FIND_GUID_AT_SLOT") > before, "searched again")
end)
T.test("none owned: a new one is handed over, but not while the save may still be loading", function()
    always()
    T.wait(12000)
    T.assert_not_called(GIVE)
    T.wait(14000)
    T.equal(T.call_count(GIVE), 1)
    T.assert_not_called(EQUIP)
end)
T.test("owned but not readable: nothing is handed over, the gun itself goes on working", function()
    always()
    T.fake("INVENTORY::_INVENTORY_GET_ITEM_QUANTITY_IN_PATHSET", "i32", 1)
    T.wait(26000)
    T.logged("none found")
    T.assert_not_called(GIVE)
    T.equal(#pins(), 8)
end)
