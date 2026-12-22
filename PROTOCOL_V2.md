# Study protocol, version 2

Written on 22 December 2026, before any version 2 game was played. It has not been registered with an outside body.

## Why a second version

Version 1 (2,070 games) had two design problems:

1. **Wrong array for the dabbaba.** The source usually cited for the straight two-square leap is al-Adli (c. 840, quoted in Murray 1913, p. 57), who puts the Indian elephant in the *corner*. Version 1 put it on the c and f files. (Ludii's modern ruleset after the 12th-century *Manasollasa* also uses c and f, but its own evidence entry for that text describes the pieces differently, so we do not rely on it.)
2. **Circular piece values.** The engine's evaluation was told that a silver is worth 250, a dabbaba 140 and an alfil 130 (pawn = 100). An engine that protects silvers more carefully may make them look stronger than they are.

## Settings

Same engine and search budget as version 1: 20,000 positions per move, 4 random opening moves (plies), 400-ply cap. Unless stated otherwise, the elephant's evaluation value is **neutral**: 180 for every rule, the same as the mantri.

| Block | What is played | Games |
|---|---|---|
| A. Baseline | alfil, silver, dabbaba (c/f), dabbaba (corner), 200 each | 800 |
| B. Elephant removed | the same 4 games; each colour, each elephant; 100 per cell | 1,600 |
| C. Pawn removed | the same 4 games; each colour, d or e pawn; 75 per cell | 1,200 |
| D. Head to head | one army has elephant X, the other Y; 3 pairs, 3 value settings, both colours, 100 per cell | 1,800 |
| E. al-Adli's full rules | dabbaba in the corner; baring wins at once; a stalemated player wins | 200 |

Value settings in block D:
- **neutral:** 180 for both;
- **v1:** the version 1 values;
- **reversed:** the piece version 1 ranked lower is valued 250, the other 130.

## Primary test

Block D, neutral values: score of X against Y over 200 games per pair. Two-sided test of mean score = 0.5, using a normal approximation to the per-game scores, with Holm correction over the 3 pairs.

A ranking is called **robust** only if it has the same direction, with a 95% interval excluding 0.5, under all three value settings.

## Secondary measures

- Elephant effect: half the difference in White's mean result (+1, 0, −1) between games where Black and White lack an elephant. Bootstrap 95% interval.
- Elephant value in pawns: elephant effect divided by the pawn effect pooled over all four games. The interval bootstraps both parts.
- Result mix, game length, and the elephant's share of moves and captures.
- Block E against dabbaba (corner) in block A: what al-Adli's endings change.

## Addition: block F, a test of the 1913 estimates

Added on 22 December 2026 while blocks A–E were running and before any of their results had been looked at. The reason was a reading of Murray (1913), who reports (p. 60, without naming a source) how strong each elephant was judged to be: al-Adli's equal to the counsellor, al-Biruni's rather more than the horse.

Same settings, neutral elephant value. Pieces removed: the mantri (150 games per colour) or one horse (75 games per square, 4 squares), in 3 games: alfil, silver, dabbaba (corner). 1,800 games. The elephant effect from block B is compared with the mantri and horse effects in the same game.

Caveat fixed in advance: the engine's own values for the mantri (180) and horse (300) are not neutral, so block F tests these estimates *for this engine*.

No games will be dropped, and no block will be extended after looking at results.
