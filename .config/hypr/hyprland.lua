hl.env("HYPRCURSOR_SIZE", "16")
hl.env("XCURSOR_SIZE", "16")
hl.env("TERMINAL", "ghostty")

-- Display
hl.monitor({
    output = "",
    mode = "preferred",
    position = "auto",
    scale = "auto",
})

-- nwg-displays writes these per machine, outside the checkout.
for _, module in ipairs({ "monitors", "workspaces" }) do
    local path = package.searchpath(module, os.getenv("HOME") .. "/.config/hypr/?.lua")
    if path then
        dofile(path)
    end
end

-- Traditional scrolling and touchpad
hl.config({
    input = {
        kb_layout = "us",
        follow_mouse = 1,
        sensitivity = 0,
        scroll_factor = 0.25,

        touchpad = {
            natural_scroll = true,
            scroll_factor = 0.25,
            tap_to_click = true,
            clickfinger_behavior = true,
            disable_while_typing = true,
        },
    },

    general = {
        gaps_in = 1,
        gaps_out = 0,
        border_size = 0,
        layout = "dwindle",
        resize_on_border = true,
    },

    decoration = {
        rounding = 6,
        active_opacity = 1.0,
        inactive_opacity = 1.0,

        blur = {
            enabled = true,
            size = 4,
            passes = 2,
        },

        shadow = {
            enabled = false,
        },
    },

    animations = {
        enabled = true,
    },

    dwindle = {
        preserve_split = true,
    },

    misc = {
        disable_hyprland_logo = true,
        force_default_wallpaper = 0,
    },
})

hl.curve("windowExit", { type = "bezier", points = { {0.42, 0}, {1, 1} } })
hl.curve("workspaceGlide", { type = "bezier", points = { {0.25, 0.1}, {0.35, 1} } })
hl.animation({ leaf = "windowsIn", enabled = true, speed = 0.7, bezier = "default", style = "popin 98%" })
hl.animation({ leaf = "windowsMove", enabled = true, speed = 1, bezier = "default" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 2, bezier = "workspaceGlide", style = "slidefade 12%" })
hl.animation({ leaf = "layers", enabled = true, speed = 1.5, bezier = "default", style = "fade" })
hl.animation({ leaf = "fadeLayers", enabled = true, speed = 1.5, bezier = "default" })
hl.animation({ leaf = "windowsOut", enabled = true, speed = 1.2, bezier = "windowExit", style = "popin 94%" })
hl.animation({ leaf = "fadeIn", enabled = true, speed = 0.5, bezier = "default" })
hl.animation({ leaf = "fadeOut", enabled = true, speed = 1.2, bezier = "linear" })

require("effects.config")

-- Three-finger swipe changes workspace
hl.gesture({
    fingers = 3,
    direction = "horizontal",
    action = "workspace",
})

-- Startup applications
hl.on("hyprland.start", function()
    hl.exec_cmd("systemctl --user import-environment WAYLAND_DISPLAY XDG_CURRENT_DESKTOP HYPRLAND_INSTANCE_SIGNATURE"
        .. " && systemctl --user start waybar.service mako.service hyprpolkitagent.service hypridle.service hyprsunset.service")
    hl.exec_cmd("blueman-applet")
    hl.exec_cmd("~/.config/waypaper/live.py --restore")
    hl.exec_cmd("umask 077; wl-paste --watch cliphist store")
    hl.exec_cmd("command -v bitwarden-desktop >/dev/null && exec bitwarden-desktop")
end)

-- Explicit show/hide signals avoid toggling visibility again during a fade.
local waybar_visible
local hide_after_ticks = 10 -- 1 second at the hover timer's 100ms interval.
local idle_ticks = hide_after_ticks
local function update_waybar()
    local cursor = hl.get_cursor_pos()
    local monitor = hl.get_monitor_at_cursor()
    if not cursor or not monitor then
        return
    end

    local reveal_height = 2
    local popup_open = false
    for _, layer in ipairs(hl.get_layers({ monitor = monitor.name })) do
        if layer.mapped then
            local name = layer.namespace
            if name:sub(1, 7) == "waybar-" then
                popup_open = true
            elseif waybar_visible and (name == "waybar" or name == "pane-left" or name == "pane-right") then
                reveal_height = math.max(reveal_height, layer.h)
            end
        end
    end
    local hovered = cursor.y >= monitor.y and cursor.y < monitor.y + reveal_height
    if hovered or popup_open then
        idle_ticks = 0
    elseif idle_ticks < hide_after_ticks then
        idle_ticks = idle_ticks + 1
    end

    local visible = idle_ticks < hide_after_ticks
    if visible ~= waybar_visible then
        waybar_visible = visible
        local signal = visible and "USR1" or "USR2"
        hl.exec_cmd("systemctl --user kill --kill-whom=main --signal=" .. signal .. " waybar.service")
    end
end

-- A reload can already have outputs; initial config parsing has no event loop yet.
local function watch_waybar()
    hl.timer(update_waybar, { timeout = 100, type = "repeat" })
end
if #hl.get_monitors() > 0 then
    watch_waybar()
else
    local first_monitor
    first_monitor = hl.on("monitor.added", function()
        first_monitor:remove()
        watch_waybar()
    end)
end

-- Applications
hl.bind("SUPER + Return", hl.dsp.exec_cmd("ghostty +new-window --working-directory=home"))
hl.bind("SUPER + CTRL + Return", hl.dsp.exec_cmd("ghostty --gtk-single-instance=false --config-default-files=false --config-file=\"$HOME/.config/ghostty/arch.ghostty\""))
hl.bind("SUPER + Space", hl.dsp.exec_cmd("fuzzel --config=\"$HOME/.config/fuzzel/apps.ini\""))
hl.bind("SUPER + B", hl.dsp.exec_cmd("brave"))
hl.bind("SUPER + E", hl.dsp.exec_cmd("thunar"))
hl.bind("SUPER + CTRL + W", hl.dsp.exec_cmd("~/.config/waypaper/pick-wallpaper"))
hl.bind("SUPER + CTRL + M", hl.dsp.exec_cmd("ghostty --config-default-files=false --gtk-single-instance=false --class=local.matrixrain --title='Matrix Rain' --confirm-close-surface=false --window-save-state=never --window-decoration=none --background=000000 --palette=0=000000 --palette=2=19db46 --palette=10=79ff87 --font-size=14 -e cmatrix -a"))
hl.bind("SUPER + ALT + M", hl.dsp.exec_cmd("python3 -B ~/.config/waybar/now-playing.py"))
hl.bind("SUPER + CTRL + V", hl.dsp.exec_cmd("~/.config/hypr/clipboard-history"))
hl.bind("SUPER + CTRL + L", hl.dsp.exec_cmd("loginctl lock-session"))
hl.bind("SUPER + CTRL + N", hl.dsp.exec_cmd([[if [ "$(hyprctl hyprsunset identity get)" = true ]; then hyprctl hyprsunset temperature 4000; else hyprctl hyprsunset identity; fi]]))

for _, key in ipairs({ "c", "v" }) do
    hl.bind("ALT + " .. key, function()
        local window = hl.get_active_window()
        if not window then
            return
        end
        local terminal = window.class == "com.mitchellh.ghostty" or window.class == "kitty"
        hl.dispatch(hl.dsp.send_shortcut({
            mods = terminal and "CTRL + SHIFT" or "CTRL",
            key = key,
        }))
    end)
end

hl.window_rule({
    match = { modal = true },
    animation = "popin 88%",
})

hl.window_rule({
    match = { class = "^blueman-manager$" },
    float = true,
    center = true,
    size = "800 480",
    fullscreen_state = "0 0",
    suppress_event = "maximize",
})

hl.window_rule({
    match = { class = "^thunar-quick-look$" },
    float = true,
    center = true,
})

hl.window_rule({
    match = { class = "^waypaper$" },
    float = true,
    center = true,
    size = "1000 660",
    fullscreen_state = "0 0",
    suppress_event = "maximize",
})

hl.window_rule({
    match = { initial_class = "^Bitwarden$", initial_title = "^Bitwarden$", modal = false },
    fullscreen = true,
})

-- Brave gives Bitwarden extension popouts their own app ID.
hl.window_rule({
    match = { initial_class = "^brave-nngceckbapebfimnlniiiahkandclblb-Default$" },
    float = true,
    size = "520 320",
    center = true,
})

hl.window_rule({
    match = { class = "^xdg-desktop-portal-gtk$" },
    animation = "popin 88%",
    float = true,
    center = true,
    size = "monitor_w*0.70 monitor_h*0.72",
    fullscreen_state = "0 0",
    suppress_event = "maximize",
})

-- Blur the glass panes, not their transparent click-away backdrops.
hl.layer_rule({
    match = { namespace = "^(pane-left|pane-right|waybar|waybar-calendar|waybar-device-card|waybar-now-playing|hardware-meter|screenshot-preview|launcher|notifications)$" },
    blur = true,
    ignore_alpha = 0.05,
})

-- Keep window blur exclusive to Ghostty.
hl.window_rule({
    match = { class = "negative:^com\\.mitchellh\\.ghostty$" },
    no_blur = true,
})

-- Keep terminal maximize requests from taking over the tiling layout.
hl.window_rule({
    match = { class = "^com\\.mitchellh\\.ghostty$" },
    suppress_event = "maximize",
})

-- Window management
hl.bind("SUPER + Q", hl.dsp.window.close())
hl.bind("SUPER + V", hl.dsp.window.float({ action = "toggle" }))
hl.bind("SUPER + F", hl.dsp.window.fullscreen({ action = "toggle", mode = "fullscreen" }))
hl.bind("SUPER + M", hl.dsp.window.fullscreen({ action = "toggle", mode = "maximized" }))
hl.bind("SUPER + T", function()
    hl.dispatch(hl.dsp.window.fullscreen_state({ action = "set", internal = 0, client = 0 }))
    hl.dispatch(hl.dsp.window.float({ action = "unset" }))
end)
hl.bind("SUPER + Tab", hl.dsp.window.cycle_next({ next = true }))
hl.bind("SUPER + SHIFT + Tab", hl.dsp.window.cycle_next({ next = false }))

-- Focus or move a window in the same direction.
for _, movement in ipairs({
    { key = "J", direction = "left", x = -30, y = 0 },
    { key = "K", direction = "down", x = 0, y = 30 },
    { key = "L", direction = "up", x = 0, y = -30 },
    { key = "semicolon", direction = "right", x = 30, y = 0 },
}) do
    hl.bind("SUPER + " .. movement.key, hl.dsp.focus({ direction = movement.direction }))
    hl.bind("SUPER + SHIFT + " .. movement.key, function()
        local window = hl.get_active_window()
        if not window then
            return
        end
        if window.floating then
            hl.dispatch(hl.dsp.window.move({
                x = movement.x, y = movement.y, relative = true,
            }))
        else
            hl.dispatch(hl.dsp.window.move({ direction = movement.direction }))
        end
    end, { repeating = true })
end

-- Workspaces
for i = 1, 9 do
    hl.bind("SUPER + " .. i,
        hl.dsp.focus({ workspace = i }))

    hl.bind("SUPER + SHIFT + " .. i,
        hl.dsp.window.move({ workspace = i }))
end

hl.bind("SUPER + H",
    hl.dsp.focus({ workspace = "H" }))
hl.bind("SUPER + SHIFT + H",
    hl.dsp.window.move({ workspace = "H" }))

-- Mouse window dragging
hl.bind("SUPER + mouse:272",
    hl.dsp.window.drag(), { mouse = true })

hl.bind("SUPER + mouse:273",
    hl.dsp.window.resize(), { mouse = true })

-- Let the compositor handle key repeat, independent of keyboard firmware.
local function bind_meter(key, action)
    hl.bind(key, hl.dsp.exec_cmd("~/.config/mako/hardware-meter " .. action), { repeating = true })
end

bind_meter("XF86AudioRaiseVolume", "volume +2")
bind_meter("XF86AudioLowerVolume", "volume -2")
bind_meter("SUPER + XF86AudioRaiseVolume", "brightness +2")
bind_meter("SUPER + XF86AudioLowerVolume", "brightness -2")
bind_meter("XF86MonBrightnessUp", "brightness +2")
bind_meter("XF86MonBrightnessDown", "brightness -2")

hl.bind("XF86AudioMute",
    hl.dsp.exec_cmd("~/.config/mako/hardware-meter volume mute"))

hl.bind("XF86AudioMicMute",
    hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"))

-- Screenshot
hl.bind("Print",
    hl.dsp.exec_cmd("~/.config/hypr/screenshot-preview/capture"))

