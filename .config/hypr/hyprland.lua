-- Hyprland Lua configuration
-- Wiki: https://wiki.hypr.land/configuring/

------------------
---- PROGRAMS ----
------------------

local programs = {
    browser     = "zen-browser",
    terminal    = "kitty",
    fileManager = "dolphin",
    menu        = "rofi -show drun",
    run         = "rofi -show run",
    window      = "rofi -show window",
}

------------------
---- MONITORS ----
------------------

-- See all monitors with `hyprctl monitors all`
hl.monitor({
    output   = "",
    mode     = "preferred",
    position = "auto",
    scale    = "auto",
})

-- Example specific monitor:
-- hl.monitor({
--     output   = "HDMI-A-1",
--     mode     = "2560x1080@120",
--     position = "auto",
--     scale    = "auto",
-- })

-------------------------------
---- ENVIRONMENT VARIABLES ----
-------------------------------

hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")
hl.env("XDG_CURRENT_DESKTOP", "Hyprland")

-------------------
---- AUTOSTART ----
-------------------

hl.on("hyprland.start", function()
    hl.exec_cmd("waybar")
    hl.exec_cmd(programs.browser)
    hl.exec_cmd("~/.config/hypr/switch-bg.sh") -- last picked background, see plymouth/wallpaper.sh
    hl.exec_cmd("hypridle")
end)

-----------------
---- MODULES ----
-----------------

require("config.style")
require("config.input")
require("config.keybinds")(programs)
require("config.rules")
