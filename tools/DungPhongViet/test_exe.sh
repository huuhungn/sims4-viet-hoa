#!/bin/bash
# End-to-end test of dist/DungPhongViet.exe against scratch fake game folders and scratch Documents. Never touches the real Documents.
cd "$(dirname "$0")"; EXE=./dist/DungPhongViet.exe; S=scratch/t; rm -rf $S; mkdir -p $S
V13=../zz_vi_font_hub_1130_v13.package
mk() { mkdir -p "$S/$1/Electronic Arts/The Sims 4/Mods"; }
modsof() { echo "$S/$1/Electronic Arts/The Sims 4/Mods"; }
run() { # name game docs args...
  local n=$1 g=$2 d=$3; shift 3
  "$EXE" --cli "$@" --game "$g" --documents "$d" --log "$S/$n.log"; echo "[$n] exit=$?"; sed 's/^/    /' "$S/$n.log" | grep -v '^\s*\[' ; }
sum() { sha256sum "$1" | cut -c1-64; }
mk d1; M=$(modsof d1)
echo "== 1 build from 1.130 -> must equal v13"; run b1 scratch/g130 $S/d1 build
echo "   built $(sum "$M/zz_vi_font.package")"; echo "   v13   $(sum $V13)"
cat "$M/zz_vi_font.package.dpv-receipt.json"; echo
echo "== 2 overwrite own file (rebuild from 1.130.87)"; run b2 scratch/g13087 $S/d1 build
cp "$M/zz_vi_font.package" ../zz_vi_font_hub_113087.package; echo "   87 build $(sum ../zz_vi_font_hub_113087.package)"
cat "$M/zz_vi_font.package.dpv-receipt.json"; echo; ls -la "$M" | awk '{print "   "$5, $9}'
echo "== 3 remove own"; run r1 x $S/d1 remove; ls "$M" | sed 's/^/   left: /'
echo "== 4 remove again"; run r2 x $S/d1 remove
echo "== 5 no Mods folder"; mkdir -p $S/d2; run n1 scratch/g130 $S/d2 build; ls -R $S/d2 | sed 's/^/   /'
echo "== 6 foreign file in the way"; mk d3; M3=$(modsof d3); echo foreign > "$M3/zz_vi_font.package"; run f1 scratch/g130 $S/d3 build; run f2 x $S/d3 remove
echo "   foreign still: $(cat "$M3/zz_vi_font.package")"; ls "$M3" | sed 's/^/   dir: /'
echo "== 7 own file edited afterwards"; mk d4; M4=$(modsof d4); run e0 scratch/g130 $S/d4 build >/dev/null; echo x >> "$M4/zz_vi_font.package"; run e1 scratch/g130 $S/d4 build; run e2 x $S/d4 remove
echo "== 8 truncated UI.package"; mk d5; mkdir -p $S/gbad/Data/Client; head -c 5000000 scratch/g130/Data/Client/UI.package > $S/gbad/Data/Client/UI.package; run t1 $S/gbad $S/d5 build; ls "$(modsof d5)" | sed 's/^/   dir: /'
echo "== 9 game folder without UI.package"; mkdir -p $S/gempty; run g1 $S/gempty $S/d5 build
echo "== 10 half-state: receipt only, then build"; mk d6; M6=$(modsof d6); run h0 scratch/g130 $S/d6 build >/dev/null; rm "$M6/zz_vi_font.package"; run h1 scratch/g130 $S/d6 build; sum "$M6/zz_vi_font.package"
