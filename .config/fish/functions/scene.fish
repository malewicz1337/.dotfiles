function scene --description 'Show an anime portrait beside system info'
    set -l readout --config "$__fish_config_dir/scene.jsonc"
    if not isatty stdout; or test "$COLUMNS" -lt 40; or test "$LINES" -lt 13; or not contains -- "$TERM" xterm-ghostty xterm-kitty
        command fastfetch --logo none $readout
        return $status
    end

    set -l shelf ~/.config/waypaper/anime-shelf
    set -l artwork
    if test -r "$shelf"
        while read -l name
            set -l image ~/Pictures/Wallpapers/"$name"
            if not string match -q '*/*' -- "$name"; and test -f "$image"; and test -r "$image"; and test -s "$image"
                set -a artwork "$image"
            end
        end < "$shelf"
    end
    if not set -q artwork[1]
        echo "scene: no readable artwork listed in $shelf" >&2
        command fastfetch --logo none $readout
        return $status
    end

    set -l image (random choice $artwork)
    set -l cache "$HOME/.cache"
    if set -q XDG_CACHE_HOME[1]; and test -n "$XDG_CACHE_HOME"
        set cache "$XDG_CACHE_HOME"
    end
    set cache "$cache/scene"
    set -l portrait "$cache/"(path basename "$image")".png"
    if not test -s "$portrait"; or test "$image" -nt "$portrait"
        mkdir -p -- "$cache"; or return 1
        set -l tmp (mktemp --suffix=.png -- "$cache/.portrait.XXXXXXXX")
        or return 1
        if not command ffmpeg -nostdin -loglevel error -y -i "$image" -vf 'crop=min(iw\,ih):min(iw\,ih),scale=384:384' -frames:v 1 -update 1 "$tmp"
            rm -f -- "$tmp"
            return 1
        end
        mv -f -- "$tmp" "$portrait"; or return 1
    end

    set -l width (math "min(20, 2 * floor(($COLUMNS - 28) / 2))")
    command fastfetch --pipe false --kitty-direct "$portrait" --logo-width $width --logo-height (math "$width / 2") --logo-padding-right 2 $readout
end
