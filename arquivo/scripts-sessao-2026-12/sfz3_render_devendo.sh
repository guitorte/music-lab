# render de "Devendo" (forró) com amostras reais + A/B com o GM, equilíbrio de forró igual nos dois lados
cd /home/user/music-lab && python3 tools/render_sfz.py /tmp/claude-0/s/873550419652/scratchpad/forro/Devendo.mid --skip "voz (melodia)" \
 --map baixo=/tmp/claude-0/s/873550419652/scratchpad/inst/karoryfer.growlybass/growlybass_clean.sfz --transpose baixo=12 \
 --map "sanfona (stem other)=/tmp/claude-0/s/873550419652/scratchpad/inst/button-accordion-HN/PRESET Button Accordion HN tuned.sfz" --retune "sanfona (stem other)" \
 --map "piano=/tmp/claude-0/s/873550419652/scratchpad/inst/SplendidGrandPiano/Splendid Grand Piano.sfz" \
 --map "bateria original (transcricao)=/tmp/claude-0/s/873550419652/scratchpad/inst/SamsSonor/SamsSonor.sfz+/tmp/claude-0/s/873550419652/scratchpad/forro/pandeirola_vcsl.sfz" --remap "bateria original (transcricao)=35:36,41:43,45:43,47:45,48:45,50:45,58:54,57:49" \
 --map "triangulo (nova)=/tmp/claude-0/s/873550419652/scratchpad/forro/triangulo_vcsl.sfz" \
 --map "groove refrao + zabumba (nova)=/tmp/claude-0/s/873550419652/scratchpad/forro/zabumba_vcsl.sfz+/tmp/claude-0/s/873550419652/scratchpad/inst/SamsSonor/SamsSonor.sfz" --remap "groove refrao + zabumba (nova)=41:43" \
 --map "viradas (nova)=/tmp/claude-0/s/873550419652/scratchpad/inst/SamsSonor/SamsSonor.sfz" --remap "viradas (nova)=35:36,41:43,45:43,47:45,48:45,50:45" --map "pratos (nova)=/tmp/claude-0/s/873550419652/scratchpad/inst/SamsSonor/SamsSonor.sfz" \
 --balance "sanfona (stem other)=-22" --balance "groove refrao + zabumba (nova)=-22" --balance baixo=-25 --balance "viradas (nova)=-25" --balance "triangulo (nova)=-27" --balance "bateria original (transcricao)=-29" --balance "pratos (nova)=-29" --balance piano=-30 \
 --peak "groove refrao + zabumba (nova)=13" --peak "viradas (nova)=12" --peak "bateria original (transcricao)=11" --peak "pratos (nova)=14" --peak "triangulo (nova)=13" \
 --gm --lufs -18 --ceiling -2.5 --out out/devendo_sfz
