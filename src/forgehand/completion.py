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
                if [[ ${COMP_WORDS[1]} == context ]]; then
                    choices+=' --architecture --dependencies --tests --modules --platform'
                    if [[ ${COMP_WORDS[COMP_CWORD-1]} == --platform ]]; then
                        choices='godot ios'
                    fi
                fi
                if [[ $cur != -* && $choices != 'godot ios' ]]; then
                    for ((i=2; i<COMP_CWORD; i++)); do
                        case "${COMP_WORDS[i]}" in
                            --platform) ((i+=1)) ;;
                            --*) ;;
                            *) return 0 ;;
                        esac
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
        context) _arguments '--architecture[Map declared Xcode relationships]' \
            '--dependencies[Read lockfiles and package product references]' \
            '--tests[List Xcode test targets, shared schemes and plans]' \
            '--modules[Read Xcode targets]' '--platform[Choose adapter]:platform:(godot ios)' \
            '--json[Print JSON]' '--help[Show help]' '1:directory:_directories' ;;
        inspect) _arguments '--json[Print JSON]' '--help[Show help]' '1:directory:_directories' ;;
        completion) _arguments '--help[Show help]' '1:shell:(bash zsh)' ;;
    esac
}
compdef _forgehand forgehand"""

SCRIPTS = {"bash": BASH, "zsh": ZSH}
