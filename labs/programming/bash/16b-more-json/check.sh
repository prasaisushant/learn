#!/usr/bin/env bash
# Use: bash check.sh ~/bash/shop.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir

cat > day.json <<'END'
[{"nr":"A-1","total":1090,"tags":["new"],"items":[{"name":"tea","n":2},{"name":"cake","n":1}]},
 {"nr":"A-2","total":9900,"tags":["renewed","web"],"items":[{"name":"cake","n":20},{"name":"iced \"tea\"","n":5}]},
 {"nr":"A-3","total":"450","tags":["web"],"items":[{"name":"cake","n":1}]}]
END
echo '[]' > empty.json
prices='[{"name":"tea","price":320},{"name":"cake","price":450},{"name":"iced \"tea\"","price":500}]'
echo "$prices" > prices.json

check "sold" $'cake\t22\niced "tea"\t5\ntea\t2' "$(bash "$s" sold day.json 2>&1)"
check "sold: no orders" " 0" "$(bash "$s" sold empty.json 2>&1) $?"
check "tag: only exactly this one" "A-1" "$(bash "$s" tag day.json new 2>&1)"
check "over: a total that is a text" $'A-1\nA-2' "$(bash "$s" over day.json 1000 2>&1)"
bash "$s" price prices.json cake 480 >/dev/null 2>&1
check "price: changed, and the others are still there" "$(jq -c '.[1].price = 480' <<< "$prices")" "$(jq -c . prices.json 2>&1)"
bash "$s" price prices.json 'iced "tea"' 510 >/dev/null 2>&1
check "price: a name with quotes" "510" "$(jq -r '.[2].price' prices.json 2>&1)"
before=$(cat prices.json)
bash "$s" price prices.json cola 1 >/dev/null 2>&1; code=$?
check "price: unknown drink, code 3 and the same file" "3 $before" "$code $(cat prices.json)"
bash "$s" price nofile.json tea 3 >/dev/null 2>&1
check "price: a file that does not exist is not the same as an unknown drink" "1" "$?"
bash "$s" over day.json many >/dev/null 2>&1
check "over: no number" "2" "$?"
bash "$s" >/dev/null 2>&1
check "no arguments" "2" "$?"
finish
