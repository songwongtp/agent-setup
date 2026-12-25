#!/usr/bin/env bash
set -euo pipefail

repo_dir=$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
codex_dir=${CODEX_HOME:-$HOME/.codex}
shared_skills=$HOME/.agents/skills
claude_dir=$HOME/.claude
backup_dir=

if [[ $# -gt 1 ]]; then
    echo 'Usage: ./install.sh [--codex|--claude|--both]' >&2
    exit 2
fi
case ${1:---codex} in
    --codex) install_codex=true; install_claude=false ;;
    --claude) install_codex=false; install_claude=true ;;
    --both) install_codex=true; install_claude=true ;;
    *) echo 'Usage: ./install.sh [--codex|--claude|--both]' >&2; exit 2 ;;
esac

exists() {
    [[ -e "$1" || -L "$1" ]]
}

backup() {
    local destination=$1 name=$2
    if ! exists "$destination"; then
        return
    fi
    if [[ -z "$backup_dir" ]]; then
        umask 077
        mkdir -p "$HOME/.agent-setup-backups"
        backup_dir=$(mktemp -d "$HOME/.agent-setup-backups/backup.XXXXXXXX")
        echo "Backups: $backup_dir"
    fi
    mkdir -p "$backup_dir/$(dirname "$name")"
    mv "$destination" "$backup_dir/$name"
    echo "Backed up $destination to $backup_dir/$name"
}

link() {
    local source=$1 destination=$2 name=$3
    if [[ ! -e "$source" ]]; then
        echo "Missing source: $source" >&2
        exit 1
    fi
    mkdir -p "$(dirname "$destination")"
    if [[ -L "$destination" && "$destination" -ef "$source" ]]; then
        echo "Already linked: $destination"
        return
    fi
    if [[ "$(cd -P -- "$(dirname "$destination")" && pwd)/$(basename "$destination")" == "$source" ]]; then
        echo "Already at source: $destination"
        return
    fi
    backup "$destination" "$name"
    ln -s "$source" "$destination"
    echo "Linked $destination -> $source"
}

if $install_codex; then
    link "$repo_dir/AGENTS.md" "$codex_dir/AGENTS.md" codex/AGENTS.md
    mkdir -p "$shared_skills"
    for skill_file in "$repo_dir"/skills/*/SKILL.md; do
        skill_dir=$(dirname "$skill_file")
        name=$(basename "$skill_dir")
        legacy_path=$codex_dir/skills/$name
        shared_path=$shared_skills/$name

        if exists "$legacy_path" && ! exists "$shared_path"; then
            link "$skill_dir" "$legacy_path" "codex/skills/$name"
        else
            link "$skill_dir" "$shared_path" "agents/skills/$name"
            # Keep one discoverable copy, even after migrating from both locations.
            if [[ ! "$codex_dir/skills" -ef "$shared_skills" && ! "$codex_dir/skills" -ef "$repo_dir/skills" ]]; then
                backup "$legacy_path" "codex/skills/$name"
            fi
        fi
    done
fi

if $install_claude; then
    link "$repo_dir/AGENTS.md" "$claude_dir/CLAUDE.md" claude/CLAUDE.md
    for skill_file in "$repo_dir"/skills/*/SKILL.md; do
        skill_dir=$(dirname "$skill_file")
        name=$(basename "$skill_dir")
        if [[ -f "$repo_dir/claude/skills/$name/SKILL.md" ]]; then
            skill_dir=$repo_dir/claude/skills/$name
        fi
        link "$skill_dir" "$claude_dir/skills/$name" "claude/skills/$name"
    done
fi
