function crt --description 'Open an isolated Green CRT terminal'
    command ghostty --gtk-single-instance=false --config-default-files=false --config-file="$HOME/.config/ghostty/green-crt.ghostty" &
    disown $last_pid
end
