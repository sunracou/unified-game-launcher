# Unified Game Launcher

A lightweight GUI library to organize your Windows and Linux games and easily launch them in dedicated and optimized environments.
Designed to deliver a smooth gaming experience, no matter how complex your setup is. It automatically adapts to your environment, whether it is Wine or GE-Proton.

<img src="https://www.linfire.fr/ugl/img/screenshot/ugl_preview_1_dark.jpeg" alt="Preview of the launcher" width="45%"> <img src="https://www.linfire.fr/ugl/img/screenshot/ugl_preview_2_light.jpeg" alt="Preview of the launcher" width="45%">

### Compatibility and Flexibility
**Automatic Detection:** Launcher inputs are updated instantly by analyzing the path of the executable and the environment (Wine/GE-Proton), guaranteeing you full compatibility without tedious configuration.

**Extended Support:** All types of file extensions are supported, ensuring comprehensive support for your game library.

### A Complete Ecosystem
**Centralized Tools Menu:** Access in one click a suite of essential utilities to manage your Wine environment and make high-quality video captures.

**Advanced Debugging Mode:** Follow each step of launching your game directly from the terminal for an accurate diagnosis.

**GameMode Optimized:** Launch your games with pre-optimized settings to maximize performance and minimize latency.


## Requirements
Linux compatible **GTK 3** | **Python 3.11** |
Debian - Ubuntu - Linux Mint - Arch Linux - Fedora - openSUSE

### Dependencies
```bash
python3 python3-gi gir1.2-gtk-3.0
```

## Launch

The launcher does **not require any installation** to operate.

Extract the archive and allow the launcher.py file to be executed as a program, and then open the launcher with Python.

Launch command by terminal :
```bash
tar -xvf unified-game-launcher_Linux_v2.0.*.tar.gz &&  # Extract the archive
cd unified-game-launcher_Linux_v2.0.*/ &&  # Go to the extracted folder
chmod +x launcher.py &&  # Make the file executable
python3 launcher.py  # Open the launcher
```

### Data
- The entries are saved in `~/.config/ugl/games.json`
- The settings are stored in `~/.config/ugl/settings.json`
- You can use the install.sh file to create menu shortcuts


## Supplementary Features
<img src="https://www.linfire.fr/ugl/img/screenshot/ugl_add_a_game_1_dark.png" alt="Add a game preview" width="40%"> <img src="https://www.linfire.fr/ugl/img/screenshot/ugl_add_a_game_3_light.png" alt="Add a game preview" width="40%">

The launcher is designed to be used with the following components:

### WineHQ ###
Debian/Ubuntu
```bash
sudo apt update && sudo apt install --install-recommends winehq-stable
```

### SimpleScreenRecorder
Debian/Ubuntu
```bash
sudo apt update && sudo apt install simplescreenrecorder
```

### Feral GameMode
Debian/Ubuntu
```bash
sudo apt update && sudo apt install gamemode
```

### GE-Proton (umu-launcher)
Debian/Ubuntu
```bash
# Enable 32-bit mode (required for many games)
sudo dpkg --add-architecture i386
sudo apt update
sudo apt install wget

# Automatically detects os
. /etc/os-release
BASE=https://github.com/Open-Wine-Components/umu-launcher/releases/download/1.4.4

cd /tmp
wget $BASE/python3-umu-launcher_1.4.4-1_amd64_debian-$VERSION_ID.deb
wget $BASE/umu-launcher_1.4.4-1_all_debian-$VERSION_ID.deb

sudo apt install ./python3-umu-launcher_*.deb ./umu-launcher_*.deb
```

## Copyright (C) 2026

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with this program. If not, see <https://www.gnu.org/licenses/>.
