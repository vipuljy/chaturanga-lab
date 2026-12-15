# Chaturanga Lab

**How did the elephant move in chaturanga, the ancient Indian ancestor of chess?** Historians record three different moves. This project tests all three with the same engine in 1,320 self-play games (2,070 including a robustness run at four times the search budget), and lets you play each version in your browser.

▶ **Play it:** `docs/index.html` (hosted with GitHub Pages: see "Run it yourself" below)

## Findings

| | Alfil | Silver | Dabbaba |
|---|---|---|---|
| How the elephant moves | jumps exactly 2 squares diagonally | 1 step diagonally or 1 straight forward | jumps exactly 2 squares in a straight line |
| Elephant's worth (pawns) | **1.4** | **3.7** | **1.8** |
| Drop in expected result with one elephant removed (95% bootstrap CI) | 0.18 (0.05–0.31) | 0.47 (0.35–0.57) | 0.22 (0.09–0.35) |
| Games with a winner (95% CI) | 53% (46–60) | 59% (52–66) | 52.5% (46–59) |
| White's score | 49.5% | 49.0% | 55.3% |
| Share of all moves made by the elephant | 8.8% | 12.3% | 11.8% |
| Captures made by the elephant, per game | 2.0 | 3.9 | 2.7 |
| Marked ashtapada squares any elephant can reach | **0 of 16** | 16 of 16 | 16 of 16 |

1. **All three rules give a playable, balanced game.** Win/draw/loss rates do not differ by rule (chi-square test, p = 0.22), and neither does game length (Kruskal–Wallis test, p = 0.79). The games alone cannot rule a version out.
2. **The rule decides how much the elephant matters.**
   - As a silver it is an active piece worth about 3.7 pawns.
   - As an alfil it is the weakest piece on the board, worth about 1.4 pawns.
   - Elephant activity differs strongly between rules: share of moves p = 2.2e-14, captures per game p = 2.5e-24 (Kruskal–Wallis).
3. **Only the alfil fits the board.** Wikipedia states that the X marks on the ashtapada board sit on squares that no starting elephant can reach. Assuming the marks are on the corner squares of each 4×4 quarter, this holds for the alfil (0 of 16 marked squares reachable) and fails for the other two (16 of 16).

**Reading:** if chaturanga used the alfil, its elephant was close to a spectator. That may explain why later games strengthened it: the Thai *khon* moves like the silver, and the modern bishop slides any distance.

## Method

- **Rules held constant across versions:**
  - no pawn double step;
  - pawns promote to mantri (ferz);
  - a player wins by checkmate, or by capturing every enemy piece except the raja ("baring" the king), unless the opponent can bare back on the next move, which is a draw;
  - stalemate, threefold repetition and the 50-move rule are draws.
  - Ivory raja starts on e1, ebony raja on d8.
- **Engine:** `engine/chaturanga.c`, written for this project.
  - Search: alpha-beta with iterative deepening, transposition table, killer moves and quiescence search, 20,000 positions searched per move.
  - Variety: the first 4 moves of each game are random.
  - Correctness: the number of possible positions 4 moves deep matches Fairy-Stockfish's chaturanga for all three rules (68,122 / 26,570 / 43,266).
- **Games:**
  - 200 normal games per rule.
  - 240 per rule with one piece removed: White's c1 elephant, Black's c8 elephant, White's d2 pawn or Black's d7 pawn, 60 games each.
- Robustness run: the comparison was repeated at 80,000 positions per move with new seeds, 150 normal and 100 elephant-odds games per rule (750 games, `results/selfplay_80k.csv`). Every finding above holds (outcomes p = 0.20; elephant captures p = 4.8e-26).
- **Elephant value:** the drop in the weaker side's expected result (win = 1, draw = 0, loss = −1), averaged over both colours. This is divided by the same drop for a missing pawn, averaged over the three rules. The pawn values are rough, because removing a pawn changes results only slightly.

## Limits

- The engine is far weaker than a strong human, so these are results about engine play at a fixed search budget.
- The positions of the ashtapada marks are an assumption; real boards vary.
- Stalemate-as-draw and the starting position follow common modern reconstructions, not a surviving rulebook.
- Self-play cannot prove historical rules; only texts can. This study measures what each rule does to the game.

## Run it yourself

```bash
gcc -O2 -o engine/chat engine/chaturanga.c -lm
./engine/chat perft 0 4                 # 0 = alfil, 1 = silver, 2 = dabbaba
python3 scripts/run_selfplay.py         # regenerates results/selfplay_*.csv exactly (about 15 min on 2 cores)
python3 scripts/analyze.py              # summary tables, tests, elephant value, ashtapada check
```

Needs Python 3 with pandas, numpy and scipy. `engine/chaturanga_engine.py` is a slower reference implementation in pure Python.

To publish the playable page, go to Settings → Pages in this repository and choose "Deploy from a branch", branch `main`, folder `/docs`.

## Related work

- The **Digital Ludeme Project** (Maastricht University) uses AI self-play to evaluate reconstructions of ancient games with incompletely known rules ([Browne 2019](https://doi.org/10.1007/s13218-019-00600-6); [Ludii](https://ludii.games)). This project applies that idea to one open question.
- Measuring piece values from engine games with material imbalance follows H. G. Muller's method for chess variants.
- Background on chaturanga and the three elephant moves: [Wikipedia: Chaturanga](https://en.wikipedia.org/wiki/Chaturanga).

## License

MIT, © 2026 Vipul Yadav
