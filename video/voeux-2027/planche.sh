#!/bin/bash
# planche.sh format largeur t1 t2 ... : planche-contact des aperçus
f=$1; w=$2; shift 2; cd "$(dirname "$0")/rendu"; a=(); c=""; n=0
for t in "$@"; do a+=(-i "$f-$t.png"); c+="[$n]scale=$w:-1[v$n];"; n=$((n+1)); done
[ $f = portrait ] && col=6 || col=3
l=""; for ((i=0;i<n;i++)); do c+="[v$i]"; l+="$([ $i -gt 0 ] && echo '|')$([ $((i%col)) = 0 ] && echo 0 || echo $((w*(i%col))))_$([ $((i/col)) = 0 ] && echo 0 || (for ((r=0;r<i/col;r++)); do printf "%sh0" $([ $r -gt 0 ] && echo +); done))"; done
ffmpeg -y -v error "${a[@]}" -filter_complex "${c}xstack=inputs=$n:layout=$l" -frames:v 1 "planche-$f.png"
