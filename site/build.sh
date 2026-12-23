#!/bin/sh
set -eu
out=build/site
rm -rf "$out"
mkdir -p "$out/programs"
blood build kestrel.web --target wasm32-unknown-unknown --emit cdylib --opt z -o "$out/kestrel.wasm"
cp site/*.js site/*.css site/*.svg site/*.png site/*.webp site/*.woff2 site/sitemap.xml "$out/"
cp examples/hover/hover.s examples/beacon/beacon.s examples/checksum.s examples/banner.s "$out/programs/"
cp examples/pulse/main.s "$out/programs/pulse.s"
sed 's/&/\&amp;/g; s/</\&lt;/g' examples/hover/hover.s > "$out/hover.txt"
sed -e "/{{hover.s}}/ { s///; r $out/hover.txt" -e "}" site/index.html > "$out/index.html"
rm "$out/hover.txt"
