# Scripts da sessão de dez. 2026

Caminhos fixos da sessão (`/home/claude/work/...`); servem de registro, não rodam como estão.

- `cage-exposicao-build.py`: gera `web/433/index.html` a partir dos dados derivados (envelopes, LUFS, espectrogramas).
- `cage-figuras-relatorio.py`: figuras de prova do relatório técnico (ondas lado a lado, LUFS, espectrogramas, eventos).
- `cage-audio-clips.py`: gravações completas e recortes de escuta em `web/433/audio/`.

## Voz → MIDI → partitura (25 e 26/12)

`partitura-*.py`: medidas e testes por trás de `docs/09-metodo-da-partitura.md`, com caminhos fixos da sessão. O que é de uso está em `tools/`. Os `teste-*` rodam os notebooks do `guitorte/audio` com separação e transcrição simuladas.
