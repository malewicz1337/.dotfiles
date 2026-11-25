# The Configuration Abyss

Personal, macOS and Arch Linux dotfiles. The repository is the source of truth; managed files under `$HOME` are symlinks except OMP's explicitly synchronized `mcp.json`. Arch uses Ghostty with the existing Aura artwork configuration and a compact Nord-themed Fish, Waybar, Fuzzel, and Mako desktop; Hyprland remains independently configured.

## Requirements

### macOS

Apple Silicon, macOS 13+, Xcode Command Line Tools, and Homebrew:

```bash
xcode-select --install
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
eval "$(/opt/homebrew/bin/brew shellenv)"
```

### Linux

On Arch, use native packages (no Homebrew or AUR helper required for the base):

```bash
sudo pacman -Syu --needed \
  base-devel git curl unzip vim bat eza fd fish fnm fzf github-cli \
  git-delta lazygit neovim ripgrep starship tmux zoxide \
  wl-clipboard trash-cli ghostty otf-monaspace-nerd tree-sitter-cli
fnm install --lts
fnm default lts-latest
```

The locked Neovim plugins require Neovim 0.12+ and tree-sitter CLI 0.26.1+.

For other Linux distributions using Homebrew:


Install Homebrew's build prerequisites. Debian/Ubuntu example:

```bash
sudo apt-get update
sudo apt-get install -y build-essential procps curl file git
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv)"
```

Use equivalent prerequisite packages on other distributions.

### Common command-line packages (Homebrew)

```bash
brew install \
  bat eza fd fish fnm fzf gh git-delta lazygit \
  neovim ripgrep starship tmux vim
fnm install --lts
fnm default lts-latest
```

These provide the configured shell, editors, prompt, Git tooling, fuzzy search, Telescope search, previews, aliases, tmux, and Node/npm for Neovim's web tooling. Git and `make` are also required; Xcode CLT provides them on macOS, and the Linux prerequisites provide them on Linux.

### macOS applications

```bash
brew install --cask font-monaspice-nerd-font ghostty vscodium
brew install --cask nikitabobko/tap/aerospace
```

Ghostty uses `MonaspiceNe Nerd Font Mono`. VSCodium provides the Fish `code` alias.

## Install

```bash
export DOTFILES="$HOME/.dotfiles"
git clone https://github.com/malewicz1337/.dotfiles.git "$DOTFILES"
mkdir -p "$HOME/.config" "$HOME/.config/git"
```

Back up existing targets first. `ln -s` intentionally refuses to overwrite them.

### Common links: macOS and Linux

```bash
ln -s "$DOTFILES/.config/fish" "$HOME/.config/fish"
ln -s "$DOTFILES/.config/nvim" "$HOME/.config/nvim"
ln -s "$DOTFILES/.config/starship" "$HOME/.config/starship"
ln -s "$DOTFILES/.config/git/ignore" "$HOME/.config/git/ignore"

for file in .bash_profile .bashrc .gitconfig .hushlogin .profile .tmux.conf .vimrc; do
  ln -s "$DOTFILES/$file" "$HOME/$file"
done
```

### Additional macOS links

```bash
ln -s "$DOTFILES/.config/aerospace" "$HOME/.config/aerospace"
ln -s "$DOTFILES/.config/ghostty" "$HOME/.config/ghostty"
```

AeroSpace is macOS-specific. Ghostty's configuration is shared between macOS and Linux; platform-specific options are retained where supported. The retained WezTerm configuration is optional and not linked by default.

### OMP configuration

Install OMP separately; this setup was verified with 18.13.2. `.omp/agent/` contains persisted settings, keybindings, global and conditional rules, six custom commands, thirteen allowlisted native skills with their support files, the `/yolo` extension, and MCP definitions.

Keep `~/.omp/agent` as a real directory. Link only `config.yml`, `keybindings.yml`, `RULES.md`, `rules`, `commands`, `skills`, and `extensions` to their counterparts in this checkout. Review existing entries before replacing them; never replace the entire agent directory or point `PI_CODING_AGENT_DIR` at the repository. Credentials, sessions, databases, and runtime caches remain machine-local.

Keep `~/.omp/agent/mcp.json` as a regular copy of the tracked file: OMP's atomic MCP writer would replace a symlink. Stop other OMP sessions before replacing configuration. After changing MCP settings, review the live file for secrets before copying it back into this checkout. Settings saved through the `config.yml` symlink modify the checkout directly.

Context7 requires the local `CONTEXT7_API_KEY` environment variable; the repository contains only an environment lookup, not the key. Other MCP servers are disabled by default. Authenticate model providers and configure SSH identities separately on each machine.

Restart OMP after installation to reload rules, skills, commands, extensions, and keybindings. Verify the import with `omp skill list --json`, `omp config get modelRoles --json`, and `omp config get theme.dark --json`. Preserve skill support files, licenses, and provenance manifests.

## Optional Kitty configuration

```bash
ln -s "$DOTFILES/.config/kitty" "$HOME/.config/kitty"
```

Ghostty is the default terminal. Kitty remains installed for existing sessions and optional manual use; it is no longer selected by the configured default launchers. Do not link AeroSpace on Linux. Kitty loads the witch background directly from `~/.dotfiles/.config/ghostty/backgrounds/witch.png`; if cloning elsewhere, adjust that image path.

Kitty uses MonaspiceNe ExtraLight at 12pt, Nord colors matching Starship and Fish, an aspect-preserving fill image with a 90% background tint, zero padding/margins/split borders, and a steady block cursor. Fish keeps the block cursor in every mode; applications can still override the cursor shape. The block fills a character cell, so its size follows the font rather than the system pointer size. `background_tint_gaps 1.0` keeps gap tint consistent with terminal content; `cscaled` crops rather than distorts the image. Selection uses `#d8dee9` on `#434c5e` (6.39:1 contrast). Ctrl+p/n send word-navigation sequences; Ctrl+semicolon sends F15 for Neovim's window-right mapping. Super shortcuts remain owned by Hyprland. Inactive pane text fading approximates Ghostty's split opacity; macOS window/update settings do not transfer.

Kitty font size shortcuts: Ctrl+- decreases by 1pt; Ctrl+= or Ctrl++ increases by 1pt in the current terminal window. The configured starting size remains 12pt.

Fish explicitly colors commands, errors, quotes, comments, suggestions, search matches, and completion selection. Existing Fish sessions need a new shell or `source ~/.config/fish/config.fish` to pick up those changes. Kitty can reload with Ctrl+Shift+F5. Applications using their own true-color backgrounds, including Neovim cursor lines and TUI panels, still control those surfaces; no blanket transparency override is applied.

Fish selects platform-specific pnpm/Homebrew paths and uses its native clipboard helper. tmux discovers Fish and uses `wl-copy` on Wayland or `pbcopy` on macOS. Bash preserves `~/.local/bin` for OMP; Cargo initialization is optional. Neovim resolves its Oil checkout and CSharpier from home-relative paths.

VSCodium is optional; the Fish `code` alias is defined only when `codium` is installed. Keep existing terminal and compositor configurations backed up before linking.

## Ghostty on Linux

Install the native Arch package, then link the existing configuration directory:

```bash
sudo pacman -S --needed ghostty
ln -s "$DOTFILES/.config/ghostty" "$HOME/.config/ghostty"
```

The link is already present on this machine. The shared configuration retains Aura and uses the bundled 1920×1080 Frieren image at `.config/ghostty/backgrounds/frieren.jpg`, with aspect-preserving cover, and sets MonaspiceNe Medium to 20pt. The original wallpaper at `~/Pictures/Wallpapers/frieren.jpg` is unchanged. Window decorations and padding are disabled. `background-opacity = 1` makes the terminal fully opaque, without blur. `background-image-opacity = 0.2` blends 20% artwork with 80% of the dark background color; increasing image opacity makes the artwork stronger, not the tint darker. Reload with Ctrl+Shift+, after changing it. The steady block cursor is retained by disabling shell integration's beam-cursor override. Ctrl+semicolon sends F15, matching Neovim's existing mapping.

Ghostty hides its scrollbar with `scrollbar = never`; scrolling remains available and both terminal padding values stay at zero. Window spacing and rounding are configured independently in Hyprland as described below.

From Fish, `crt` opens a separate green-on-black Ghostty terminal with static scanlines. It does not change the default Ghostty profile or run at shell startup.

Ghostty 1.4.0-arch1 is installed and its configuration validates without errors. Super+Enter uses `ghostty +new-window --working-directory=home` to bypass repeated GTK initialization through native D-Bus activation. The packaged `app-com.mitchellh.ghostty.service` handles cold starts; Ghostty remains resident after its last window closes (`quit-after-last-window-closed = false`), trading idle memory for faster reopening. The machine-local Hyprland configuration disables animations only for Ghostty. Fuzzel's terminal applications and Thunar's existing Open Terminal Here action still launch Ghostty. Hyprland and Fish export `TERMINAL=ghostty`; Thunar's action is `ghostty --working-directory=%f`, preserving the selected directory, including paths with spaces.

Native Ghostty launches, tiled windows, a Fuzzel-launched `btop`, directory handling, background transparency, and the steady block cursor were checked on the actual desktop. Existing Kitty sessions are not closed or migrated. Ghostty reloads configuration with Ctrl+Shift+,; copy/paste remain Ctrl+Shift+C/V. The visible outlines around OMP or other TUI panels are application-drawn text, not compositor borders; terminal opacity cannot remove those glyphs.

Fish initializes Starship directly with `starship init fish --print-full-init | source`, avoiding the extra launcher and temporary-file round trip. Atuin, fzf, fnm, zoxide, and vi bindings remain enabled.

The pre-change Ghostty, Hyprland, Waybar, Fuzzel, Fish, Thunar action, and README files are backed up under `~/.local/state/desktop-backups/20261028-ghostty/`. Thunar's `uca.xml` is machine-local, not linked from this checkout; set the action above when replicating the setup elsewhere.

## Arch Linux / Desktop

The desktop configuration uses installed applications, not the Omarchy installer or its shell:

```bash
sudo pacman -S --needed waybar playerctl python-gobject gtk-layer-shell python-pillow python-cairo grim slurp wl-clipboard fuzzel mako libnotify brightnessctl wireplumber libpulse upower awww networkmanager nm-connection-editor bluez blueman cliphist hypridle hyprlock hyprsunset hyprpicker
mkdir -p "$HOME/.local/share/applications"
"$DOTFILES/.config/waypaper/sync-appearance" --init
ln -s "$DOTFILES/.config/waypaper/desktop-theme.desktop" "$HOME/.local/share/applications/"
ln -s "$DOTFILES/.config/waybar" "$HOME/.config/waybar"
ln -s "$DOTFILES"/.config/waybar/waybar-{wifi,bluetooth,audio,battery,notifications}.desktop "$HOME/.local/share/applications/"
ln -s "$DOTFILES/.config/fuzzel" "$HOME/.config/fuzzel"
ln -s "$DOTFILES/.config/mako" "$HOME/.config/mako"
```

Waybar uses three borderless floating panels: workspaces, CPU, and RAM on the left; the clock in the center; Wi-Fi, Bluetooth, media, volume, battery, and tray on the right. CPU and RAM refresh every five seconds. The active workspace has a theme-accent underline; Fuzzel keeps its filled selection. The media title disappears after five minutes without playback and returns when playback resumes; the volume control stays visible. Click the title to play/pause or right-click for the next track. Mako notifications appear as rounded cards in the bottom-left and remain clickable while a Waybar pane is open. Ordinary cards are borderless; critical ones have an error-colored outline and remain visible until dismissed.

Right-click the clock, or choose **Notification Drawer** from `Super+Space`, for recent notifications grouped by app. The drawer reads Mako's active list and up to 25 history entries from memory; it writes no separate log. **Do Not Disturb** hides ordinary popups without clearing them. Critical notifications and hardware meters still appear; hardware meters never enter the drawer. Left-clicking the clock still opens the calendar.

Click **Wi-Fi** to scan or switch networks. Saved networks connect directly; new personal networks ask for the password inline. New enterprise networks open NetworkManager's connection editor for identity and certificate settings. Click **Bluetooth** for power, discovery, pairing, and connecting or disconnecting a device. Confirm matching codes only after checking the other device. Dismissing the card cancels unanswered prompts and releases its discovery session; opening either card does not toggle its radio.

The indicators remain clickable when off. For keyboard access, launch **Wi-Fi Networks** or **Bluetooth Devices** from `Super+Space`. Tab between controls; Enter submits a password. Click the same indicator again, press Escape, or click outside to dismiss; click the other indicator to switch cards. Both use Now Playing's GTK layer-shell presentation and the generated desktop palette. NetworkManager owns saved Wi-Fi credentials and BlueZ owns pairing records.

Right-click the **volume** indicator to open **Audio Routing** and choose the default output or microphone, including available ports on the same device. WirePlumber decides which running streams follow the default; changing input can affect active recordings. Left-click still mutes and scrolling still adjusts volume. Click **battery** for charge, power state, watts, estimated time to full/empty, and battery health where UPower reports them. Both cards are also available in `Super+Space` as **Audio Routing** and **Battery Details**.

The bar starts hidden and overlays windows without reserving screen space. In this machine's `~/.config/hypr/hyprland.lua`, a 100ms timer reveals the bar at the top 2 logical pixels of `eDP-1` or while a Waybar panel (calendar, device card, notification drawer, or Now Playing) is open. Once the pointer is outside the bar and the last panel closes, it waits 1.5 seconds before hiding. Returning to the bar cancels the countdown. Native tray menus get the same grace period but do not pin the bar. The `invisible` mode disables input and lets CSS fade the panels out over 200ms. Restart `waybar.service` to apply Waybar configuration changes, since `SIGUSR2` is assigned to hide.

Click the clock to browse the month. Arrow keys, month arrows, and **Today** move the selection without creating notes. Click a date or press **Enter** on it to open its Obsidian planner; Escape, the clock, or the backdrop dismisses the picker. Each day links to the week planner and leaves space for notes below the schedule. Reopening a day preserves your writing.

**Local planner setup:** Install `obsidian`, open `~/Documents/Obsidian Vault` as a vault, and enable the community plugin [Full Calendar Remastered](https://github.com/obsidian-full-calendar-remastered/plugin-full-calendar/releases/tag/0.13.7) (tested version: `0.13.7`). Create `Calendar/Days/` and `Calendar/Events/` at the vault root, alongside—not inside—`git-vault/`. In the plugin settings add a **Full Note** calendar named **Personal** backed by `Calendar/Events/` and use it for new events. Do not select the *Daily Note* calendar type: it does not support repeating events. No Google account or remote calendar is needed.

In the plugin settings enable **Live Preview** for embedded calendars. Link `.config/obsidian/snippets/calendar-time-grid.css` from this checkout into the vault's `.obsidian/snippets/` and enable **calendar-time-grid** under **Appearance → CSS snippets**. This keeps the hourly rows visible in the embedded day and week grids.

Create `Calendar/Planner.md` with the following week view. Waybar opens `Calendar/Days/YYYY-MM-DD.md` through the `obsidian://` handler, creating it with a date-specific view on first activation. Day and week views both use the same event notes; edit a series or move one occurrence in Obsidian. The regular journal and its template are separate.

````markdown
```fc-calendar
view: timeGridWeek
defaultDate: today
weather: false
```
````

On this machine, `~/.config/hypr/hyprland.lua` uses `gaps_in = 1`, `gaps_out = 0`, `border_size = 0`, `rounding = 6`, disabled blur/shadows, and active/inactive opacity `1.0`. Inner gaps contribute on both adjoining edges. This machine-local file is not installed by the repository links.

Windows, including Ghostty, open in place from 98% scale over 70ms, fading in over the first 50ms. Other tiles settle into the new layout over 100ms. Closing still shrinks the window toward 94% with a 120ms fade. Native modals and the GTK portal file chooser use 88% scale instead; workspace and layer animations are unchanged.

Mouse and touchpad `scroll_factor` are each `0.25`, down from `1.0`; terminal-specific scroll multipliers remain unchanged to avoid compounding the reduction. Hyprland sets `HYPRCURSOR_SIZE` and `XCURSOR_SIZE` to `16`, down from `24`, without changing the default cursor theme. GTK's corresponding setting is `gsettings set org.gnome.desktop.interface cursor-size 16`. Apply the compositor pointer immediately with `hyprctl setcursor default 16`; already-running applications may need reopening to inherit cursor environment changes.

The pre-adjustment Kitty, Fish, Hyprland, and README files are saved in `~/.local/state/desktop-backups/20261028-input/`. To undo only the cursor/scroll adjustment, restore those files to their original paths, set GTK cursor size back to `24`, reload Hyprland, run `hyprctl setcursor default 24`, and reload Kitty. Update the activation environment to match with `env HYPRCURSOR_SIZE=24 XCURSOR_SIZE=24 dbus-update-activation-environment --systemd HYPRCURSOR_SIZE XCURSOR_SIZE`, then reopen affected applications.

Bind the volume and display-brightness keys in `~/.config/hypr/hyprland.lua` to `~/.config/mako/hardware-meter volume up|down|mute` and `~/.config/mako/hardware-meter brightness up|down`. Keep repeat enabled for up/down only. Both controls update one themed top-center meter below Waybar in 5% steps; mute shows an empty meter. It clears after 1.2 seconds and is not saved to notification history.

Bind `SUPER + ALT + M` to `python3 -B ~/.config/waybar/now-playing.py` in the machine-local Hyprland config. The card follows the same active MPRIS player as Waybar. While it is open and playing, the accent waveform shows the **default audio output mix**, not an individual app or microphone. It follows output changes, saves no audio, and stops on pause, close, or disabled GTK animations. Local cover art colors the play/pause button. Tab through available controls and press Space to activate. Escape, the shortcut, or a click outside closes the card without changing playback.

### Desktop tools and window controls

| Shortcut | Action |
| --- | --- |
| Super+Space | Launch apps with the larger icons and text in `~/.config/fuzzel/apps.ini`; browse immediately or type to filter |
| Super+Space → Desktop Theme | Choose Wallpaper, Nord, Gruvbox Dark, or Catppuccin Mocha |
| Super+Ctrl+W | Open the wallpaper carousel |
| Super+Ctrl+Enter | Open native Bash in Ghostty with the full-size Arch logo, live system info, and the stock Arch prompt |
| Super+Ctrl+M | Open Matrix Rain in a borderless Ghostty window; `q` exits |
| Super+Alt+M | Toggle the Now Playing card on the focused monitor |
| Super+Ctrl+V | Search clipboard history; Enter restores an item, then paste |
| Super+Ctrl+L | Lock the session |
| Super+Ctrl+N | Toggle night light |
| Super+Ctrl+P | Preview screen effects; Enter keeps, Escape cancels |
| Print | Select a screen region; copy or reveal the saved PNG from its preview |
| Super+Print | Pick a colour and copy its hex code |
| Alt+C / Alt+V | Copy / paste; terminal-aware in Ghostty and Kitty |
| Super+F | Toggle fullscreen |
| Super+M | Toggle maximized mode, retaining the bar |
| Super+T | Leave fullscreen/maximized/floating mode and return to tiling |
| Super+Tab / Super+Shift+Tab | Cycle windows forward/backward |
| Super+J / Super+K / Super+L / Super+; | Focus left / down / up / right |
| Super+1–9 | Switch desktop |
| Super+Shift+1–9 | Move the focused window to a desktop |
| Super+H | Switch to normal workspace H, hidden from Waybar |
| Super+Shift+H | Move the focused window to H and follow it |

Link `$DOTFILES/.config/hypr/screenshot-preview` into `~/.config/hypr/` and bind `Print` to `~/.config/hypr/screenshot-preview/capture`. Escape cancels region selection without saving. Each capture gets its own private PNG in the XDG Pictures directory (normally `~/Pictures`). The six-second preview offers **Copy**, **Annotate**, or **Open in Thunar**. In Annotate, select **Mask**, **Arrow**, or **Crop** and drag; **Ctrl+Z** undoes an edit. **Copy PNG** copies the flattened result, not the original. Escape or Cancel leaves the clipboard alone. The saved screenshot stays unmodified, including anything masked in the copy.

H uses the same window controls as numbered workspaces; it is not a special-workspace overlay. Waybar excludes only its button with `"ignore-workspaces": ["^H$"]`. The former `special:minimized` bindings are removed.

For two half-screen terminals, press Super+T, then Super+Enter to open another Ghostty window on the same desktop. A lone tiled window fills the usable desktop; that is not fullscreen. Ghostty's client-side maximize requests are suppressed so Hyprland owns tiling. Use Super+M to maximize and Super+F for fullscreen.

Bluetooth Manager opens in a centered 800×480 window with the installed Adwaita dark theme. `blueman-applet` starts with Hyprland and remains the agent for incoming pairing requests. Waybar hides only the `blueman` tray icon so it does not duplicate the Bluetooth indicator; no change to Blueman's plugin preferences is required.

To connect a device using the full manager, run `blueman-manager`. Enable Bluetooth if its switch is off, put the device into pairing mode, and click Search. Select the device, choose Pair from its context menu, confirm matching codes if prompted, then choose Connect. Trust the device only if you want to authorize future connections.

### Clipboard, locking, and night light

These integrations live in this machine's `~/.config/hypr/`, alongside its independently managed `hyprland.lua`; they are not installed by the dotfiles symlinks. The `hyprland.start` callback launches one `wl-paste --watch cliphist store` watcher with `umask 077` for private history storage, `hypridle`, and `hyprsunset`. Reloading Hyprland does not rerun that startup callback.

`clipboard-history` opens the existing Nord Fuzzel picker with searchable cliphist entries. Enter restores the selected text or image to the clipboard; Escape leaves the clipboard unchanged. History persists on disk and may contain sensitive copied content; `cliphist wipe` clears it. Alt+C/V send Ctrl+Shift+C/V to Ghostty and Kitty, and Ctrl+C/V to other applications. Terminal copy requires a selection. These global bindings override applications' Alt+C/V actions; Ctrl+C and Super+V's floating-window toggle are unchanged.

`hypridle.conf` locks after 300 seconds of idle time and requests a lock before suspend, holding the sleep inhibitor until the Wayland session is locked. Application idle inhibitors are respected, including OMP's while working. Keep authentication and general settings in the machine-local `hyprlock.conf`; source `~/.config/hypr/lock-layout.conf` for the stacked 12-hour clock, date, and password field. No unlock grace period, automatic suspend, or brightness changes are added.

`hyprsunset.conf` uses unmodified colours from 07:00 and 4000K from 20:00, in local time. Super+Ctrl+N toggles between 4000K and unmodified colours until the next scheduled profile. Super+Print launches `hyprpicker --autocopy`; click to copy a hex colour or press Escape to cancel.

Link `$DOTFILES/.config/hypr/effects` to `~/.config/hypr/effects` and add `require("effects.config")` after your base decoration settings. Moonlight cools and desaturates colors; Ink uses warm paper tones; Matte lifts blacks and mutes highlights. Focus dims inactive windows without a color filter. Normal removes the picker effect without changing night light.

In the effects carousel, the sun is Normal, the moon is Moonlight, the pen is Ink, the camera is Matte, and the focus frame is Focus. The film icon is Cinema (teal shadows and warm highlights), the terminal is Phosphor (steady amber monochrome), and the heart is Rose (dusty rose shadows and cream highlights). Scroll, use the arrow keys, or click a card to preview; only Enter saves. Escape or a backdrop click cancels.

Live checks exercised searchable history selection/cancellation, GUI and Ghostty Alt+C/V, repeated night-light toggles, colour selection/copying, and the lock shortcut. An accelerated idle check reached the Wayland locked state; the production daemon was restored with its five-minute timeout and normal inhibitors. Suspend/resume and a fresh login were not exercised. Pre-change Hyprland configuration and README are backed up under `~/.local/state/desktop-backups/20261028-clipboard-lock/`.

### Desktop files and folders

The desktop is wallpaper-only: the machine-local Hyprland configuration no longer starts PCManFM-Qt or creates a desktop-icon layer. `~/Desktop` and its project files remain intact and accessible in Thunar. PCManFM-Qt remains installed but is not started; its retained profile is inactive. Existing Home and Trash shortcut files now launch Thunar.

Super+E opens Thunar. Directory associations and the installed `org.freedesktop.FileManager1` D-Bus service route folder opening and Show in Folder requests to Thunar:

```bash
sudo pacman -S --needed tumbler
xdg-mime default thunar.desktop inode/directory
gsettings set org.gnome.desktop.interface gtk-theme Adwaita
gsettings set org.gnome.desktop.interface icon-theme Papirus-Dark
gsettings set org.gnome.desktop.interface color-scheme prefer-dark
xfconf-query -c thunar -p /default-view -n -t string -s ThunarDetailsView
xfconf-query -c thunar -p /last-view -n -t string -s ThunarDetailsView
xfconf-query -c thunar -p /last-icon-view-zoom-level -n -t string -s THUNAR_ZOOM_LEVEL_150_PERCENT
xfconf-query -c thunar -p /last-statusbar-visible -n -t bool -s false
xfconf-query -c thunar -p /misc-thumbnail-mode -n -t string -s THUNAR_THUMBNAIL_MODE_ONLY_LOCAL
xfconf-query -c thunar -p /last-menubar-visible -n -t bool -s false
```

The machine-local `~/.config/gtk-3.0/settings.ini` sets `gtk-application-prefer-dark-theme=true` under `[Settings]`, selecting GTK 3's built-in Adwaita dark variant without an additional theme package. GTK's `prefer-dark` color-scheme setting alone does not select that GTK 3 variant. Papirus-Dark is already installed. Blueman and Waypaper inherit these settings rather than using per-command theme overrides.

Thunar defaults to detailed list view with the bottom status bar hidden. Icon view retains its 150% zoom. Local files use Tumbler previews when their format is supported; remote folders do not request thumbnails. The menu bar stays hidden; Ctrl+M restores it. Home, Desktop, Recent and Trash remain in the sidebar, with Downloads and Pictures bookmarked in the machine-local `~/.config/gtk-3.0/bookmarks`. The auto-hidden panel, wallpaper controls and Ghostty artwork are unchanged.

**Quick Look.** In the file list, select one local file and press Space for a read-only image or text preview; Escape returns to the same row. Text entry and existing folder actions keep their shortcuts. Link `$DOTFILES/.config/Thunar/quick-look` into `~/.config/Thunar/`. To reproduce the machine-local action, add this inside the existing `<actions>` in `~/.config/Thunar/uca.xml`, preserving other entries:

```xml
<action>
  <icon>document-preview</icon>
  <name>Quick Look</name>
  <unique-id>quick-look</unique-id>
  <command>exec "$HOME/.config/Thunar/quick-look/preview" %u</command>
  <description>Preview the selected file without opening it</description>
  <range>1-1</range>
  <patterns>*</patterns>
  <audio-files/><image-files/><other-files/><text-files/><video-files/>
</action>
```

Add `(gtk_accel_path "<Actions>/ThunarActions/uca-action-quick-look" "space")` to `~/.config/Thunar/accels.scm` with Thunar stopped. `%u` is a single, already shell-quoted URI; do not quote it again. Use a fresh Thunar process after installation. `Super+Space` still opens the application launcher.

For the centered floating preview on Hyprland, use `hl.window_rule({ match = { class = "^thunar-quick-look$" }, float = true, center = true })`. Quick Look reads up to 64 KiB of Unicode text or the first frame of a supported raster image (up to 24 MiB and 16 megapixels). It does not execute files, fetch remote URIs, or follow symbolic links.

**Thunar and Desktop Theme.** `sync-appearance` renders `thunar.css.in` to `~/.local/state/waypaper/appearance/thunar.css` for Wallpaper, Nord, Gruvbox Dark, and Catppuccin Mocha. Thunar's browsing area uses the theme base at 86% opacity; the sidebar and toolbar use its surface color at 92%. Only their backgrounds are translucent: filenames, icons, thumbnails, and selection highlights are not faded. The keyboard-focus outline and active-tab underline use the theme accent. Papirus-Dark, other GTK applications, and file dialogs keep their own styles.

With Waypaper linked as above, install the import without replacing an existing GTK stylesheet:

```bash
~/.config/waypaper/sync-appearance --init
mkdir -p ~/.config/gtk-3.0
# If gtk.css already exists, prepend the import from the tracked file instead.
ln -s "$DOTFILES/.config/gtk-3.0/gtk.css" ~/.config/gtk-3.0/gtk.css
xfconf-query -c thunar -p /misc-highlighting-enabled -n -t bool -s false
```

Thunar 4.20's **View → Show File Highlight** paints native selected rows over GTK styling. Turning it off allows themed selections and hides, but does not erase, per-file highlight colors. Theme switches never quit Thunar: both existing and newly opened windows in a running process retain their old palette. A fresh process picks up the change. To apply it immediately, **finish any transfers first**, then use `thunar -q` and reopen with Super+E.

To roll back, remove only this import (or unlink `gtk.css` if it is the link above) and restore **Show File Highlight**. If the preference was previously unset, `xfconf-query -c thunar -p /misc-highlighting-enabled -r` restores its native default.

Live checks covered dark Thunar rendering, directory opening, D-Bus ShowItems selection, Ctrl+M, Trash access and wallpaper restore/cycling. Restarting awww did not recreate desktop icons. All 67 files in `~/Desktop/oil-git.nvim` matched their pre-change hashes. A fresh login and removable-drive mounting were not exercised.

Pre-change files and preference values are saved under `~/.local/state/desktop-backups/minimal-20261028-193202/`. For rollback, restore only the affected configuration and launcher changes after reviewing intervening edits, restore the GSettings/Thunar values recorded in `preferences.json`, and remove the newly added GTK settings/bookmark files if still unchanged. Reload Hyprland and restart affected applications; restarting PCManFM-Qt's `hyprland` desktop profile restores icons. No project files were moved or deleted.

### Persistent desktop backgrounds

The wallpaper carousel opens on the saved image. Scrolling, Left/Right, or clicking a thumbnail previews it behind the strip without changing the desktop. Only Enter applies the selection through Waypaper. Escape or a backdrop click cancels. The carousel uses GTK 3, gtk-layer-shell, PyGObject, and Pillow. The original Waypaper settings window is still available by running `waypaper`.

Matrix Rain requires `cmatrix` on Ghostty's `PATH` (Arch package: `extra/cmatrix`).

Choose **Desktop Theme** from the app launcher. Wallpaper uses a muted accent from the displayed wallpaper; Nord, Gruvbox Dark, and Catppuccin Mocha keep fixed colors as wallpapers change. The Waypaper post-command updates `~/.local/state/waypaper/lock.jpg` and caches the wallpaper accent even in fixed themes. Switching back to Wallpaper uses that accent immediately. `theme.json` and the generated Waybar, Fuzzel, Mako, and Hyprlock palettes persist under `~/.local/state/waypaper/`. Ghostty and Neovim are independent. Run `~/.config/waypaper/sync-appearance` once to match an already-applied wallpaper. Keep the checkout directly under `$HOME` for Waybar's relative palette symlink.

Link `$DOTFILES/.config/hypr/lock-layout.conf` into `~/.config/hypr/` for the lock screen layout.

Install `awww` from the official Arch repositories. Waypaper 2.9 and its `python-screeninfo` and `python-imageio-ffmpeg` dependencies are AUR packages: build and install those two dependencies before Waypaper when using `makepkg -si` without an AUR helper. Their remaining dependencies are available through pacman. This machine uses awww 0.12.1, Waypaper 2.9, python-screeninfo 0.8.1, and python-imageio-ffmpeg 0.7.0.

```bash
ln -s "$DOTFILES/.config/waypaper" "$HOME/.config/waypaper"
mkdir -p "$HOME/Pictures/Wallpapers"
ln -s "$DOTFILES"/.config/waypaper/backgrounds/* \
  "$DOTFILES"/.config/ghostty/backgrounds/witch.png \
  "$DOTFILES"/.config/wezterm/frieren.jpg \
  "$DOTFILES"/.config/wezterm/cyberpunk.jpg \
  "$HOME/Pictures/Wallpapers/"
waypaper --folder "$HOME/Pictures/Wallpapers" \
  --wallpaper "$HOME/Pictures/Wallpapers/frieren.jpg"
```

`~/Pictures/Wallpapers/` is the browsable collection: existing images are linked rather than duplicated, alongside machine-local downloads. The retro, Neovim, and Kali desktop links are removed; their original terminal assets remain untouched. Keep the explicit links above instead of linking every WezTerm image. Add images directly to the collection. Preferences live in `~/.config/waypaper/config.ini`; the selected image, folder, backend, and monitor are saved separately in `~/.local/state/waypaper/state.ini`.

Keep `hl.exec_cmd("waypaper --restore")` in `hyprland.start`. Waypaper starts awww when needed and restores the saved selection. Bind Super+Ctrl+W to `~/.config/waypaper/pick-wallpaper` in the machine-local Hyprland configuration. Confirming a wallpaper uses a 350 ms crossfade instead of a directional wipe.

The two Nord assets come from [Omarchy revision aba49d22](https://github.com/omacom/omarchy/tree/aba49d22cf77b4a8fd1859c721d6bbc6e986a27e/themes/nord/backgrounds): `1-city-view.webp` and `0-black-moon.jpg`. The upstream license notice is retained in `.config/waypaper/LICENSE.omarchy`. Other artwork remains in its existing terminal configuration directory.

The following downloads are stored only in `~/Pictures/Wallpapers/`, not bundled in this repository. Each was cropped to 16:10 and downsampled without upscaling to the built-in display's native 2880×1800 resolution. Crops are centered except Rotterdam, which is top-aligned to preserve the roof. Source pages provide the originals; these local derivatives are not reproduced by the symlink setup above.

| Local filename | Original source and credit |
| --- | --- |
| `iceland-black-sand.jpg` | [Reynisfjara — Sydney Russakov](https://unsplash.com/photos/a-black-sand-beach-with-waves-coming-in-q6RB01YiAkk) |
| `swiss-mist.jpg` | [Swiss misty hills — Ricardo Gomez Angel](https://unsplash.com/photos/a-black-and-white-photo-of-a-mountain-covered-in-fog--9QcjZP-j7Q) |
| `dolomite-foggy-pines.jpg` | [Foggy pines — Vadim Sherbakov](https://unsplash.com/photos/green-trees-covering-with-fog-during-daytime-NQSWvyVRIJk), darkened to 87% brightness |
| `cansiglio-first-light.jpg` | [Foggy mountain range — Luca Cavallin](https://unsplash.com/photos/a-view-of-a-mountain-range-covered-in-fog-AvkE2aDr6cA), darkened to 87% brightness |
| `silver-fog-ridges.jpg` | [Monochrome mountain ridges — KC Shum](https://unsplash.com/photos/dramatic-black-and-white-mountains-with-low-lying-fog-uzITKrjKeBc) |
| `atacama-shadows.jpg` | [Atacama desert — Fernando Rodrigues](https://unsplash.com/photos/aerial-photography-of-desert-86FjM79tunk) |
| `rotterdam-concrete.jpg` | [Blakeburg, Rotterdam — Rowan Heuvel](https://unsplash.com/photos/modern-brutalist-building-with-geometric-facade-details-L1pwryldshI) |
| `cosmic-cliffs.jpg` | [Cosmic Cliffs, NIRCam — NASA, ESA, CSA, and STScI](https://esawebb.org/images/weic2205a/) |
| `cartwheel-galaxy.jpg` | [Cartwheel Galaxy — NASA, ESA, CSA, STScI](https://esawebb.org/images/weic2211a/) |
| `midnight-geometry.png` | [Clear: Midnight — Basic Apple Guy](https://basicappleguy.com/basicappleblog/clear-wallpapers), static Mac PNG |
| `water-ribbon.png` | [Elements: Water — Basic Apple Guy](https://basicappleguy.com/basicappleblog/elements), Mac PNG |

The landscape photographs use the [Unsplash License](https://unsplash.com/license). The two Webb images use [CC BY 4.0](https://esawebb.org/copyright/); retain their full credits and note the cropping/resizing when sharing. Basic Apple Guy provides the two artwork downloads free for wallpaper use; no broader redistribution license is assumed.

Pre-utility Hyprland, Waybar, and README files remain backed up in `~/.local/state/desktop-backups/20261028-utilities/`. Those snapshots predate the awww migration and refer to removed Hyprpaper configuration.

### Notification ownership and startup

Dunst and Mako both claim `org.freedesktop.Notifications`. Select Mako explicitly rather than running competing daemons. Back up any existing user activation override before creating this link:

```bash
mkdir -p "$HOME/.local/share/dbus-1/services"
ln -s /usr/share/dbus-1/services/fr.emersion.mako.service \
  "$HOME/.local/share/dbus-1/services/org.freedesktop.Notifications.service"
systemctl --user mask --now dunst.service
systemctl --user daemon-reload
busctl --user call org.freedesktop.DBus /org/freedesktop/DBus \
  org.freedesktop.DBus ReloadConfig
systemctl --user start mako.service
```

Keep `hl.exec_cmd("waybar")` and `hl.exec_cmd("systemctl --user start mako.service")` in the existing `hyprland.start` callback. Reloading Hyprland does not rerun startup callbacks; if Waybar is absent, start it once with `hyprctl eval 'hl.exec_cmd("waybar")'`. Mako can also start through D-Bus activation. The systemd user environment must contain the current `WAYLAND_DISPLAY`.

Validate with `hyprctl configerrors`, `fuzzel --check-config`, and `systemctl --user status mako.service`. Check the actual bar, launcher keyboard selection, normal/critical notifications, Kitty text selection, Fish completions, and image coverage in tiled, floating, and fullscreen windows. Notification D-Bus activation was exercised; a logout/login cycle was not performed.

### Roll back this machine's Nord change

The pre-change Kitty/Fish files, README, Hyprland file, and existing Kitty/Fish symlinks are preserved in `~/.local/state/desktop-backups/20261028-nord/`. Waybar/Fuzzel/Mako user configs and the notification activation override did not exist before this change. Review intervening edits before restoring files; unlink only the links created above.

```bash
backup="$HOME/.local/state/desktop-backups/20261028-nord"
cp "$backup/dotfiles/.config/kitty/kitty.conf" "$HOME/.dotfiles/.config/kitty/kitty.conf"
cp "$backup/dotfiles/.config/fish/config.fish" "$HOME/.dotfiles/.config/fish/config.fish"
cp "$backup/hyprland.lua" "$HOME/.config/hypr/hyprland.lua"
pkill -x waybar
systemctl --user stop mako.service
unlink "$HOME/.config/waybar"
unlink "$HOME/.config/fuzzel"
unlink "$HOME/.config/mako"
unlink "$HOME/.local/share/dbus-1/services/org.freedesktop.Notifications.service"
systemctl --user unmask dunst.service
systemctl --user daemon-reload
busctl --user call org.freedesktop.DBus /org/freedesktop/DBus \
  org.freedesktop.DBus ReloadConfig
systemctl --user start dunst.service
hyprctl reload
pkill -USR1 -x kitty
```

Open a new Fish shell afterward. The new desktop configuration sources remain in the checkout but are no longer linked. The previous README is available at `$backup/dotfiles/README.md`.

## Bootstrap

### Fish

Add Fish's absolute path to `/etc/shells`, then make it the login shell:

```bash
FISH="$(command -v fish)"
grep -qxF "$FISH" /etc/shells || echo "$FISH" | sudo tee -a /etc/shells
chsh -s "$FISH"
```

Two cleanup functions are available in Fish:

- `omp-nuke` stops supervised project and global OMP units across projects. It leaves session units and unsupervised processes running.
- `tmp-nuke` previews eligible entries in `/tmp` and requires `DELETE` to remove them. It skips entire trees containing foreign-owned entries, mounts, sockets, or recognized runtime directories. Other open files can still be deleted; close applications first.

### tmux

Install TPM, start tmux, then press `Ctrl-a` followed by `I`:

```bash
git clone https://github.com/tmux-plugins/tpm "$HOME/.tmux/plugins/tpm"
```

TPM installs `tmux-open`, `tmux-resurrect`, and `tmux-continuum`.

### Neovim

The Oil integration requires a local checkout:

```bash
git clone https://github.com/malewicz1337/oil-git.nvim.git "$HOME/Desktop/oil-git.nvim"
nvim
```

`lazy.nvim` installs plugins declared under `.config/nvim/lua/malewicz/plugins/`; exact revisions are in `lazy-lock.json`. Restore locked revisions instead of updating everything during initial setup:

```bash
fnm exec --using=default nvim --headless '+Lazy! restore' '+qall'
fnm exec --using=default nvim --headless '+MasonToolsInstallSync' '+qall'
```

Open Neovim and allow Mason and Tree-sitter installations to finish. Inspect `:Mason`, `:checkhealth`, and `:ConformInfo` before using a project.

Mason automatically requests only Lua, shell, and web tooling:

- Tools: `prettier`, `biome`, `eslint_d`, `stylelint`, `stylua`, `shfmt`.
- LSPs: `lua_ls`, `bashls`, `ts_ls`, `tailwindcss`, `svelte`, `html`, `cssls`, `jsonls`.

Other language configurations remain available, but their servers must be installed explicitly with Mason and their toolchains installed separately. Rust's language server is owned by rustaceanvim rather than Mason's automatic enable path. Go provides `gofmt`, Rust provides `rustfmt`, Elixir provides `mix`, Zig provides `zigfmt`, and .NET provides CSharpier:

```bash
dotnet tool install --global csharpier
```

## Optional integrations

Fish detects `zoxide` and adds conventional paths for asdf, Bun, pnpm, Cargo, .NET tools, Docker, and OMP. Install the optional shell helpers with:

```bash
brew install zoxide asdf
```

Optional WezTerm setup:

```bash
brew install --cask wezterm font-meslo-lg-nerd-font
ln -s "$DOTFILES/.config/wezterm" "$HOME/.config/wezterm"
```

## Portability and secrets

Review `.profile`, Fish, tmux, Neovim's local plugin path, CSharpier path, Git identity, and global ignores before using another machine. Use `$HOME` instead of account-specific absolute paths.

SSH keys, GitHub CLI credentials, OMP state, Docker credentials, and other authenticated state are intentionally excluded.

## Verify

```bash
fish -n "$HOME/.config/fish/config.fish"
nvim --headless '+qall'
vim -Nu "$HOME/.vimrc" -n -es -c 'qa!'
tmux -L dotfiles-smoke -f "$HOME/.tmux.conf" new-session -d
tmux -L dotfiles-smoke kill-server
TERM=xterm-256color STARSHIP_CONFIG="$HOME/.config/starship/starship.toml" starship prompt
git config --global user.name
```

On Arch/Wayland, also check the actual Kitty window, Fish's Ctrl+x Ctrl+c clipboard binding, tmux copy-mode `y`, Neovim's system clipboard, Telescope search, Oil trash deletion, LSP attachment, and format-on-save. Test Ctrl+semicolon both directly and inside tmux. Only switch the login shell after Fish startup succeeds; log out and back in afterward.


On macOS, also run:

```bash
aerospace reload-config
/Applications/Ghostty.app/Contents/MacOS/ghostty +show-config
```

## License

Released under the [MIT License](LICENSE).
