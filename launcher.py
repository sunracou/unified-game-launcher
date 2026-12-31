#!/usr/bin/env python3
#
# Unified Game Launcher
# Version 2.0.6
#
# Copyright (C) 2026
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.
#
import gi, os, sys, re, gettext, json, subprocess, shlex, uuid, shutil, threading, urllib.request, unicodedata
gi.require_version("Gtk", "3.0")
from gi.repository import GLib
# Identifiant de l'application : doit être défini AVANT l'import de Gtk et correspondre
# au nom du fichier .desktop (ugl.desktop).
APP_ID="ugl"
ICON_NAME="ugl_icon_256"
GLib.set_prgname(APP_ID)
from gi.repository import Gtk, Gdk, Gio, GdkPixbuf, Pango

def _center_add(container, widget):
    """Remplace Gtk.Alignment.new(0.5,0.5,0,0) (déprécié) : centre le widget dans le conteneur."""
    widget.set_halign(Gtk.Align.CENTER)
    widget.set_valign(Gtk.Align.CENTER)
    container.pack_start(widget, True, True, 0)

def _icon_button(icon_names, tooltip, callback):
    """Bouton ne contenant qu'une icône (première icône disponible dans le thème) + infobulle."""
    theme=Gtk.IconTheme.get_default()
    name=next((n for n in icon_names if theme.has_icon(n)), icon_names[-1])
    b=Gtk.Button(); b.set_image(Gtk.Image.new_from_icon_name(name,Gtk.IconSize.BUTTON))
    b.set_tooltip_text(tooltip); b.connect("clicked",callback)
    return b


APP_DIR=os.path.expanduser("~/.config/ugl")
DATA_FILE=os.path.join(APP_DIR,"games.json")
os.makedirs(APP_DIR, exist_ok=True)

# Translations (gettext). Compiled catalogs are looked up in ./locale/<lang>/LC_MESSAGES/ugl.mo
# then in the system locale directory. The language follows the system (LANGUAGE, LC_ALL, LANG...).
GETTEXT_DOMAIN="ugl"
SCRIPT_DIR=os.path.dirname(os.path.abspath(__file__))

def setup_gettext():
    for d in (os.path.join(SCRIPT_DIR,"locale"),"/usr/share/locale"):
        try: return gettext.translation(GETTEXT_DOMAIN,d).gettext
        except OSError: continue
    return lambda s:s   # no catalog found: stay in English

_=setup_gettext()
def N_(s): return s    # marks a string for extraction; translate it later with _()

# About information (shown in Tools > Options > About)
# NOTE: replace the URLs below with the real ones of your project.
APP_NAME="Unified Game Launcher"
APP_VERSION="2.0.6"
APP_DESCRIPTION=N_("A graphical interface that lets you organize your Windows and Linux games and easily launch them in dedicated environments with their corresponding settings.")
APP_WEBSITE="https://github.com/sunracou/unified-game-launcher"
APP_LICENSE_URL="https://www.gnu.org/licenses/gpl-3.0.html"
APP_AUTHORS_URL="https://github.com/sunracou"
APP_SUPPORT_URL="https://github.com/sunracou/unified-game-launcher/issues"
# Expected answer of APP_UPDATE_URL: a JSON document such as {"version": "1.9.7"}
APP_UPDATE_URL="https://www.linfire.fr/ugl/version/latest.json"

def parse_version(v):
    """'2.0.0' -> (2, 0, 0) ; used to compare versions."""
    return tuple(int(x) for x in re.findall(r"\d+",str(v))[:4])

def fetch_latest_version():
    req=urllib.request.Request(APP_UPDATE_URL,headers={"User-Agent":"%s/%s" % (APP_NAME.replace(" ","-"),APP_VERSION.replace(" ","-"))})
    with urllib.request.urlopen(req,timeout=8) as r: data=json.loads(r.read().decode("utf-8"))
    return str(data["version"])

# Default command
DEFAULT_CMD='sh -c "cd ~/.wine/drive_c/GAMEFOLDER && wine GAME.exe"'

# "Run with Gamemode": the command is prefixed with gamemoderun
GAMEMODE_RE=re.compile(r"^\s*gamemoderun(\s+|$)")

# "Run with GE-Proton": "wine GAME.exe" becomes "GAMEID=... PROTONPATH=GE-Proton umu-run GAME.exe".
# WINEPREFIX is not written in the command: launch() already exports it from the "Wine prefix" field.
PROTON_ENV="GAMEID=umu-default PROTONPATH=GE-Proton "
PROTON_RE=re.compile(r"\bPROTONPATH=GE-Proton\S*\s.*\bumu-run\b")
# "wine" only where it starts a command (not inside a path), after optional VAR=value assignments
WINE_RE=re.compile(r'''((?:^\s*|&&\s*|;\s*|sh -c "\s*)(?:gamemoderun\s+)?(?:\w+=\S*\s+)*)wine(?=\s)''')

def set_proton(cmd, enabled):
    """Switch a launch command between wine and umu-run with GE-Proton."""
    if enabled == bool(PROTON_RE.search(cmd)): return cmd
    if enabled: return WINE_RE.sub(lambda m: m.group(1)+PROTON_ENV+"umu-run", cmd, count=1)
    cmd=re.sub(r"\bGAMEID=umu-default\s+","",cmd)
    cmd=re.sub(r"\bPROTONPATH=GE-Proton\S*\s+","",cmd)
    return re.sub(r"\bumu-run(?=\s)","wine",cmd,count=1)

# Dedicated Wine prefix for each GE-Proton game, so that Proton never modifies ~/.wine
PROTON_PREFIX_DIR=os.path.expanduser("~/.local/share/protonprefixes")
# inline assignment that would override the "Wine prefix" field and point Proton back to ~/.wine
HOME_WINEPREFIX_RE=re.compile(r'''\bWINEPREFIX=\\?["']?(?:\$HOME|\$\{HOME\}|~)/\.wine/?\\?["']?\s+''')

def proton_prefix(name):
    """~/.local/share/protonprefixes/<game-name>"""
    text="".join(c for c in unicodedata.normalize("NFKD",name.lower()) if not unicodedata.combining(c))
    slug=re.sub(r"[\W_]+","-",text).strip("-") or "game"
    return os.path.join(PROTON_PREFIX_DIR,slug)

def ensure_proton_prefix(cmd, prefix):
    """Create the prefix folder of a GE-Proton game if it does not exist yet."""
    if prefix and PROTON_RE.search(cmd):
        os.makedirs(os.path.expanduser(prefix), exist_ok=True)

# "Steam game": Steam launches the game itself (own Proton and prefix, no WINEPREFIX)
STEAM_RE=re.compile(r"\bsteam://rungameid/")
STEAM_CMD="steam steam://rungameid/GAMEID"   # GAMEID is to be replaced by the Steam ID

# Terminal emulators supported for "Debug mode": (executable, arguments placed before the command)
TERMINALS=[
    ("gnome-terminal",["--"]),
    ("konsole",["-e"]),
    ("xfce4-terminal",["-x"]),
    ("mate-terminal",["-x"]),
    ("lxterminal",["-e"]),
    ("terminator",["-x"]),
    ("kitty",[]),
    ("alacritty",["-e"]),
    ("xterm",["-e"]),
    ("x-terminal-emulator",["-e"]),
]

def terminal_command(cmd, prefix=""):
    """Build the argv that runs `cmd` inside the first available terminal emulator."""
    script=""
    if prefix: script+="export WINEPREFIX=%s\n" % shlex.quote(os.path.expanduser(prefix))
    script+=cmd+'\nstatus=$?\necho\necho "[Process exited with code $status]"\nread -n 1 -s -r -p "Press any key to close..."'
    for exe,args in TERMINALS:
        path=shutil.which(exe)
        if path: return [path]+args+["bash","-c",script]
    return None

def load_games():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f: return json.load(f)
    except Exception: return []

def save_games(games):
    with open(DATA_FILE,"w",encoding="utf-8") as f: json.dump(games,f,indent=2,ensure_ascii=False)

# Application options (Tools > Options)
SETTINGS_FILE=os.path.join(APP_DIR,"settings.json")
ZOOM_LEVELS=["33%","50%","66%","75%","100%","125%"]
SORT_KEYS=["name","type","id"]   # same order as the sort combo entries
ZOOM_NAMES={"33%":"nano","50%":"tiny","66%":"mini","75%":"small","100%":"medium","125%":"large"}
COVER_ONLY_ZOOMS=("nano","tiny","mini")   # grid: covers only, double-click to run; list: compact rows
DEFAULT_SCREEN_RECORDER="simplescreenrecorder"
DEFAULT_SETTINGS={"zoom":"75%","command":DEFAULT_CMD,"prefix":"~/.wine","screen_recorder":DEFAULT_SCREEN_RECORDER}

def load_settings():
    s=dict(DEFAULT_SETTINGS)
    try:
        with open(SETTINGS_FILE,"r",encoding="utf-8") as f: data=json.load(f)
        if isinstance(data,dict):
            s.update({k:v for k,v in data.items() if k in DEFAULT_SETTINGS and isinstance(v,str) and v.strip()})
    except Exception: pass
    if s["zoom"] not in ZOOM_LEVELS: s["zoom"]=DEFAULT_SETTINGS["zoom"]
    return s

def save_settings(settings):
    with open(SETTINGS_FILE,"w",encoding="utf-8") as f: json.dump(settings,f,indent=2,ensure_ascii=False)

class GameDialog(Gtk.Dialog):
    def __init__(self,parent,game=None):
        super().__init__(title=_("Game"), transient_for=parent, flags=0)
        self.add_buttons(Gtk.STOCK_CANCEL,Gtk.ResponseType.CANCEL,Gtk.STOCK_OK,Gtk.ResponseType.OK)
        box=self.get_content_area(); grid=Gtk.Grid(column_spacing=8,row_spacing=8,margin=12); box.add(grid)
        self.entries={}
        fields=[("name",_("Name")),("type",_("Type")),("cover",_("Cover")),("command",_("Command")),("prefix",_("Prefix")),("comment",_("Comment"))]
        for i,(key,label) in enumerate(fields):
            grid.attach(Gtk.Label(label=label,xalign=0),0,i,1,1)
            if key == "cover":
                row=Gtk.Box(spacing=6)
                e=Gtk.Entry(); e.set_hexpand(True)
                row.pack_start(e,True,True,0)
                browse=Gtk.Button(label=_("Browse…"))
                browse.set_tooltip_text(_("Choose a cover image"))
                browse.connect("clicked", self.choose_cover, e)
                row.pack_start(browse,False,False,0)
                grid.attach(row,1,i,1,1)
            elif key == "command":
                row=Gtk.Box(spacing=6)
                e=Gtk.Entry(); e.set_hexpand(True)
                row.pack_start(e,True,True,0)
                browse=Gtk.Button(label=_("Browse…"))
                browse.set_tooltip_text(_("Select the game's executable file"))
                browse.connect("clicked", self.choose_executable, e)
                row.pack_start(browse,False,False,0)
                grid.attach(row,1,i,1,1)
            else:
                e=Gtk.Entry(); e.set_hexpand(True); grid.attach(e,1,i,1,1)
            self.entries[key]=e
        grid.attach(Gtk.Label(label=_("Debug mode"),xalign=0),0,len(fields),1,1)
        self.debug_check=Gtk.CheckButton(label=_("Run in a terminal emulator"))
        self.debug_check.set_tooltip_text(_("Run the command in a terminal window to see its output"))
        grid.attach(self.debug_check,1,len(fields),1,1)
        if game:
            for k,e in self.entries.items(): e.set_text(game.get(k,""))
            self.debug_check.set_active(bool(game.get("debug",False)))
        else:
            s=getattr(parent,"settings",DEFAULT_SETTINGS)
            self.entries["command"].set_text(s["command"])
            self.entries["prefix"].set_text(os.path.expanduser(s["prefix"]))
        # Run with Gamemode: the checkbox state always mirrors the Command field
        self.default_cmd=getattr(parent,"settings",DEFAULT_SETTINGS)["command"]
        grid.attach(Gtk.Label(label=_("GameMode"),xalign=0),0,len(fields)+1,1,1)
        self.gamemode_check=Gtk.CheckButton(label=_("Run with related system optimizations"))
        self.gamemode_check.set_tooltip_text(_("Run the command with « gamemoderun ». Requires Feral GameMode to be installed"))
        grid.attach(self.gamemode_check,1,len(fields)+1,1,1)
        self.gamemode_check.set_active(bool(GAMEMODE_RE.match(self.entries["command"].get_text())))
        self.gamemode_check.connect("toggled",self.toggle_gamemode)
        self.entries["command"].connect("changed",self.sync_gamemode)
        # Run with GE-Proton: same principle, for umu-run
        grid.attach(Gtk.Label(label=_("UMU-launcher"),xalign=0),0,len(fields)+2,1,1)
        self.proton_check=Gtk.CheckButton(label=_("Run in GE-Proton environment"))
        self.proton_check.set_tooltip_text(_("Run the game with « umu-run » instead of « wine ». Requires umu-launcher to be installed"))
        grid.attach(self.proton_check,1,len(fields)+2,1,1)
        # prefix to restore when GE-Proton is unchecked (saved with the game)
        self.previous_prefix=game.get("prefix_before_proton") if game else None
        self.auto_prefix=None   # prefix filled in by this dialog: follows the game name
        self.proton_active=False
        command=self.entries["command"].get_text()
        prefix=self.entries["prefix"].get_text().strip()
        wine_prefixes=("",os.path.expanduser("~/.wine"),os.path.expanduser(getattr(parent,"settings",DEFAULT_SETTINGS)["prefix"]))
        if game and PROTON_RE.search(command) and os.path.expanduser(prefix).rstrip("/") not in wine_prefixes:
            self.proton_active=True   # existing GE-Proton game with its own prefix: keep it
        # Steam game: the command is replaced, the Wine prefix emptied and the other modes greyed out
        grid.attach(Gtk.Label(label=_("Steam Game"),xalign=0),0,len(fields)+3,1,1)
        self.steam_check=Gtk.CheckButton(label=_("Run the game from your Steam library"))
        self.steam_check.set_tooltip_text(_("Launch the game through Steam. Replace GAMEID with the game's Steam ID"))
        grid.attach(self.steam_check,1,len(fields)+3,1,1)
        # what to give back when "Steam game" is unchecked (saved with the game)
        saved=(game.get("before_steam") if game else None) or {}
        self.command_before_steam=saved.get("command")
        self.steam_backup=(saved.get("prefix"),saved.get("proton",False),saved.get("previous_prefix"),None)
        self.steam_active=bool(saved) and bool(STEAM_RE.search(command))
        self.entries["prefix"].set_sensitive(not self.steam_active)
        self.sync_command(self.entries["command"])   # moves a GE-Proton game away from ~/.wine
        self.entries["name"].connect("changed",self.rename_prefix)
        self.proton_check.connect("toggled",self.toggle_proton)
        self.entries["command"].connect("changed",self.sync_command)
        self.steam_check.connect("toggled",self.toggle_steam)
        self.show_all()
    def toggle_gamemode(self, check):
        entry=self.entries["command"]
        cmd=entry.get_text()
        enabled=check.get_active()
        if enabled == bool(GAMEMODE_RE.match(cmd)): return   # already up to date
        if enabled: entry.set_text("gamemoderun " + (cmd.strip() or GAMEMODE_RE.sub("",self.default_cmd)))
        else: entry.set_text(GAMEMODE_RE.sub("",cmd))
    def sync_gamemode(self, entry):
        self.gamemode_check.set_active(bool(GAMEMODE_RE.match(entry.get_text())))
    def toggle_proton(self, check):
        entry=self.entries["command"]
        cmd=entry.get_text()
        enabled=check.get_active()
        if enabled == bool(PROTON_RE.search(cmd)): return   # already up to date
        if enabled and not cmd.strip(): cmd=self.default_cmd
        entry.set_text(set_proton(cmd,enabled))
    def sync_command(self, entry):
        cmd=entry.get_text()
        active=bool(PROTON_RE.search(cmd))
        self.proton_check.set_active(active)
        steam=bool(STEAM_RE.search(cmd))
        self.steam_check.set_active(steam)
        if cmd.strip():
            self.update_steam_prefix(steam)
            if not steam: self.update_proton_prefix(active)
        # Gamemode has no effect on a game started by Steam (still possible to uncheck it)
        self.gamemode_check.set_sensitive(not steam or self.gamemode_check.get_active())
        # greyed out when the command has no "wine" to replace (native game, other launcher...)
        self.proton_check.set_sensitive(active or not cmd.strip() or bool(WINE_RE.search(cmd)))
    def toggle_steam(self, check):
        entry=self.entries["command"]
        cmd=entry.get_text()
        enabled=check.get_active()
        if enabled == bool(STEAM_RE.search(cmd)): return   # already up to date
        if enabled:
            self.command_before_steam=cmd.strip()
            entry.set_text(STEAM_CMD)
            entry.grab_focus()   # GAMEID is selected: just type the ID
            entry.select_region(STEAM_CMD.index("GAMEID"),-1)
        else:
            default=DEFAULT_CMD if STEAM_RE.search(self.default_cmd) else self.default_cmd
            entry.set_text(self.command_before_steam or default)
    def update_steam_prefix(self, steam):
        if steam == self.steam_active: return
        self.steam_active=steam
        entry=self.entries["prefix"]
        if steam:
            # keep the whole prefix state (GE-Proton included) to give it back unchanged
            self.steam_backup=(entry.get_text().strip(),self.proton_active,self.previous_prefix,self.auto_prefix)
            self.proton_active=False
            self.previous_prefix=self.auto_prefix=None
            entry.set_text("")
        else:
            prefix,self.proton_active,self.previous_prefix,self.auto_prefix=self.steam_backup
            if prefix is None:   # nothing was saved: default prefix
                settings=getattr(self.get_transient_for(),"settings",DEFAULT_SETTINGS)
                prefix=os.path.expanduser(settings["prefix"])
            entry.set_text(prefix)
        entry.set_sensitive(not steam)
    def update_proton_prefix(self, active):
        if active == self.proton_active: return
        self.proton_active=active
        entry=self.entries["prefix"]
        current=entry.get_text().strip()
        in_proton_dir=os.path.expanduser(current).startswith(PROTON_PREFIX_DIR+os.sep)
        if active:
            if in_proton_dir: return
            self.previous_prefix=current
            self.auto_prefix=proton_prefix(self.entries["name"].get_text())
            entry.set_text(self.auto_prefix)
        else:
            if self.previous_prefix is not None: entry.set_text(self.previous_prefix)
            elif in_proton_dir:
                settings=getattr(self.get_transient_for(),"settings",DEFAULT_SETTINGS)
                entry.set_text(os.path.expanduser(settings["prefix"]))
            self.previous_prefix=self.auto_prefix=None
    def rename_prefix(self, name_entry):
        entry=self.entries["prefix"]
        if self.proton_active and self.auto_prefix and entry.get_text()==self.auto_prefix:
            self.auto_prefix=proton_prefix(name_entry.get_text())
            entry.set_text(self.auto_prefix)
    def choose_cover(self, button, entry):
        dialog=Gtk.FileChooserDialog(
            title=_("Select a cover image"),
            parent=self,
            action=Gtk.FileChooserAction.OPEN
        )
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        dialog.set_local_only(True)
        filt=Gtk.FileFilter(); filt.set_name(_("Images")); filt.add_mime_type("image/png"); filt.add_mime_type("image/jpeg"); filt.add_mime_type("image/webp"); filt.add_mime_type("image/gif"); filt.add_pattern("*.jpg"); filt.add_pattern("*.jpeg"); filt.add_pattern("*.png"); filt.add_pattern("*.webp"); filt.add_pattern("*.gif")
        dialog.add_filter(filt)
        allf=Gtk.FileFilter(); allf.set_name(_("All files")); allf.add_pattern("*"); dialog.add_filter(allf)
        if entry.get_text().strip():
            try: dialog.set_filename(os.path.expanduser(entry.get_text().strip()))
            except Exception: pass
        if dialog.run() == Gtk.ResponseType.OK:
            entry.set_text(dialog.get_filename())
        dialog.destroy()
    def choose_executable(self, button, entry):
        dialog=Gtk.FileChooserDialog(
            title=_("Select the game's executable file"),
            parent=self,
            action=Gtk.FileChooserAction.OPEN
        )
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        dialog.set_local_only(True)
        if dialog.run() == Gtk.ResponseType.OK:
            path=dialog.get_filename()
            directory=os.path.dirname(path) or "."
            filename=os.path.basename(path)
            cmd='sh -c "cd %s && wine %s"' % (shlex.quote(directory), shlex.quote(filename))
            if self.proton_check.get_active(): cmd=set_proton(cmd,True)   # keep GE-Proton enabled
            if self.gamemode_check.get_active(): cmd="gamemoderun " + cmd   # keep Gamemode enabled
            entry.set_text(cmd)
        dialog.destroy()

    def get_game(self):
        g={k:e.get_text().strip() for k,e in self.entries.items()}
        g["debug"]=self.debug_check.get_active()
        proton=bool(PROTON_RE.search(g["command"]))
        if proton: g["command"]=HOME_WINEPREFIX_RE.sub("",g["command"])
        g["prefix_before_proton"]=self.previous_prefix if proton else None
        g["before_steam"]=None
        if STEAM_RE.search(g["command"]):
            g["prefix"]=""
            prefix,was_proton,previous,auto=self.steam_backup
            g["before_steam"]={"command":self.command_before_steam,"prefix":prefix,"proton":was_proton,"previous_prefix":previous}
        return g

# Options
class OptionsDialog(Gtk.Dialog):
    def __init__(self,parent,settings):
        super().__init__(title=_("Options"),transient_for=parent,flags=0)
        self.add_buttons(Gtk.STOCK_CANCEL,Gtk.ResponseType.CANCEL,Gtk.STOCK_OK,Gtk.ResponseType.OK)
        box=self.get_content_area(); grid=Gtk.Grid(column_spacing=8,row_spacing=8,margin=12); box.add(grid)

        grid.attach(Gtk.Label(label=_("Default cover zoom"),xalign=0),0,0,1,1)
        self.zoom_combo=Gtk.ComboBoxText()
        for z in ZOOM_LEVELS: self.zoom_combo.append_text(z)
        self.zoom_combo.set_active(ZOOM_LEVELS.index(settings.get("zoom",DEFAULT_SETTINGS["zoom"])))
        self.zoom_combo.set_tooltip_text(_("Cover size used when the launcher starts"))
        grid.attach(self.zoom_combo,1,0,1,1)

        grid.attach(Gtk.Label(label=_("Default launch command"),xalign=0),0,1,1,1)
        self.cmd_entry=Gtk.Entry(); self.cmd_entry.set_hexpand(True); self.cmd_entry.set_width_chars(50)
        self.cmd_entry.set_text(settings.get("command",DEFAULT_SETTINGS["command"]))
        self.cmd_entry.set_tooltip_text(_("Pre-filled when adding a game, and used for games that have no command"))
        grid.attach(self.cmd_entry,1,1,1,1)

        grid.attach(Gtk.Label(label=_("Default prefix"),xalign=0),0,2,1,1)
        row=Gtk.Box(spacing=6)
        self.prefix_entry=Gtk.Entry(); self.prefix_entry.set_hexpand(True)
        self.prefix_entry.set_text(settings.get("prefix",DEFAULT_SETTINGS["prefix"]))
        self.prefix_entry.set_tooltip_text(_("Pre-filled when adding a game, and used for games that have no prefix"))
        row.pack_start(self.prefix_entry,True,True,0)
        browse=Gtk.Button(label=_("Browse…"))
        browse.set_tooltip_text(_("Choose the default prefix folder"))
        browse.connect("clicked",self.choose_prefix)
        row.pack_start(browse,False,False,0)
        grid.attach(row,1,2,1,1)

        grid.attach(Gtk.Label(label=_("Default screen recorder"),xalign=0),0,3,1,1)
        self.recorder_entry=Gtk.Entry(); self.recorder_entry.set_hexpand(True)
        self.recorder_entry.set_text(settings.get("screen_recorder",DEFAULT_SETTINGS["screen_recorder"]))
        self.recorder_entry.set_tooltip_text(_('Application started by the "Screen Recorder" button of the Tools window'))
        grid.attach(self.recorder_entry,1,3,1,1)

        hint=Gtk.Label(xalign=0)
        hint.set_markup("<small>%s</small>" % GLib.markup_escape_text(_("These defaults apply to new games and to games with an empty command or prefix.")))
        grid.attach(hint,0,4,2,1)

        # ---- About ----
        self._closed=False
        self.connect("destroy",lambda *_:setattr(self,"_closed",True))
        grid.attach(Gtk.Separator(),0,5,2,1)
        about=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6)
        title=Gtk.Label(xalign=0)
        title.set_markup("<b>%s</b>" % GLib.markup_escape_text(_("About")))
        about.pack_start(title,False,False,0)

        name=Gtk.Label(xalign=0)
        name.set_markup("<big><b>%s</b></big>" % GLib.markup_escape_text(APP_NAME))
        about.pack_start(name,False,False,0)

        build=Gtk.Label(xalign=0)
        build.set_markup("<small>%s  ·  GTK %d.%d.%d  ·  Python %s</small>" % (
            GLib.markup_escape_text(_("Version %s") % APP_VERSION),
            Gtk.get_major_version(),Gtk.get_minor_version(),Gtk.get_micro_version(),
            sys.version.split()[0]))
        build.set_selectable(True)
        about.pack_start(build,False,False,0)

        update_row=Gtk.Box(spacing=8)
        self.update_btn=Gtk.Button(label=_("Check for updates"))
        self.update_btn.set_tooltip_text(_("Look for a newer version of the launcher"))
        self.update_btn.connect("clicked",self.check_updates)
        update_row.pack_start(self.update_btn,False,False,0)
        self.update_label=Gtk.Label(xalign=0)
        update_row.pack_start(self.update_label,True,True,0)
        about.pack_start(update_row,False,False,0)

        desc=Gtk.Label(label=_(APP_DESCRIPTION),xalign=0)
        desc.set_line_wrap(True); desc.set_max_width_chars(60)
        about.pack_start(desc,False,False,0)

        links=Gtk.Box(spacing=4)
        for i,(label,url) in enumerate([(_("Website"),APP_WEBSITE),(_("License"),APP_LICENSE_URL),(_("Authors"),APP_AUTHORS_URL),(_("Support"),APP_SUPPORT_URL)]):
            if i: links.pack_start(Gtk.Label(label="|"),False,False,0)
            links.pack_start(Gtk.LinkButton.new_with_label(url,label),False,False,0)
        links.set_halign(Gtk.Align.START)
        about.pack_start(links,False,False,0)
        grid.attach(about,0,6,2,1)
        self.show_all()
    def check_updates(self,button):
        button.set_sensitive(False); self.update_label.set_text(_("Checking…"))
        def worker():
            try: latest,err=fetch_latest_version(),None
            except Exception as e: latest,err=None,e
            GLib.idle_add(self.update_checked,latest,err)
        threading.Thread(target=worker,daemon=True).start()
    def update_checked(self,latest,err):
        if self._closed: return False
        self.update_btn.set_sensitive(True)
        if err is not None or not latest:
            self.update_label.set_text(_("Could not check for updates."))
        elif parse_version(latest)>parse_version(APP_VERSION):
            self.update_label.set_text(_("Version %s is available.") % latest)
        else:
            self.update_label.set_text(_("You are up to date."))
        return False
    def choose_prefix(self,button):
        dialog=Gtk.FileChooserDialog(
            title=_("Select the default prefix"),
            parent=self,
            action=Gtk.FileChooserAction.SELECT_FOLDER
        )
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        dialog.set_local_only(True)
        current=os.path.expanduser(self.prefix_entry.get_text().strip())
        if current and os.path.isdir(current): dialog.set_filename(current)
        if dialog.run() == Gtk.ResponseType.OK:
            self.prefix_entry.set_text(dialog.get_filename())
        dialog.destroy()
    def get_settings(self):
        return {
            "zoom":self.zoom_combo.get_active_text() or DEFAULT_SETTINGS["zoom"],
            "command":self.cmd_entry.get_text().strip() or DEFAULT_SETTINGS["command"],
            "prefix":self.prefix_entry.get_text().strip() or DEFAULT_SETTINGS["prefix"],
            "screen_recorder":self.recorder_entry.get_text().strip() or DEFAULT_SETTINGS["screen_recorder"],
        }

# Tools
class SettingsDialog(Gtk.Dialog):
    def __init__(self,parent):
        super().__init__(title=_("Tools"),transient_for=parent,flags=0)
        self.main_window=parent
        box=self.get_content_area(); box.set_margin_top(12); box.set_margin_bottom(12)
        tools=[("Winecfg","winecfg"),("Winetricks","winetricks"),(_("Add/Remove"),"wine uninstaller"),(_("Registry Editor"),"wine regedit"),(_("File Explorer"),"wine explorer"),(_("Task Manager"),"wine taskmgr"),(_("Screen Recorder"),None)]   # None: command taken from Options > Default screen recorder
        for label,cmd in tools:
            b=Gtk.Button(label=label); b.set_margin_start(12); b.set_margin_end(12); b.connect("clicked",self.run_tool,cmd); box.pack_start(b,False,False,3)
        box.pack_start(Gtk.Separator(),False,False,6)
        opt=Gtk.Button(label=_("Options")); opt.set_margin_start(12); opt.set_margin_end(12); opt.connect("clicked",self.open_options); box.pack_start(opt,False,False,3)
        self.show_all()
    def run_tool(self,button,cmd):
        try:
            if cmd is None: cmd=self.screen_recorder_command()
            subprocess.Popen(shlex.split(cmd), start_new_session=True)
        except Exception as e: self.parent_message(str(e))
    def screen_recorder_command(self):
        cmd=self.main_window.settings.get("screen_recorder") or DEFAULT_SCREEN_RECORDER
        args=shlex.split(cmd)
        # SimpleScreenRecorder keeps its --logfile option; other applications are started as typed
        if args and os.path.basename(args[0])=="simplescreenrecorder" and "--logfile" not in args:
            cmd+=" --logfile"
        return cmd
    def open_options(self,button):
        self.main_window.open_options(self)
    def parent_message(self,msg):
        md=Gtk.MessageDialog(transient_for=self,flags=0,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.OK,text=msg); md.run(); md.destroy()

def set_app_icon():
    """Icône des fenêtres : celle du thème si elle est installée, sinon celle des sources (icon/)."""
    if Gtk.IconTheme.get_default().has_icon(ICON_NAME):
        Gtk.Window.set_default_icon_name(ICON_NAME); return
    path=os.path.join(os.path.dirname(os.path.realpath(__file__)),"icon",ICON_NAME+".png")
    if os.path.isfile(path):
        Gtk.Window.set_default_icon_from_file(path); return
    Gtk.Window.set_default_icon_name("applications-games")

class MainWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title=APP_NAME,default_width=900,default_height=600)
        self.games=load_games(); self.sort_key="name"; self.view_mode="grid"
        self.settings=load_settings(); self.zoom=ZOOM_NAMES[self.settings["zoom"]]
        self.connect("destroy",Gtk.main_quit)
        root=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6); self.add(root)
        toolbar=Gtk.Box(spacing=6); toolbar.set_margin_start(8); toolbar.set_margin_end(8)
        root.pack_start(toolbar,False,False,6)
        add=_icon_button(["list-add","gtk-add"],_("＋ Add").lstrip("＋ "),self.add_game); toolbar.pack_start(add,False,False,0)
        edit=_icon_button(["document-edit","accessories-text-editor","gtk-edit"],_("Modify"),self.edit_game); toolbar.pack_start(edit,False,False,0)
        delete=_icon_button(["user-trash","edit-delete","list-remove"],_("Remove"),self.delete_game); toolbar.pack_start(delete,False,False,0)
        wine=Gtk.Button(); wine.set_image(Gtk.Image.new_from_icon_name("preferences-system" if Gtk.IconTheme.get_default().has_icon("preferences-system") else "emblem-system",Gtk.IconSize.BUTTON)); wine.set_tooltip_text(_("Tools")); wine.connect("clicked",lambda *_:SettingsDialog(self).run()); toolbar.pack_end(wine,False,False,0)
        self.view_list=Gtk.Button(); self.view_list.set_image(Gtk.Image.new_from_icon_name("view-list",Gtk.IconSize.BUTTON)); self.view_list.set_tooltip_text(_("List view")); self.view_list.connect("clicked",lambda *_:self.set_view("list")); toolbar.pack_end(self.view_list,False,False,0)
        self.view_grid=Gtk.Button(); self.view_grid.set_image(Gtk.Image.new_from_icon_name("view-grid",Gtk.IconSize.BUTTON)); self.view_grid.set_tooltip_text(_("Grid view")); self.view_grid.connect("clicked",lambda *_:self.set_view("grid")); toolbar.pack_end(self.view_grid,False,False,0)
        self.zoom_combo=Gtk.ComboBoxText()
        for x in ZOOM_LEVELS: self.zoom_combo.append_text(x)
        self.zoom_combo.set_active(ZOOM_LEVELS.index(self.settings["zoom"])); self.zoom_combo.set_tooltip_text(_("Item size")); self.zoom_combo.connect("changed",self.change_zoom); toolbar.pack_end(self.zoom_combo,False,False,0)
        self.search=Gtk.SearchEntry(); self.search.set_placeholder_text(_("Search…")); self.search.connect("search-changed",lambda *_:self.refresh()); toolbar.pack_end(self.search,False,False,0)
        self.combo=Gtk.ComboBoxText()
        for label in (_("A–Z"),_("Type"),_("Date")): self.combo.append_text(label)
        self.combo.set_active(0); self.combo.set_tooltip_text(_("Sort games")); self.combo.connect("changed",self.change_sort); toolbar.pack_end(self.combo,False,False,0)
        self.list=Gtk.ListBox(); self.list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.grid=Gtk.FlowBox(); self.grid.set_selection_mode(Gtk.SelectionMode.SINGLE); self.grid.set_max_children_per_line(6); self.grid.set_min_children_per_line(1); self.grid.set_row_spacing(4); self.grid.set_column_spacing(4); self.grid.set_margin_top(4); self.grid.set_margin_bottom(4); self.grid.set_margin_start(4); self.grid.set_margin_end(4)
        # Activation on double-click (or Enter); a single click only selects
        self.grid.set_activate_on_single_click(False)
        self.grid.connect("child-activated",self.activate_cover)
        css=Gtk.CssProvider()
        css.load_from_data(b"""
        flowboxchild {
            padding: 5px 0px;
            margin: 0px;
        }
        flowboxchild:selected {
            outline-offset: 0px;
        }
        """)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.stack=Gtk.Stack(); self.stack.add_named(self.list,"list"); self.stack.add_named(self.grid,"grid")
        scroll=Gtk.ScrolledWindow(); scroll.add(self.stack); root.pack_start(scroll,True,True,0)
        self.refresh(); self.show_all()
    def change_sort(self,c):
        self.sort_key=SORT_KEYS[c.get_active()]; self.refresh()
    def set_view(self, mode):
        self.view_mode=mode; self.stack.set_visible_child_name(mode); self.refresh()
    def change_zoom(self, combo):
        self.zoom=ZOOM_NAMES[combo.get_active_text()]
        self.refresh()
    def open_options(self, parent=None):
        d=OptionsDialog(parent or self,self.settings)
        if d.run()==Gtk.ResponseType.OK:
            self.settings=d.get_settings()
            try: save_settings(self.settings)
            except Exception as e:
                md=Gtk.MessageDialog(transient_for=d,flags=0,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.OK,text=str(e)); md.run(); md.destroy()
            # Apply the chosen zoom right away (triggers a refresh if it changed)
            self.zoom_combo.set_active(ZOOM_LEVELS.index(self.settings["zoom"]))
        d.destroy()
    def sizes(self):
        # (list cover width, grid cover width)
        return {"nano":(40,60),"tiny":(60,88),"mini":(80,115),"small":(90,130),"medium":(120,175),"large":(150,220)}[self.zoom]
    def cover_only(self):
        return self.zoom in COVER_ONLY_ZOOMS
    def activate_cover(self, grid, child):
        # In the other zoom levels, games are started with the "Run" button
        if self.cover_only(): self.launch(None,child.game)
    def load_cover(self, path, size):
        try:
            pb=GdkPixbuf.Pixbuf.new_from_file(os.path.expanduser(path))
            w,h=pb.get_width(),pb.get_height()
            scale=min(float(size)/w, float(size)/h)
            nw=max(1,int(w*scale)); nh=max(1,int(h*scale))
            return pb.scale_simple(nw,nh,GdkPixbuf.InterpType.BILINEAR)
        except Exception:
            return None
    def grid_title(self, name):
        name = name or _("Untitled")
        return "\n".join(name[i:i+20] for i in range(0, len(name), 20))

    def selected(self):
        row = self.list.get_selected_row() if self.view_mode == "list" else self.grid.get_selected_children()[0] if self.grid.get_selected_children() else None
        return row.game if row else None
    def refresh(self):
        for r in self.list.get_children(): self.list.remove(r)
        for r in self.grid.get_children(): self.grid.remove(r)
        list_px, grid_px = self.sizes()
        cover_only = self.cover_only()
        # Small covers: as many per line as the window allows, rows packed at the top
        self.grid.set_max_children_per_line(100 if cover_only else 6)
        self.grid.set_valign(Gtk.Align.START if cover_only else Gtk.Align.FILL)
        q=self.search.get_text().lower()
        games=[g for g in self.games if q in g.get("name","").lower() or q in g.get("type","").lower()]
        games.sort(key=lambda g:g.get(self.sort_key,"").lower() if isinstance(g.get(self.sort_key,""),str) else g.get(self.sort_key,0))
        for g in games:
            if self.view_mode == "list":
                row=Gtk.ListBoxRow(); row.game=g
                h=Gtk.Box(spacing=12,margin=4 if cover_only else 8)
                cover_w, cover_h = list_px, int(list_px * 1.45)
                frame=Gtk.Box()
                frame.set_size_request(cover_w, cover_h)
                img=Gtk.Image()
                if g.get("cover") and os.path.exists(os.path.expanduser(g["cover"])):
                    pb=GdkPixbuf.Pixbuf.new_from_file(os.path.expanduser(g["cover"]))
                    scale=min(float(cover_w)/pb.get_width(), float(cover_h)/pb.get_height())
                    nw=max(1,int(pb.get_width()*scale)); nh=max(1,int(pb.get_height()*scale))
                    _center_add(frame,Gtk.Image.new_from_pixbuf(pb.scale_simple(nw,nh,GdkPixbuf.InterpType.BILINEAR)))
                else:
                    img.set_from_icon_name("applications-games",Gtk.IconSize.DIALOG)
                    if cover_only: img.set_pixel_size(min(48,cover_w))
                    _center_add(frame,img)
                h.pack_start(frame,False,False,0)

                info=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=0 if cover_only else 4)
                info.set_valign(Gtk.Align.CENTER if cover_only else Gtk.Align.FILL)
                info.set_size_request(0,-1 if cover_only else cover_h)
                info.pack_start(Gtk.Label(label=g.get("name") or _("Untitled"),xalign=0),False,False,0)
                info.pack_start(Gtk.Label(label=g.get("type",""),xalign=0),False,False,0)

                desc=Gtk.Label(label=g.get("comment",""),xalign=0)
                desc.set_max_width_chars(60)
                desc.set_valign(Gtk.Align.START)
                if cover_only:
                    # Compact rows: comment on one truncated line at 50%, tooltip only at 33%
                    comment=g.get("comment","")
                    desc.set_text(" ".join(comment.split()))
                    desc.set_ellipsize(Pango.EllipsizeMode.END)
                    if comment: row.set_tooltip_text(comment)
                    if self.zoom=="mini" and comment: info.pack_start(desc,False,False,0)
                else:
                    desc.set_line_wrap(True)
                    info.pack_start(desc,True,True,0)
                h.pack_start(info,True,True,8)

                run_area=Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                run_area.set_size_request(110,cover_h)
                run_area.set_valign(Gtk.Align.FILL)

                b=Gtk.Button(label=_("Run"))
                b.connect("clicked",self.launch,g)
                b.set_halign(Gtk.Align.CENTER)
                b.set_valign(Gtk.Align.CENTER)
                run_area.pack_start(b,True,True,0)

                separator=Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
                h.pack_start(separator,False,False,8)
                h.pack_start(run_area,False,False,0)

                row.add(h); self.list.add(row)
            else:
                child=Gtk.FlowBoxChild(); child.game=g
                child.set_halign(Gtk.Align.FILL)
                child.set_valign(Gtk.Align.START)
                child.set_margin_top(0); child.set_margin_bottom(0)
                child.set_margin_start(0); child.set_margin_end(0)
                box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=5)
                box.set_halign(Gtk.Align.CENTER)
                box.set_valign(Gtk.Align.START)
                img=Gtk.Image()
                cover_path=os.path.expanduser(g.get("cover","")) if g.get("cover") else ""
                if cover_path and os.path.exists(cover_path):
                    pb=GdkPixbuf.Pixbuf.new_from_file(cover_path)
                    box_w, box_h = grid_px, int(grid_px * 1.45)
                    scale=min(float(box_w)/pb.get_width(), float(box_h)/pb.get_height())
                    nw=max(1,int(pb.get_width()*scale)); nh=max(1,int(pb.get_height()*scale))
                    scaled=pb.scale_simple(nw,nh,GdkPixbuf.InterpType.BILINEAR)
                    frame=Gtk.Box()
                    frame.set_size_request(box_w, box_h)
                    _center_add(frame,Gtk.Image.new_from_pixbuf(scaled))
                    box.pack_start(frame,False,False,0)
                    child.set_size_request(box_w+8,-1)
                else:
                    box_w, box_h = grid_px, int(grid_px * 1.45)
                    frame=Gtk.Box()
                    frame.set_size_request(box_w, box_h)
                    img.set_from_icon_name("applications-games",Gtk.IconSize.DIALOG)
                    if cover_only: img.set_pixel_size(min(48,box_w))
                    _center_add(frame,img)
                    box.pack_start(frame,False,False,0)
                    child.set_size_request(box_w+8,-1)
                if cover_only:
                    child.set_tooltip_text(g.get("name") or _("Untitled"))
                    child.add(box); self.grid.add(child)
                    continue
                title=Gtk.Label(label=self.grid_title(g.get("name") or _("Untitled")),xalign=0.5)
                title.set_line_wrap(False)
                title.set_justify(Gtk.Justification.CENTER)
                title.set_max_width_chars(20)
                title.set_width_chars(20)
                box.pack_start(title,False,False,0)
                b=Gtk.Button(label=_("Run")); b.connect("clicked",self.launch,g); box.pack_start(b,False,False,0); child.add(box); self.grid.add(child)
        self.list.show_all(); self.grid.show_all(); self.stack.set_visible_child_name(self.view_mode)
    def create_prefix(self,g):
        try: ensure_proton_prefix(g["command"],g.get("prefix"))
        except OSError: pass   # reported by launch()
    def add_game(self,*args):
        d=GameDialog(self); r=d.run()
        if r==Gtk.ResponseType.OK:
            g=d.get_game(); self.create_prefix(g); g["id"]=len(self.games)+1; self.games.append(g); save_games(self.games); self.refresh()
        d.destroy()
    def edit_game(self,*args):
        g=self.selected()
        if not g:return
        d=GameDialog(self,g); r=d.run()
        if r==Gtk.ResponseType.OK: g.update(d.get_game()); self.create_prefix(g); save_games(self.games); self.refresh()
        d.destroy()
    def delete_game(self,*args):
        g=self.selected()
        if not g:
            return
        md=Gtk.MessageDialog(transient_for=self,flags=0,message_type=Gtk.MessageType.WARNING,
                             buttons=Gtk.ButtonsType.NONE,text=_("Remove game?"))
        md.format_secondary_text(_('Are you sure you want to remove "%s"?') % (g.get("name") or _("Untitled")))
        md.add_button(Gtk.STOCK_CANCEL,Gtk.ResponseType.CANCEL)
        md.add_button(Gtk.STOCK_REMOVE,Gtk.ResponseType.OK)
        response=md.run()
        md.destroy()
        if response == Gtk.ResponseType.OK:
            self.games.remove(g)
            save_games(self.games)
            self.refresh()
    def launch(self,button,g):
        cmd=g.get("command") or self.settings["command"]
        steam=bool(STEAM_RE.search(cmd))
        prefix="" if steam else g.get("prefix") or self.settings["prefix"]
        env=os.environ.copy()
        if prefix: env["WINEPREFIX"]=os.path.expanduser(prefix)
        try:
            if "rungameid/GAMEID" in cmd: raise RuntimeError(_("Replace GAMEID in the command with the game's Steam ID."))
            ensure_proton_prefix(cmd,prefix)   # recreate it if it has been deleted
            if g.get("debug"):
                argv=terminal_command(cmd,prefix)
                if not argv: raise RuntimeError(_("No supported terminal emulator found (tried: %s).") % ", ".join(t[0] for t in TERMINALS))
                subprocess.Popen(argv,env=env,start_new_session=True)
            else:
                subprocess.Popen(cmd,shell=True,env=env,start_new_session=True)
        except Exception as e:
            md=Gtk.MessageDialog(transient_for=self,flags=0,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.OK,text=str(e)); md.run(); md.destroy()

if __name__=="__main__": set_app_icon(); MainWindow(); Gtk.main()
