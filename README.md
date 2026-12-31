# Unified Game Launcher

A graphic library to organize your Windows and Linux games and easily launch them in dedicated and optimized environments.
Designed to deliver a smooth gaming experience, no matter how complex your setup is. It automatically adapts to your environment, whether it is Wine or GE-Proton.

### Compatibility and Flexibility
**Automatic Detection:** Launcher inputs are updated instantly by analyzing the path of the executable and the environment (Wine/GE-Proton), guaranteeing you full compatibility without tedious configuration.

**Extended Support:** All types of file extensions are supported, ensuring comprehensive support for your game library.

### A Complete Ecosystem
**Centralized Tools Menu:** Access in one click a suite of essential utilities to manage your Wine environment and make high-quality video captures.

**Advanced Debugging Mode:** Follow each step of launching your game directly from the terminal for an accurate diagnosis.

**GameMode Optimized:** Launch your games with pre-optimized settings to maximize performance and minimize latency.


## Requirements
Linux compatible GTK 3.24+ / Python 3.11+
Debian - Ubuntu - Linux Mint - Arch Linux - Fedora - openSUSE

### Dependencies
```bash
python3 python3-gi gir1.2-gtk-3.0
```

## Launch

The launcher does not require **any installation** to operate.

Unzip the archive and allow the launcher.py file to be executed as a program, and then open the launcher with Python.

Launch commands by terminal :
```bash
tar -xvf universal-game-launcher_Linux_v2.0.*.tar.gz &&  # Décompression de l'archive
cd universal-game-launcher_Linux_v2.0.*/ &&  # Se rendre dans le dossier extrait
chmod +x launcher.py &&  # Rendre le fichier éxécutable
python3 launcher.py  # Ouvrir le lanceur
```


### Install

```bash
tar -xvf unified-game-launcher_linux_2.0.5.tar.gz
cd unified-game-launcher_linux_2.0.5
chmod +x install.sh
./install.sh
```

## Launch ##

```bash
~/.local/share/ugl/ugl
```

The data are saved in `~/.config/ugl/games.json`
The settings are stored in `~/.config/ugl/settings.json`


## Uninstall ##

```bash
tar -xvf unified-game-launcher_linux_2.0.5.tar.gz
cd unified-game-launcher_linux_2.0.5
chmod +x uninstall.sh
./uninstall.sh
```


## Additional features ##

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

Automatically detects os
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
