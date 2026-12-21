[[ -r ~/.profile ]] && . ~/.profile

[[ $- != *i* ]] && return

export STARSHIP_CONFIG="$HOME/.config/starship/starship.toml"

if command -v starship >/dev/null 2>&1; then
    eval "$(starship init bash)"
fi
