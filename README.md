# Unified Game Launcher

A lightweight GUI library that lets you organize your favorite games and launch them easily in dedicated, optimized environments.
Designed to provide a smooth gaming experience, regardless of the complexity of your setup. It automatically adapts to your environment, whether you use Steam, WineHQ, UMU-launcher (GE-Proton), GameMode, or other tools.

<img src="https://www.linfire.fr/ugl/img/screenshot/ugl_preview_1_dark.jpeg" alt="Preview of the launcher" width="45%"> <img src="https://www.linfire.fr/ugl/img/screenshot/ugl_preview_2_light.jpeg" alt="Preview of the launcher" width="45%">

### Compatibility and Flexibility
**Automatic filling:** Launcher inputs are updated instantly based on the executable's path and the chosen environment, ensuring full compatibility without any tedious configuration.

**Extended Support:** All file extension types are supported; launch commands are fully customizable, ensuring full support for any executable or third-party launcher.

### A Complete Ecosystem
**Centralized Tools:** Access in one click a suite of essential utilities to manage your Wine environment and make high-quality video captures.

**Debugging Mode:** Follow each step of launching your game directly from the terminal for an accurate diagnosis.

**GameMode:** Launch your games with dedicated system resources to optimize their performance and minimize latency.

**UMU-launcher:** Switches to the GE-Proton environment instead of Wine to benefit from Proton optimizations.

**Steam Games:** Add your Steam games using their game IDs.

## Requirements
Linux compatible **GTK 3** | **Python 3.11** |
Debian - Ubuntu - Linux Mint - Arch Linux - Fedora - openSUSE

## Launch

The launcher does **not require any installation** to run.

Extract the archive and allow the launcher.py file to be executed as a program, and open the launcher with Python.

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


### Dependencies
- Debian, Ubuntu, Linux Mint `python3 python3-gi gir1.2-gtk-3.0`
- ArchLinux `python python-gobject gtk3`
- openSUSE `python3 python3-gobject python3-gobject-Gdk typelib-1_0-Gtk-3_0`
- Fedora `python3 python3-gobject gtk3`


## Supplementary Features
<img src="https://www.linfire.fr/ugl/img/screenshot/ugl_add_a_game_1_dark.png" alt="Add a game preview" width="40%"> <img src="https://www.linfire.fr/ugl/img/screenshot/ugl_add_a_game_3_light.png" alt="Add a game preview" width="40%">

The launcher is designed to be used with the following components:

### WineHQ ###
Debian 12/13 - Ubuntu 24/26
```bash
sudo apt update && sudo apt install --install-recommends winehq-stable
```

### SimpleScreenRecorder
Debian 12/13 - Ubuntu 24/26
```bash
sudo apt update && sudo apt install simplescreenrecorder
```

### Feral GameMode
Debian 12/13 - Ubuntu 24/26
```bash
sudo apt update && sudo apt install gamemode
```

### GE-Proton (umu-launcher)
Debian 12/13
Source: https://github.com/Open-Wine-Components/umu-launcher/releases
```bash
sudo apt install ./python3-umu-launcher_*.deb ./umu-launcher_*.deb
```
Ubuntu 24/26
```Bash
# Enable 32-bit mode (required for many games)
sudo dpkg --add-architecture i386
sudo add-apt-repository -y universe
sudo apt update
sudo apt install wget

# Automatically detects Ubuntu codename
. /etc/os-release
BASE=https://github.com/Open-Wine-Components/umu-launcher/releases/download/1.4.4

cd /tmp
wget $BASE/python3-umu-launcher_1.4.4-1_amd64_ubuntu-$UBUNTU_CODENAME.deb
wget $BASE/umu-launcher_1.4.4-1_all_ubuntu-$UBUNTU_CODENAME.deb

sudo apt install ./python3-umu-launcher_*ubuntu*.deb ./umu-launcher_*ubuntu*.deb
```

## Copyright (C) 2026

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with this program. If not, see <https://www.gnu.org/licenses/>.
