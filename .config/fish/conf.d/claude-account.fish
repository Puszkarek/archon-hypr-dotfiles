# Personal Claude account inside grimoire/desires, work account everywhere else
function _claude_account --on-variable PWD
    switch "$PWD/"
        case "$HOME/grimoire/desires/*"
            set -gx CLAUDE_CONFIG_DIR "$HOME/grimoire/desires/.claude-session"
        case '*'
            set -gx CLAUDE_CONFIG_DIR "$HOME/grimoire/pacts/.claude-session"
    end
end
_claude_account
