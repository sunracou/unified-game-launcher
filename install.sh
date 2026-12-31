#!/bin/sh
set -eu

# Permet de lancer le script depuis n'importe quel dossier
cd -- "$(dirname -- "$0")"

APP_DIR="$HOME/.local/share/ugl"
BIN_DIR="$HOME/.local/bin"
LOCALE_DIR="$HOME/.local/share/ugl/locale"
LANG_FR_DIR="$HOME/.local/share/ugl/locale/fr"
LANG_FR_LC_DIR="$HOME/.local/share/ugl/locale/fr/LC_MESSAGES"
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"
DESKTOP_DIR="$HOME/.local/share/applications"

printf '%s\n' '=== Install of Universal Game Launcher ==='
printf '[1/6] Create the directories...\n'
mkdir -p "$APP_DIR" "$LOCALE_DIR" "$LANG_FR_DIR" "$LANG_FR_LC_DIR" "$ICON_DIR" "$DESKTOP_DIR" "$BIN_DIR"

printf '[2/6] Copy of the program...\n'
cp launcher.py "$APP_DIR/launcher.py"
cp icon/ugl_icon_256.png "$ICON_DIR/ugl_icon_256.png"
cp lang/fr/ugl.mo "$LANG_FR_LC_DIR/ugl.mo"

printf '[3/6] Creating the launch command...\n'
rm -f "$APP_DIR/ugl"   # ancien emplacement de la commande
cat > "$BIN_DIR/ugl" <<EOF2
#!/bin/sh
exec python3 "$APP_DIR/launcher.py" "\$@"
EOF2
chmod +x "$BIN_DIR/ugl"

printf '[4/6] Create the shortcut in the applications menu...\n'
cat > "$DESKTOP_DIR/ugl.desktop" <<EOF2
[Desktop Entry]
Name=Universal Game Launcher
Comment=GUI library and launcher for Windows and Linux games
Exec="$BIN_DIR/ugl"
Terminal=false
Icon=$HOME/.local/share/icons/hicolor/256x256/apps/ugl_icon_256.png
Type=Application
StartupWMClass=ugl
Categories=Game;
EOF2

printf '[5/6] Verify Python...\n'
if command -v python3 >/dev/null 2>&1; then
    printf '       Python 3 detected.\n'
else
    printf '       Warning : python3 not found.\n'
fi

printf '[6/6] Installation complete.\n'
printf '\nLaunch command : ugl\n'
case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *) printf '%s is not in your PATH yet : log out and back in, or use %s/ugl\n' "$BIN_DIR" "$BIN_DIR" ;;
esac

