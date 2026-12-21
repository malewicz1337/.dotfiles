# Arch Linux dotfiles

Hyprland on Wayland, Ghostty and Fish, Neovim, tmux, and a three-pane Waybar. The desktop uses Fuzzel for launching apps, Mako for notifications, Thunar for files, and Waypaper for wallpapers and colors.

## Install

Use a regular user account on a current Arch system. The configuration targets Hyprland’s Lua interface (0.57), Neovim 0.13, and the default `~/.config`, `~/.local` and `~/Pictures` paths. Run the setup commands in Bash.

**Shell and editor**

```bash
sudo pacman -Syu --needed base-devel git curl unzip vim neovim tree-sitter-cli \
  fish starship tmux fnm fzf fd ripgrep bat eza zoxide atuin github-cli \
  git-delta lazygit trash-cli wl-clipboard ghostty otf-monaspace-nerd
```

**Desktop**

```bash
sudo pacman -S --needed hyprland hypridle hyprlock hyprsunset hyprpolkitagent \
  xdg-desktop-portal-hyprland xdg-desktop-portal-gtk xdg-utils waybar fuzzel \
  mako libnotify cliphist grim slurp thunar tumbler papirus-icon-theme awww \
  gtk-layer-shell gtk4-layer-shell python-gobject python-cairo python-pillow \
  python-ruamel-yaml python-dateutil pipewire-pulse wireplumber libpulse \
  playerctl brightnessctl upower networkmanager nm-connection-editor \
  bluez bluez-utils blueman nwg-displays fastfetch cmatrix
```

Install [Waypaper](https://aur.archlinux.org/packages/waypaper) separately. Review the AUR build files first. For a manual build of 2.9, install `python-screeninfo` and `python-imageio-ffmpeg` before `waypaper`. Use NetworkManager and BlueZ for the Wi-Fi and Bluetooth panels; enable their services only if they are your chosen network and Bluetooth managers.

**Link the checkout**

```bash
git clone https://github.com/malewicz1337/.dotfiles.git ~/.dotfiles
cd ~/.dotfiles
./install
systemctl --user daemon-reload
```

Keep the checkout directly under `$HOME`: Waybar’s palette link is relative. The installer lists conflicting targets **before** linking. Back up or merge those files yourself, including Arch’s default `.bashrc` and `.bash_profile`, then rerun it. It accepts existing links to the same files and never needs `sudo`.

`./install` also builds the Waybar pane module in `~/.local/lib/waybar`, installs its systemd drop-in, and initializes the palette. Waypaper’s `config.ini` is copied only if absent because the GUI rewrites it. If you keep an existing file, match the backend, XDG state and `post_command` in [the supplied settings](.config/waypaper/config.ini).

### Personal settings

Set your Git identity **outside** the checkout. Put private URL rewrites and signing preferences in the same file. Avoid `git config --global` for personal writes: `~/.gitconfig` is a link into this repository.

```bash
git config set --file ~/.config/git/local user.name 'Your Name'
git config set --file ~/.config/git/local user.email 'you@example.com'
fish -ic 'echo $version'
chsh -s /usr/bin/fish
```

Keep `~/.config/hypr/` a real directory. The [session](.config/hypr/hyprland.lua) detects displays automatically and loads local `monitors.lua` and `workspaces.lua` when present. Use `nwg-displays` to customize them. Fingerprint enrollment and PAM policy belong to the host. OMP configuration, Fish universal variables, credentials and application state do not belong in Git.

Log out and select **Hyprland**. A reload alone does not rerun [login actions](https://wiki.hypr.land/configuring/core/advanced-configuration/events/). The session starts Waybar, Mako, the policy agent, Hypridle and Hyprsunset through the user systemd manager. Run only one notification daemon. Bitwarden starts if installed; the browser shortcut uses `brave` (`brave-bin` in the AUR). Kitty is optional.

### Editor and tmux

```bash
eval "$(fnm env --shell bash)"
fnm install --lts --use
fnm default "$(fnm current)"
nvim --headless '+Lazy! restore' '+qa'
nvim --headless '+MasonToolsInstallSync' '+qa'
```

First launch downloads plugins and parsers. Check `:Mason`, `:ConformInfo` and `:checkhealth` for missing tools. Lua, shell and web tooling install automatically; install other language toolchains as needed. Oil uses the pinned Git plugin unless you have a development checkout at `~/Desktop/oil-git.nvim`. The optional `:Stock` command reads `FINNHUB_API_KEY` from the environment.

For tmux plugins, clone [TPM](https://github.com/tmux-plugins/tpm) into `~/.tmux/plugins/tpm`, start tmux, then press `Ctrl+A`, `I`. Without TPM, tmux still works. In copy mode, `v` selects and `y` copies to Wayland or the internal buffer.

## Daily use

| Shortcut | Action |
| --- | --- |
| `Super+Enter` / `Super+Ctrl+Enter` | Ghostty / Arch Bash profile |
| `Super+Space` / `Super+E` / `Super+B` | Launcher / Thunar / Brave |
| `Super+J K L ;` | Focus left, down, up, right; add Shift to move the window |
| `Super+1…9` or `Super+H` | Switch workspace; add Shift to move a window. H is hidden from the bar. |
| `Super+Q` / `Super+V` / `Super+T` | Close / toggle floating / return to tiling |
| `Super+F` / `Super+M` / `Super+Tab` | Fullscreen / maximize / cycle windows |
| `Super+Ctrl+W` / `Super+Ctrl+P` | Wallpaper / screen effects. Arrows preview, Enter applies, Escape cancels. |
| `Super+Alt+M` / `Super+Ctrl+M` | Now Playing / Matrix Rain |
| `Alt+C` / `Alt+V` / `Super+Ctrl+V` | Copy / paste / clipboard history |
| `Super+Ctrl+L` / `Super+Ctrl+N` | Lock / toggle night light |
| `Print` | Select a region, then copy, annotate, save or discard |
| `Ctrl+X`, then `Ctrl+F` / `Ctrl+E` / `Ctrl+C` in Fish | Find a directory / edit the command / copy the command |

Move the pointer to the top edge to reveal Waybar. Click the clock for the calendar or right-click for notifications. Click Wi-Fi, Bluetooth or battery for details. Click volume to mute, right-click for routing, or scroll to adjust. On desktops without a screen backlight, remove `backlight` from the [right pane](.config/waybar/config.jsonc) if Waybar shows an unrelated LED.

Hypridle locks after 15 minutes and turns displays off after 20. Night light switches to 4000 K at 20:00 and resets at 07:00. Clipboard history persists on disk, including copied screenshots; clear it with `cliphist wipe`.

## Appearance

Drop images into `~/Pictures/Wallpapers/`. First login chooses the first supported image by name; later logins restore the selection. Launch **Desktop Theme** to choose a wallpaper accent, Nord, Gruvbox Dark or Catppuccin Mocha. The palette and dimmed lock image live under `~/.local/state/waypaper/`. To refresh them after applying a still, run `~/.config/waypaper/sync-appearance`.

**Live wallpapers** are optional. Install [NeoWall](https://github.com/1ay1/neowall/releases/tag/v0.11.1) on `PATH` or in `~/.local/bin`, plus `ffmpeg`. Create a matching WebP preview for each shader you want to show, then press Tab in the wallpaper picker. For example:

```bash
mkdir -p ~/.local/share/neowall/previews
neowall render ~/.config/neowall/shaders/abyssal_bloom.glsl \
  --size 800x500 --fps 20 --duration 8 \
  --video ~/.local/share/neowall/previews/abyssal_bloom.webp
```

Keep the `.neowall` files beside their shaders and `art/`. Two scenes need separate downloads in `~/Pictures/Wallpapers/`: [Ghostly Gate](https://wallhaven.cc/w/m9md18) as `ghostly-gate.jpg` and [Rainy Alley](https://wallhaven.cc/w/6k2ogx) as `rainy-alley.jpg`. Live mode keeps the last still for the lock screen and colors.

**SDDM** is optional. After selecting a still, review [the installer](.config/sddm/install-hyprlock) and run `.config/sddm/install-hyprlock` as your desktop user. It uses `sudo` to install the theme and `/etc/sddm.conf.d/90-hyprlock.conf`. This makes the lock image visible to the greeter before login. It does not restart the session.

## Optional integrations

- **Thunar Quick Look:** add a custom action named `Quick Look` with command `exec "$HOME/.config/Thunar/quick-look/preview" %u`. Limit it to one file, enable the desired file types and assign Space. Escape closes the read-only preview. Thunar’s colors come from the [GTK theme import](.config/gtk-3.0/gtk.css).
- **Obsidian planner:** open `~/Documents/Obsidian Vault`, create `Calendar/Days/` and `Calendar/Events/`, and configure [Full Calendar Remastered](https://github.com/obsidian-full-calendar-remastered/plugin-full-calendar) with a **Full Note** calendar named **Personal** under `Calendar/Events/`. Enable Live Preview and the [time-grid snippet](.config/obsidian/snippets/calendar-time-grid.css) in the vault. Waybar opens a day note on click or Enter; the week link points to `Calendar/Planner.md` (a `timeGridWeek` calendar).
- **Fish helpers:** `crt` opens a separate green terminal. `pwr` lists the current platform profile on supported hardware. Review the [cleanup functions](.config/fish/functions/) before use: `tmp-nuke` can remove open files, `docker-nuke` removes Docker data, and `omp-nuke` stops supervised project and global services.

## Check and update

```bash
fish -n ~/.config/fish/config.fish
ghostty +validate-config
Hyprland --verify-config -c ~/.config/hypr/hyprland.lua
fuzzel --check-config
nvim --headless '+qa'
systemctl --user status waybar mako hypridle hyprsunset hyprpolkitagent
```

After pulling changes, rerun `./install` for new links or a changed pane module. Run `systemctl --user daemon-reload` and `systemctl --user restart waybar` to pick up bar changes; `SIGUSR2` hides the bar rather than reloading it. To undo a link, check its destination with `readlink`, unlink just that target, and restore your backup.

[MIT](LICENSE). The two Nord backgrounds come from [Omarchy](https://github.com/omacom/omarchy/tree/aba49d22cf77b4a8fd1859c721d6bbc6e986a27e/themes/nord/backgrounds); see the [upstream license](.config/waypaper/LICENSE.omarchy).
