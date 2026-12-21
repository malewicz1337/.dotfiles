case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) PATH="$HOME/.local/bin:$PATH" ;;
esac
if [ -d "$HOME/.docker/bin" ]; then
    case ":$PATH:" in
        *":$HOME/.docker/bin:"*) ;;
        *) PATH="$PATH:$HOME/.docker/bin" ;;
    esac
fi
export PATH

if [ -r "$HOME/.cargo/env" ]; then
    . "$HOME/.cargo/env"
fi

