case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) PATH="$HOME/.local/bin:$PATH" ;;
esac
if [ -d "$HOME/.docker/bin" ]; then
    PATH="$PATH:$HOME/.docker/bin"
fi
export PATH

if [ -r "$HOME/.cargo/env" ]; then
    . "$HOME/.cargo/env"
fi

