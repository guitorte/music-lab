# Método da partitura: do áudio à página

O processo usado em "zerozero" (dez. 2026), escrito para ser repetido por outra pessoa ou sessão. As lições por trás dele estão em `07-licoes.md`; os motores de transcrição, em `06-transcricao-midi.md`.

## O caminho curto

1. **No Colab**, Song Workbench (`guitorte/audio`): separar → transcrever (com a fusão da voz) → ritmo → exportar → **célula 9, pacote**.
2. **Aqui**, um comando faz o resto:

```bash
git clone --branch claude/workbench-pacote-ritmo https://github.com/guitorte/audio ../audio   # main, depois da junção
pip install -r requirements.txt
apt-get install -y fluidsynth fluid-soundfont-gm ffmpeg      # sem o fluidsynth, o MP3 sai com senoides e sem bateria
python tools/pacote_workbench.py musica__pacote.zip -o saida/ --titulo "Nome"
```

Saem: partitura (PDF e MusicXML), MIDI expressivo e completo, MP3 da voz e de tudo com o ritmo, notas em CSV e `_avaliacao.txt`. O PDF precisa de Chromium (`--chrome caminho`).

3. **Confira pela ordem da última seção** e refaça com `--compasso`, `--um`, `--bpm`, `--grade` ou `--linhas` se algo não bater.

## As decisões, na ordem em que importam

Um erro no começo da lista estraga tudo o que vem depois; por isso a ordem.

| # | Decisão | Como é tomada | Como saber se errou |
|---|---|---|---|
| 1 | **Onde cada nota começa** | cortes do GAME, mais as mudanças claras de altura que só a nossa medida viu | número de notas longe do de sílabas |
| 2 | **Que nota é** | altura medida (pYIN) no semitom que melhor cabe na voz **e** na escala; empate de 1 semitom vai para o GAME | notas "fora do tom" ou "GAME ouviu…" no CSV |
| 3 | **Em que oitava** | voto: se GAME e CREPE concordam a uma oitava do pYIN, vale a deles | salto de oitava isolado no meio de uma frase |
| 4 | **Andamento** | batidas do librosa levadas ao ataque da bateria; pulso firme vira grade exata; uma caixa a cada 4 batidas acima de 140 BPM quer dizer pulso dobrado | o clique soa na metade ou no dobro |
| 5 | **Compasso** | automático só entre 3/4 e 4/4; caixa alternada decide por 4/4; 6/8 é escolha de quem ouve | desenho dos versos não se repete de compasso em compasso |
| 6 | **O "um"** | nunca na caixa (2 e 4); entre os lugares que sobram, ataque do baixo e troca de acorde | frases começam em lugares sem padrão; clique agudo fora do apoio |
| 7 | **Grade** | semicolcheia (`--grade 4`) no canto rápido, colcheia (`2`) no lento; em semicolcheia, a colcheia vizinha ganha os empates porque se lê melhor | sílabas "colididas", ajuste máximo acima de 0,25 de batida |
| 8 | **Duração** | a nota vai até o fim cantado; pausa menor que 0,4 de batida (0,6 em colcheias) some dentro da nota anterior | página cheia de pausas minúsculas |
| 9 | **Armadura** | do tom detectado (Dó# menor → 4 sustenidos); acidente só aparece quando muda algo | muitos acidentes repetidos |
| 10 | **Página** | 4 compassos por linha, quebrando onde mais frases começam; clave de sol 8ª abaixo; anacruse ganha um compasso próprio | versos iguais não ficam alinhados na vertical |

Antes da grade, desconta-se o atraso médio da voz em relação às batidas (35 ms em zerozero). Cantar um pouco atrás é estilo, não ritmo diferente, e não deve virar figura na partitura. O MIDI expressivo guarda esse atraso; a partitura, não.

### Por que não basta o andamento

Em zerozero o rastreador deu 172 BPM com o "um" em cima da caixa. Três pistas independentes levaram a 86 BPM com o "um" em 0,89 s:
- a caixa caía 1 vez a cada 4 pulsos, sempre no mesmo lugar (36 de 38 toques);
- as frases do verso começavam sempre no mesmo ponto de cada 4 compassos;
- os acordes mudavam nesse ponto.

**Regra:** só aceite o "um" quando pelo menos duas pistas concordarem. Uma só não basta.

## Avaliação

`_avaliacao.txt` (ou `tools/avalia_voz.py`) reúne provas cruzadas. Não há gabarito, então nenhuma delas é uma nota final. Valores de zerozero, para comparar; os limites da última coluna são regra prática tirada de duas músicas, não um padrão testado:

| Medida | zerozero | Desconfie se |
|---|---|---|
| Miolo das notas a menos de 1 semitom dos medidores | 89% | < 80% |
| Tempo a uma oitava do CREPE | 0% | > 1% |
| Altura igual à do GAME | 96% do tempo | < 85% |
| Notas com dúvida | 28 de 333 (8%) | > 30% |
| Erro médio na grade, contra o acaso | 20 ms contra 44 | perto do acaso: grade ou andamento errado |
| Caixa por batida do compasso | 36 de 38 no 2 e no 4 | concentrada no 1 |
| Ajuste máximo de uma nota | 0,16 de batida | > 0,25 |

- **Meça a altura no miolo da nota (20–80%).** As pontas são deslize e consoante: em zerozero, a nota inteira dava 78%, o miolo 89% e o quinto central 97%, porque a voz desliza muito.
- Com a letra em mãos, conte as sílabas por frase e use `--silabas`: é a única medida que pega sílaba engolida ou inventada.
- Provas mecânicas, sempre: todos os compassos cheios, mesma quantidade de notas e mesmas alturas entre o CSV e o MusicXML.
- **Olhe a página renderizada.** Versos que se repetem devem ter o mesmo desenho. Foi o olho na página, e não um número, que achou as quatro notas uma oitava acima.

## Conferência de ouvido, nesta ordem

1. `_voz_e_ritmo.mp3`: o apoio cai com a bateria? (decisões 4 a 6)
2. As dúvidas listadas no fim do relatório, segundo a segundo. (2 e 3)
3. Saltos grandes na partitura. (3)
4. A partitura ao lado da gravação. (7 a 10)

O ouvido do autor vence qualquer medida: ache a medida que explica o que ele ouviu e só então corrija.

## O que se repete igual e o que não

- **Do pacote em diante, o resultado se repete:** mesmo zip e mesmo código dão as mesmas notas e a mesma partitura.
- **Do MP3 ao pacote, não exatamente:** o segmentador do GAME sorteia, e os cortes mudam um pouco a cada vez; separadores e GPU também variam. Guarde o zip junto com a entrega.
- O caminho sem o Workbench (só um stem de voz e o MIDI do GAME) está em `06-transcricao-midi.md`; ali o ritmo sai dos ataques e o "um" é escolhido à mão com `--listar`.

## O que ainda falta

- **Letra sob as notas.** O pacote leva a letra, mas a partitura ainda não a usa.
- Compassos em x/8, tercinas e mudança de compasso ou de tom no meio da música.
- Uma voz só: coro ou segunda voz viram a voz dominante.
- Clave fixa: voz aguda pede clave de sol comum, a trocar à mão no MusicXML.
