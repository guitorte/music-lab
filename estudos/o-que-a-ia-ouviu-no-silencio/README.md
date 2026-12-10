# Remasterizando o silêncio com IA

Página (HTML estático) que compara duas gravações de *4'33"*, de John Cage:

- **Cat. 1:** Berliner Philharmoniker, regência de Kirill Petrenko, Philharmonie Berlin, 31.10.2020 (MP3 de 3'42").
- **Cat. 2:** a mesma gravação passada pelo **Remaster** do Suno, com variação **Sutil** (2026).

Abra `index.html` num navegador. Funciona no celular e no computador, e no GitHub Pages sem nenhuma configuração extra.

## O que tem aqui

| Arquivo | O quê |
|---|---|
| `index.html` | a página; os dados (envelopes, LUFS, fragmentos) estão embutidos no próprio HTML |
| `img/espectro-berlim.png`, `img/espectro-ia.png` | espectrogramas em cinza, de 1:00 a 2:00 |
| `audio/` | gravações completas e recortes de escuta (abaixo) |

## Áudio

Exceção à regra do repo (áudio fora do git), pedida pelo autor para que cada prova possa ser ouvida no lugar onde é comentada. A gravação de Berlim pertence à Berlin Phil Media (Digital Concert Hall) e a remasterização deriva dela: **os arquivos saem do repositório se os detentores pedirem.**

| Arquivo (`audio/`) | Onde toca | O quê |
|---|---|---|
| `berlim.mp3`, `ia.mp3` | Sala 1, 433 A/B | gravações completas. Berlim é o MP3 original, sem recodificar; IA é o WAV do Suno em MP3 320 (agudos conferidos: mesma energia acima de 7,5 kHz, sem buracos novos) |
| `silencio-*.mp3` | Sala 2 | 1'40"–1'50" |
| `aplausos-*.mp3` | Sala 2 | 3'23"–3'35": fim do silêncio e começo dos aplausos |
| `acidente-57/95/53-*.mp3` | Sala 3 | 3 s com o instante marcado no meio |
| `agudos-*.mp3` | Sala 4 | 1'00"–1'15", só acima de 7,5 kHz, com o mesmo ganho (+40,5 dB) nas duas |

Os recortes saem dos mesmos instantes nas duas gravações (alinhamento medido: 0 ms) e **não têm o volume igualado**, porque a diferença de volume é o assunto. Medidas dos recortes: silêncio −54,4 contra −41,5 LUFS; aplausos −22,2 contra −14,9.

## Medidas

- Loudness: ITU-R BS.1770 (ffmpeg `ebur128`), trecho de 10 a 205 s. Berlim −54,0 LUFS; IA −40,7 LUFS (+13,3 LU). Aplausos: −22,6 contra −15,3 (+7,3 LU).
- Envelopes e eventos: faixa de 300 Hz a 8 kHz, cada arquivo contra o próprio fundo.
- Acima de ~7,5 kHz o MP3 de Berlim tem buracos em 47% dos quadros do silêncio; a IA tem conteúdo até um corte em 20 kHz. O autor confirmou que mandou ao Suno exatamente este MP3; então esses agudos foram criados pelo Suno onde o arquivo não tinha nada.

Detalhes e lições gerais em `docs/faixas.md` e `docs/07-licoes.md` (itens 16–18). Os scripts que geraram a página e o áudio estão em `arquivo/scripts-sessao-2026-12/`.

## Créditos

John Cage, *4'33"* (1952) © Edition Peters · Berliner Philharmoniker, Kirill Petrenko (2020) · Suno, Remaster (2026) · Análise de áudio: Claude (Anthropic) · Feito por [seu nome]
