case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) export PATH="$HOME/.local/bin:$PATH" ;;
esac

case $- in
    *i*) ;;
    *) return ;;
esac

export STARSHIP_CONFIG="$HOME/.config/starship/starship.toml"

if command -v starship >/dev/null 2>&1; then
    eval "$(starship init bash)"
fi
