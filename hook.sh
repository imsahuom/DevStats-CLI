# DevStats Shell Hook
# Sourced from .bashrc or .zshrc to passively track active directory

# Get directory of this sourced script (works for both bash and zsh)
if [ -n "$BASH_VERSION" ]; then
    DEVSTATS_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
elif [ -n "$ZSH_VERSION" ]; then
    DEVSTATS_DIR="$( cd "$( dirname "${(%):-%x}" )" >/dev/null 2>&1 && pwd )"
else
    # Fallback
    DEVSTATS_DIR="$HOME/devstats"
fi

devstats_hook() {
    # Run the tracker script in the background to ensure shell speed is unaffected
    python3 "$DEVSTATS_DIR/tracker.py" log "$PWD" >/dev/null 2>&1 &
}

# Run once on shell startup/session initialization
devstats_hook

# Override the cd command to log directory changes
cd() {
    builtin cd "$@" && devstats_hook
}
