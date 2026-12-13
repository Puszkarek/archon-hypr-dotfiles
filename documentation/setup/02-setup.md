# Setup

## Moving Files

1. Copy `config` folder to `~/.config`

   ```
   cp -r .config/* ~/.config
   ```

1. Copy fonts to `~/.fonts`
   ```
   sudo cp -r fonts/.fonts/* /usr/share/fonts/ && cp -R fonts/fontconfig/* ~/.config/fontconfig/
   ```
1. Copy `zen-browser` files
   ```
   cp -r zen-browser/* ~/.zen/${PROFILE}/chrome/
   ```
1. Copy `icons` folder to `~/.icons`
   ```
   sudo cp -r .icons/* /usr/share/icons/
   ```
1. Copy `sddm` theme

   ```
   sudo cp -r sddm/* /usr/share/sddm/themes/
   ```

   - Run the following commands to create the config directory and set the theme:

   ```bash
   sudo mkdir -p /etc/sddm.conf.d
   printf "[Theme]\nCurrent=nyxtralis\n" | sudo tee /etc/sddm.conf.d/nyxtralis.conf
   ```

   - (Optional) If you want to enable autologin, run this command as well:

   ```bash
   printf "\n[Autologin]\nUser=$USER\nSession=hyprland.desktop\n" | sudo tee -a /etc/sddm.conf.d/nyxtralis.conf
   ```

   - Don't forget to enable the SDDM service so it runs on boot:

   ```bash
   sudo systemctl enable sddm
   ```

## Plymouth Boot Animation

Run the script to install Plymouth with the red theme and turn off the Arch splash:

```bash
./automation/plymouth.sh
```

- For the green theme, pass its name:

```bash
./automation/plymouth.sh sunburst-rainterm-matrix
```

The script will:

- Install `plymouth` and copy the themes from `plymouth/` to `/usr/share/plymouth/themes/`
- Add the `plymouth` hook after `udev` in `/etc/mkinitcpio.conf`
- Remove `--splash` from `/etc/mkinitcpio.d/*.preset`
- Add `quiet splash` to `/etc/kernel/cmdline`
- Copy the current boot image to `arch-linux-pre-plymouth.efi`, which shows up in the boot menu as a fallback
- Rebuild the boot image with `mkinitcpio -P`

The files it changes are backed up with a `.bak` suffix.

To change the animation, edit `plymouth/generate.py` and run it again, see the notes at the top of the file.

### Animated Wallpaper

The loop of the green theme is also the Hyprland wallpaper, on the `--secondary-background` color of the design system instead of black. It plays with `mpvpaper` at login, starting with the last one picked, and there are three versions:

- `SUPER + F1`: glyph rain, no box
- `SUPER + F2`: Laika's heart monitor from Sputnik 2, with Soviet slogans in the glyph rain
- `SUPER + F3`: glyph rain and a scrolling log

After changing the animation, build the videos again:

```bash
./plymouth/wallpaper.sh
```

Each video holds one loop. `switch-bg.sh` has mpv keep it in memory and repeat it, so there's no pause when it starts over, and scales it to the screen, so the videos work on any monitor.

It saves `1.mp4` to `3.mp4` in `.config/hypr/backgrounds/`, copy them to `~/.config/hypr/backgrounds/` or run `./automation/setup.sh` again.

## Utility Folders

Create the workspace directory structure:

```bash
mkdir -p ~/grimoire/desires
mkdir -p ~/grimoire/pacts
mkdir -p ~/grimoire/coven
mkdir -p ~/grimoire/appendices
mkdir -p ~/grimoire/revelations
mkdir -p ~/incantations
```
