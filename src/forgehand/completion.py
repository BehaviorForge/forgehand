"""Static shell scripts. No project data is interpolated into shell code."""

BASH = r"""_forgehand() {
    local cur="${COMP_WORDS[COMP_CWORD]}" choices candidate i
    COMPREPLY=()
    if (( COMP_CWORD == 1 )); then
        choices='doctor inspect context completion --version --help'
    else
        case "${COMP_WORDS[1]}" in
            doctor) choices='--json --help' ;;
            completion) choices='bash zsh --help' ;;
            inspect|context)
                choices='--json --help'
                if [[ $cur != -* ]]; then
                    for ((i=2; i<COMP_CWORD; i++)); do
                        [[ ${COMP_WORDS[i]} == --json ]] || return 0
                    done
                    while IFS= read -r candidate; do
                        COMPREPLY+=("$candidate/")
                    done < <(compgen -d -- "$cur")
                    return 0
                fi ;;
            *) return 0 ;;
        esac
    fi
    for candidate in $choices; do
        [[ $candidate == "$cur"* ]] && COMPREPLY+=("$candidate")
    done
    return 0
}
complete -o filenames -F _forgehand forgehand"""

ZSH = r"""_forgehand() {
    if (( CURRENT == 2 )); then
        _arguments '--version[Show version]' '--help[Show help]' \
            '1:command:(doctor inspect context completion)'
        return
    fi
    local command=$words[2]
    shift words
    (( CURRENT-- ))
    case $command in
        doctor) _arguments '--json[Print JSON]' '--help[Show help]' ;;
        inspect|context) _arguments '--json[Print JSON]' '--help[Show help]' '1:directory:_directories' ;;
        completion) _arguments '--help[Show help]' '1:shell:(bash zsh)' ;;
    esac
}
compdef _forgehand forgehand"""

SCRIPTS = {"bash": BASH, "zsh": ZSH}
