# Protótipo: timeline vertical em tela cheia

Protótipo de navegação de uma DAW para celular em pé. É só interface: não toca nem edita áudio. Os clipes e as formas de onda são inventados.

Tudo está em `index.html`, sem dependências e sem build. Abra o arquivo no navegador. **Full screen** esconde as barras do navegador, onde ele permitir.

## Gestos

| Gesto | O que faz |
|---|---|
| Um dedo na timeline | rola na horizontal ou na vertical (o eixo trava depois de 10 px) |
| Dois dedos | zoom horizontal em torno do playhead, que fica fixo no centro |
| Toque duplo com dois dedos | volta ao zoom padrão |
| Toque num clipe | seleciona |
| Segurar um pouco e arrastar o clipe selecionado | move no tempo ou para outra faixa |
| Deslizar rápido sobre o clipe selecionado | só rola, sem mover o clipe |
| Bolinhas nas pontas do clipe | trim |
| Puxar a coluna de números, ou **Mixer** | abre e fecha o mixer |
| Segurar uma faixa no mixer e arrastar | muda a ordem das faixas |
| **⋮** | renomeia ou move a faixa |
| Toque duplo no volume ou no pan | volta ao valor padrão |

## Para experimentar

- Em **Settings**: zoom e o tempo de espera antes de o clipe poder mover (150 ms por padrão).
- No código: as medidas e os tempos ficam juntos no começo do `<script>`, em "Medidas". 1 dp equivale a 1 px de CSS.

## De onde vêm os números

As proporções e os gestos partem do comportamento observado no estúdio do BandLab para Android. O código foi escrito do zero. São escolhas deste protótipo: a espera de 150 ms, o limite do trim à esquerda, a duração mínima do clipe e a sensibilidade do pan. Clipes sobrepostos ainda não são resolvidos.

Ainda não tem: playback, seleção múltipla, loop, fades e timestretch.
