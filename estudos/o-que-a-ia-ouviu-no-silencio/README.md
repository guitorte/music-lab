# O que a IA ouviu no silêncio

Página-exposição (HTML estático, uma página) que compara duas gravações de *4'33"*, de John Cage:

- **Cat. 1:** Berliner Philharmoniker, regência de Kirill Petrenko, Philharmonie Berlin, 31.10.2020 (MP3 de 3'42").
- **Cat. 2:** a mesma gravação passada pelo **Remaster** do Suno, com variação **Sutil** (2026).

Abra `index.html` num navegador. Funciona no celular e no computador, e no GitHub Pages sem nenhuma configuração extra.

## O que tem aqui

| Arquivo | O quê |
|---|---|
| `index.html` | a página; os dados (envelopes, LUFS, fragmentos) estão embutidos no próprio HTML |
| `img/espectro-berlim.png`, `img/espectro-ia.png` | espectrogramas em cinza, de 1:00 a 2:00 |

## Por que não há áudio

As duas gravações não entram no repositório: a de Berlim pertence à Berlin Phil Media (Digital Concert Hall), a remasterização deriva dela, e a regra do repo é não versionar áudio (`.gitignore`).

Os botões ▶ (guia de áudio) ficam **escondidos** até existirem dois arquivos ao lado da página:

```
audio/berlim.mp3
audio/ia.mp3
```

Com eles presentes (numa cópia local, por exemplo), os botões aparecem: **433 A/B** tocam cada gravação, e os fragmentos da Sala 3 tocam 0,7 s em volta do instante marcado.

## Medidas

- Loudness: ITU-R BS.1770 (ffmpeg `ebur128`), trecho de 10 a 205 s. Berlim −54,0 LUFS; IA −40,7 LUFS (+13,3 LU). Aplausos: −22,6 contra −15,3 (+7,3 LU).
- Envelopes e eventos: faixa de 300 Hz a 8 kHz, cada arquivo contra o próprio fundo.
- Acima de ~7,5 kHz o MP3 de Berlim tem buracos em 47% dos quadros do silêncio; a IA tem conteúdo até um corte em 20 kHz. Se esses agudos foram inventados ou vieram de uma cópia melhor, os arquivos não dizem.

Detalhes e lições gerais em `docs/faixas.md` e `docs/07-licoes.md` (itens 16–18). O script que gerou a página está em `arquivo/scripts-sessao-2026-12/`.

## Créditos

John Cage, *4'33"* (1952) © Edition Peters · Berliner Philharmoniker, Kirill Petrenko (2020) · Suno, Remaster (2026) · Análise de áudio: Claude (Anthropic) · Feito por [seu nome]
