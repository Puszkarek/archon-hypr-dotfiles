# Installation

Run the automated installation script:

```bash
cd automation
./installation.sh
```

This script will:
- Install yay (AUR helper) if not already installed
- Install all pacman dependencies (fish, rsync, fastfetch, yazi, rofi, kitty, waybar, dunst, cava, cliphist, plymouth, etc.)
- Install Rust toolchain (rustup from pacman, stable as default)
- Install AUR applications (zen-browser, slack, devin, antigravity-ide, tidal-hifi, xwayland-satellite)
- Install Oh-My-Fish framework
- Install Zed editor (via the official install script)

## Manual Setup

After running the installation script, follow the setup instructions in [setup.md](setup.md) to configure your system.
