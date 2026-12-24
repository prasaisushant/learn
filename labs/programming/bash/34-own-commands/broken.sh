__lena_prompt() {
  time=$(date +%H:%M)
  code=$?
  PS1="$time [$code] \w \$ "
}
PROMPT_COMMAND=__lena_prompt
_cup() {
  COMREPLY=($(compgen -W "price report backup" $cur))
}
complete -F _cup cup
