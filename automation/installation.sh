#!/bin/bash

# Exit on any error
set -e

# Step 1: Setup yay (AUR helper)
echo "=== Setting up yay ==="
if ! command -v yay &> /dev/null; then
    # Install base-devel and git (required for building AUR packages)
    sudo pacman -S --needed base-devel git
    # Clone yay from AUR
    cd /tmp
    git clone https://aur.archlinux.org/yay.git
    cd yay
    # Build and install yay
    makepkg -si
    # Cleanup
    cd ~
    rm -rf /tmp/yay
else
    echo "yay already installed"
fi

# Step 2: Install all pacman dependencies
echo "=== Installing pacman dependencies ==="
sudo pacman -S --noconfirm \
    fish lsd unzip rsync wl-clipboard cliphist grim slurp gpu-screen-recorder nodejs-lts-krypton cmake \
    kitty rofi waybar dunst qbittorrent \
    yazi ffmpeg 7zip jq poppler fd ripgrep fzf zoxide imagemagick resvg cava bluetui brightnessctl \
    noto-fonts-cjk ttf-nerd-fonts-symbols \
    cowsay fortune-mod fastfetch \
    plymouth

# Step 3: Install Rust (before AUR packages, so they use rustup instead of pulling the rust package)
echo "=== Installing Rust ==="
sudo pacman -S --needed --noconfirm rustup
rustup default stable

# Step 4: Install all yay (AUR) dependencies - Applications
echo "=== Installing yay dependencies ==="
yay -S --noconfirm \
    zen-browser-bin slack-desktop devin-desktop antigravity-ide tidal-hifi-bin xwayland-satellite wayfreeze-git mpvpaper \
    android-studio android-sdk-cmdline-tools-latest android-sdk-platform-tools android-sdk-build-tools android-platform

# Step 5: Install Oh-My-Fish (Fish shell framework)
echo "=== Installing Oh-My-Fish ==="
curl -L https://get.oh-my.fish | fish
curl https://raw.githubusercontent.com/oh-my-fish/oh-my-fish/master/bin/install | fish

# Step 6: Install npm
echo "=== Installing npm ==="
sudo pacman -S --noconfirm npm

# Step 7: Install Docker
echo "=== Installing Docker ==="
sudo pacman -S --noconfirm docker docker-compose
sudo usermod -aG docker $USER
sudo systemctl enable docker.service

# Step 8: Install waybar-bard
echo "=== Installing waybar-bard ==="
mkdir -p ~/grimoire/desires
cd ~/grimoire/desires
if [ -d "bard" ]; then
    echo "bard directory already exists, pulling latest changes"
    cd bard
    git pull
else
    echo "cloning bard repository"
    git clone https://github.com/Puszkarek/bard.git
    cd bard
fi
sudo -E env "PATH=$PATH" make install
cd ~

# Step 9: Install Zed
echo "=== Installing Zed ==="
curl -f https://zed.dev/install.sh | sh

echo "=== Installation complete ==="
