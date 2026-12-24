# Chaturanga Lab

**How strong was the first chess elephant?** Chaturanga, the Indian ancestor of chess, had an elephant (*gaja*) whose move early sources describe in different ways. This project plays the three best-known versions against each other: 7,400 new engine games, plus 2,070 from version 1. You can also play every version in your browser.

▶ **[Play it in your browser](https://vipuljy.github.io/chaturanga-lab/)**

![Strength of the three elephants](docs/figure1.png)

## What we found

1. **The silver is clearly the strongest elephant.** With all elephants valued equally by the engine, an army with silvers scored 77% against alfils (95% interval 73–81) and 66% against dabbabas (61–71). It still won when we told the engine the silver was the *less* valuable piece (73% and 68%).
2. **The alfil and the dabbaba are too close to rank.** The dabbaba scored 56.5% (51–62) at equal values, but only 52% (47–57) when the values were reversed. (In these head-to-head games every elephant starts on the c and f files.)
3. **Two strength estimates printed in 1913 roughly hold up.** H. J. R. Murray's *A History of Chess* (p. 60) passes on two judgements:
   - *al-Adli's elephant equals the counsellor.* **Consistent:** losing either one costs about the same (0.25 and 0.23 on a −1 to +1 scale; difference 0.02, interval −0.09 to 0.13).
   - *al-Biruni's elephant is worth rather more than a horse.* **Close:** in our games it is worth about as much as a horse, not clearly more (0.50 against 0.57; difference −0.07, interval −0.17 to 0.03).

| Elephant | Early source | Move | Squares each can reach | Drop in result if one is missing | Worth in pawns (95% interval) |
|---|---|---|---|---|---|
| Alfil | the Persian and Arabic game; Murray thought it probably the oldest | jumps 2 diagonally | 8 | 0.20 | 1.2 (0.7–1.8) |
| Dabbaba, in the corner | al-Adli on Indian chess, c. 840 | jumps 2 straight | 16 | 0.25 | 1.5 (1.0–2.1) |
| Silver | al-Biruni, India, c. 1030 | 1 diagonally or 1 forward | 64 | 0.50 | 2.9 (2.2–4.0) |

**What this cannot show:** which move people really used. Only texts and objects can. The games show what each rule would have meant on the board.

## What changed from version 1

Version 1 (10–15 December 2026) had problems that version 2 fixes. Its files are kept in `results/`.

| Version 1 said | Now |
|---|---|
| The alfil is the weakest elephant | Not proven: the alfil and the dabbaba are too close to call |
| The silver is worth 3.7 pawns | 2.9 (2.2–4.0). Version 1 had told its engine in advance that silvers were valuable |
| The dabbaba stands on the c and f files | al-Adli puts the Indian elephant in the **corner**; both setups are now tested |
| "Only the alfil fits the board" | Withdrawn as evidence. The alfil does miss all 16 marked squares, but Murray traces the marks to an older board game, not to the elephant |
| The marked squares were our assumption | Confirmed: Murray (p. 41) lists the same 16 squares |

## Method

- **Protocol first.** The design was written down in [PROTOCOL_V2.md](PROTOCOL_V2.md) before any version 2 game was played. One block, testing the 1913 estimates, was added while the others ran and before any result was seen. It was not registered with an outside body.
- **Engine.** `engine/chaturanga.c`: alpha-beta search, 20,000 positions per move, first 4 moves (plies) random. Move generation matches Fairy-Stockfish 4 plies deep for all 18 combinations of elephants and setups.
- **Head to head.** One army has elephant X, the other elephant Y; colours balanced; 200 games for each of 3 pairs and 3 value settings.
- **Missing pieces.** Both armies use the same elephant and one side starts without an elephant, counsellor, horse or pawn. The score is half the gap in White's mean result (win 1, draw 0, loss −1) between games where Black and where White lacks the piece.
- **Common rules.** No pawn double step; pawns promote to mantri; a player wins by checkmate or by baring the enemy raja, unless the opponent can bare back at once; stalemate, threefold repetition and 50 moves without progress are draws; White's raja on e1, Black's on d8.
- **al-Adli's own endings** (baring wins at once; a stalemated player wins) were tried in 200 games. Draws stayed at 35%.

## Limits

- The engine is far weaker than a strong human, and results are for one search budget.
- The engine's values for the counsellor (180) and horse (300) are not neutral. The 1913 test therefore holds for this engine only.
- Three moves are not the whole record. The 12th-century *Mānasollāsa*, for example, appears to describe yet another arrangement.
- We read al-Adli and al-Biruni through Murray, not in Arabic.

## Run it yourself

```bash
gcc -O3 -march=native -o engine/chat engine/chaturanga.c -lm
python3 scripts/run_study_v2.py --quick   # setup check, a few minutes
python3 scripts/run_study_v2.py           # all 7,400 games, about 70 minutes on 2 cores
python3 scripts/analyze_v2.py             # every number above
python3 scripts/figure_v2.py              # the figure
```

Needs Python 3 with numpy, pandas, scipy and matplotlib. Version 1 still runs with `scripts/run_selfplay.py` and `scripts/analyze.py`.

## Sources and related work

- H. J. R. Murray, *A History of Chess* (Oxford, 1913), pp. 40–43 (marked squares) and 55–61 (elephant moves). [Full text](https://archive.org/details/AHistoryOfChess).
- M. Mark, "The Beginnings of Chess", in I. Finkel (ed.), *Ancient Board Games in Perspective* (British Museum Press, 2007). Argues (p. 142) that Murray only assumed the diagonal leap came first, and that the question is open.
- The [Digital Ludeme Project](https://ludii.games) uses AI self-play to evaluate reconstructions of ancient games ([Browne 2019](https://doi.org/10.1007/s13218-019-00600-6)). This project applies that idea to one question.
- Measuring piece values from games with a missing piece is established practice among chess-variant programmers, notably H. G. Muller.

## Thanks

Jean-Louis Cazaux, co-author of *A World of Chess*, pointed out a mistake in how this page described one of its sources. Any mistakes that remain are mine.

Built by Vipul Yadav with help from Claude (Anthropic) for code, analysis and drafting.

## License

MIT, © 2026 Vipul Yadav
