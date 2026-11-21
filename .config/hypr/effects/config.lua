local shaders = {
    Moonlight = "moonlight.frag",
    Ink = "ink.frag",
    Matte = "matte.frag",
    Cinema = "cinema.frag",
    Phosphor = "phosphor.frag",
    Rose = "rose.frag",
}
local function apply(name)
    local shader = shaders[name]
    if not shader and name ~= "Normal" and name ~= "Focus" then return end
    hl.config({ decoration = {
        screen_shader = shader and (os.getenv("HOME") .. "/.config/hypr/effects/" .. shader) or "",
        dim_inactive = name == "Focus",
        dim_strength = name == "Focus" and 0.20 or nil,
    } })
end

local state_dir = os.getenv("XDG_STATE_HOME") or os.getenv("HOME") .. "/.local/state"
local saved = io.open(state_dir .. "/hypr/screen-effect", "r")
if saved then
    apply(saved:read("l"))
    saved:close()
end

-- Restore live settings rather than assuming they still match the saved preset.
local before
function preview_screen_effect(name, first)
    if not name then
        if before then hl.config({ decoration = before }) end
        before = nil
        return
    end
    if first or not before then
        before = {
            screen_shader = hl.get_config("decoration.screen_shader"),
            dim_inactive = hl.get_config("decoration.dim_inactive"),
            dim_strength = hl.get_config("decoration.dim_strength"),
        }
    end
    apply(name)
end

hl.bind("SUPER + CTRL + P", hl.dsp.exec_cmd("~/.config/hypr/effects/pick-effect"))
