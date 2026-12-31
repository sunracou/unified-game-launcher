# Universal Game Launcher #

A graphical library that lets you organize your Windows and Linux games and launch them easily with their corresponding settings. The entries are fully customizable and support all types of extension. It provides quick access to several essential utilities for managing the Wine environment (requires WineHQ) or GE-Proton (requires umu-launcher) and for screen recording (requires SimpleScreenRecorder). Supports Debug mode and Game mode (require Feral GameMode).

### System ###
Linux compatible **GTK 3.24+** - **Python 3.11+**

### Distributions ###
Debian - Ubuntu - Linux Mint - Arch Linux - Fedora - openSUSE

## USE ##
The launcher requires **no installation** to run.
Unzip the archive and set the launcher.py file to be executable, then open the launcher using Python.

Command-line launch commands:
```bash
tar -xvf universal-game-launcher_Linux_v2.0.5.tar.gz &&  # Unzip the archive
cd universal-game-launcher_Linux_v2.0.5 &&  # Navigate to the extracted folder
chmod +x launcher.py &&  # Make the file executable
python3 launcher.py  # Open the launcher
```

The data are saved in `~/.config/ugl/games.json`
The settings are stored in `~/.config/ugl/settings.json`

### Dependencies ###

```bash
python3 python3-gi gir1.2-gtk-3.0
```

## Install ##
You can use the installer to create shortcuts in the menus and copy the launcher.py file to your user folder ($HOME/.local/share/ugl/)

```bash
chmod +x install.sh
./install.sh
```

### Launch ###

```bash
~/.local/share/ugl/ugl
```

### Uninstall ###

```bash
chmod +x uninstall.sh
./uninstall.sh
```

## Supplementary Components ##
The launcher is designed to be used with the following components.

### WineHQ ###
Debian/Ubuntu
```bash
sudo apt update && sudo apt install --install-recommends winehq-stable
```

### SimpleScreenRecorder ###
Debian/Ubuntu
```bash
sudo apt update && sudo apt install simplescreenrecorder
```

### GameMode (Feral) ###
Debian/Ubuntu
```bash
sudo apt update && sudo apt install gamemode
```

### UMU-launcher (GE-Proton) ###
Debian/Ubuntu
```bash
# Enable 32-bit mode (required for many games)
sudo dpkg --add-architecture i386
sudo apt update
sudo apt install wget

Automatically detects os
. /etc/os-release
BASE=https://github.com/Open-Wine-Components/umu-launcher/releases/download/1.4.4

cd /tmp
wget $BASE/python3-umu-launcher_1.4.4-1_amd64_debian-$VERSION_ID.deb
wget $BASE/umu-launcher_1.4.4-1_all_debian-$VERSION_ID.deb

sudo apt install ./python3-umu-launcher_*.deb ./umu-launcher_*.deb
```

## Copyright (C) 2026 ##

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with this program. If not, see <https://www.gnu.org/licenses/>.
