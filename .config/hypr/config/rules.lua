--------------------------------
---- WINDOWS AND WORKSPACES ----
--------------------------------

hl.window_rule({
    name  = "floating-default-size",
    match = { float = true },
    size  = "100% 50%",
})

-- Useful default rules
hl.window_rule({
    name           = "suppress-maximize-events",
    match          = { class = ".*" },
    suppress_event = "maximize",
})

hl.window_rule({
    name = "fix-xwayland-drags",
    match = {
        class      = "^$",
        title      = "^$",
        xwayland   = true,
        float      = true,
        fullscreen = false,
        pin        = false,
    },
    no_focus = true,
})

---------------------
---- LAYER RULES ----
---------------------

-- Disable animations on screenshot overlay layers so slurp's fade-out isn't captured by grim
hl.layer_rule({
    name    = "no-anim-selection",
    match   = { namespace = "^selection$" },
    no_anim = true,
})

hl.layer_rule({
    name    = "no-anim-wayfreeze",
    match   = { namespace = "^wayfreeze$" },
    no_anim = true,
})

------------------
---- XWAYLAND ----
------------------

hl.config({
    xwayland = {
        force_zero_scaling = true,
    },
})
