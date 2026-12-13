#!/bin/bash
# Install the Plymouth boot animation and turn off the Arch splash.
#
# Usage: ./plymouth.sh [theme]
#   theme: sunburst-rainterm (default, red) or sunburst-rainterm-matrix (green)

# Exit on any error
set -e

# Get the repo root (parent of automation/)
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
THEME="${1:-sunburst-rainterm}"
UKI=/boot/EFI/Linux/arch-linux.efi

if [ ! -d "$REPO_ROOT/plymouth/$THEME" ]; then
    echo "Theme not found: $REPO_ROOT/plymouth/$THEME"
    exit 1
fi

echo "=== Installing plymouth ==="
sudo pacman -S --needed --noconfirm plymouth

echo "=== Copying plymouth themes ==="
sudo cp -r "$REPO_ROOT"/plymouth/sunburst-rainterm* /usr/share/plymouth/themes/
sudo plymouth-set-default-theme "$THEME"

echo "=== Adding the plymouth hook ==="
if ! grep -qE '^HOOKS=.*\bplymouth\b' /etc/mkinitcpio.conf; then
    sudo cp /etc/mkinitcpio.conf /etc/mkinitcpio.conf.bak
    # right after udev (or systemd), as the Arch wiki asks
    sudo sed -i -E '/^HOOKS=/ s/\b(udev|systemd)\b/& plymouth/' /etc/mkinitcpio.conf
fi
grep '^HOOKS=' /etc/mkinitcpio.conf

echo "=== Loading the NVIDIA driver early ==="
# when the screen is on the NVIDIA card, plymouth has nothing to draw on at
# boot until the driver loads, so it goes in the initramfs (Arch wiki early KMS)
if modinfo nvidia_drm &>/dev/null; then
    [ -f /etc/mkinitcpio.conf.bak ] || sudo cp /etc/mkinitcpio.conf /etc/mkinitcpio.conf.bak
    for module in nvidia nvidia_modeset nvidia_uvm nvidia_drm; do
        grep -qE "^MODULES=.*\b$module\b" /etc/mkinitcpio.conf \
            || sudo sed -i -E "/^MODULES=/ s/\)/ $module)/; /^MODULES=/ s/\( /(/" /etc/mkinitcpio.conf
    done
    # the kms hook pulls in nouveau, which fights with nvidia
    sudo sed -i -E '/^HOOKS=/ s/ kms\b//' /etc/mkinitcpio.conf
    grep -E '^(MODULES|HOOKS)=' /etc/mkinitcpio.conf
else
    echo "No NVIDIA driver, skipping"
fi

echo "=== Waiting for the Intel GPU and keeping the animation up for its minimum time ==="
sudo install -Dm755 "$REPO_ROOT"/plymouth/plymouth-min-time /usr/local/bin/plymouth-min-time
sudo install -Dm755 "$REPO_ROOT"/plymouth/wait-for-intel-gpu /usr/local/bin/wait-for-intel-gpu
sudo install -Dm644 "$REPO_ROOT"/plymouth/systemd/plymouth-quit-min-time.conf \
    /etc/systemd/system/plymouth-quit.service.d/min-time.conf
sudo install -Dm644 "$REPO_ROOT"/plymouth/systemd/plymouth-shutdown-min-time.service \
    /etc/systemd/system/plymouth-shutdown-min-time.service
sudo systemctl daemon-reload
sudo systemctl enable plymouth-shutdown-min-time.service

echo "=== Removing the Arch splash ==="
for preset in /etc/mkinitcpio.d/*.preset; do
    if grep -q -- '--splash' "$preset"; then
        sudo cp "$preset" "$preset.bak"
        sudo sed -i -E 's/--splash +[^ "]+ ?//' "$preset"
    fi
done

echo "=== Adding quiet splash to the kernel cmdline ==="
if [ -f /etc/kernel/cmdline ]; then
    for param in quiet splash; do
        grep -qw "$param" /etc/kernel/cmdline || sudo sed -i "s/\$/ $param/" /etc/kernel/cmdline
    done
    cat /etc/kernel/cmdline
else
    echo "No /etc/kernel/cmdline, add 'quiet splash' to your kernel parameters by hand"
fi

echo "=== Keeping a backup boot entry ==="
# systemd-boot lists every .efi in /boot/EFI/Linux, so this copy shows up in
# the boot menu and still boots the old way if the new image has a problem
if sudo test -f "$UKI" && ! sudo test -f "${UKI%.efi}-pre-plymouth.efi"; then
    sudo cp "$UKI" "${UKI%.efi}-pre-plymouth.efi"
fi

echo "=== Rebuilding the boot image ==="
sudo mkinitcpio -P

echo "=== Plymouth setup complete ==="
