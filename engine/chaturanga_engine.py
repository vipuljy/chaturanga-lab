"""Chaturanga Lab engine: ancient Indian chess with three historical elephant (gaja) moves.

Board: index = rank*8 + file, rank 0 = White's back rank. Pieces: + White, - Black.
Hypotheses for the elephant (all recorded in old sources, per Wikipedia's Chaturanga article):
  alfil   - leaps 2 squares diagonally (shatranj's alfil)
  silver  - 1 step diagonally or 1 step straight forward (Thai/Burmese chess, shogi silver)
  dabbaba - leaps 2 squares orthogonally (described by al-Adli, c. 840)
Everything else is held constant so only the elephant changes.
"""
import random

P, F, E, N, R, K = 1, 2, 3, 4, 5, 6          # pawn, mantri (ferz), gaja (elephant), ashva, ratha, raja
FEN_LETTER = {P: 'p', F: 'q', E: 'b', N: 'n', R: 'r', K: 'k'}


def sq(f, r):
    return r * 8 + f


def on(f, r):
    return 0 <= f < 8 and 0 <= r < 8


def leaper_table(deltas):
    table = []
    for s in range(64):
        f, r = s % 8, s // 8
        table.append([sq(f + df, r + dr) for df, dr in deltas if on(f + df, r + dr)])
    return table


KING_T = leaper_table([(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)])
FERZ_T = leaper_table([(1, 1), (1, -1), (-1, 1), (-1, -1)])
KNIGHT_T = leaper_table([(1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)])
ALFIL_T = leaper_table([(2, 2), (2, -2), (-2, 2), (-2, -2)])
DABBABA_T = leaper_table([(2, 0), (-2, 0), (0, 2), (0, -2)])
SILVER_W_T = leaper_table([(0, 1), (1, 1), (-1, 1), (1, -1), (-1, -1)])
SILVER_B_T = leaper_table([(0, -1), (1, -1), (-1, -1), (1, 1), (-1, 1)])
# Squares from which a pawn of the given colour attacks t
PAWN_REV_W = leaper_table([(1, -1), (-1, -1)])
PAWN_REV_B = leaper_table([(1, 1), (-1, 1)])

ROOK_RAYS = []
for _s in range(64):
    _f, _r = _s % 8, _s // 8
    _rays = []
    for _df, _dr in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        _ray, _ff, _rr = [], _f + _df, _r + _dr
        while on(_ff, _rr):
            _ray.append(sq(_ff, _rr))
            _ff += _df
            _rr += _dr
        _rays.append(_ray)
    ROOK_RAYS.append(_rays)

# (white move table, black move table, white reverse-attack table, black reverse-attack table)
ELEPHANTS = {
    'alfil': (ALFIL_T, ALFIL_T, ALFIL_T, ALFIL_T),
    'silver': (SILVER_W_T, SILVER_B_T, SILVER_B_T, SILVER_W_T),
    'dabbaba': (DABBABA_T, DABBABA_T, DABBABA_T, DABBABA_T),
}

# Rough piece values in centipawns. The elephant value differs by hypothesis.
VAL = {P: 100, F: 180, N: 300, R: 480, K: 0}
ELE_VAL = {'alfil': 130, 'silver': 250, 'dabbaba': 140}
CENTER = [(3.5 - abs(3.5 - s % 8)) + (3.5 - abs(3.5 - s // 8)) for s in range(64)]
MATE = 100000


class Pos:
    def __init__(self, ele='alfil', setup='wiki'):
        b = [0] * 64
        back_w = [R, N, E, F, K, E, N, R]                 # raja e1, mantri d1
        back_b = [R, N, E, K, F, E, N, R] if setup == 'wiki' else back_w   # wiki: raja d8
        for f in range(8):
            b[sq(f, 0)] = back_w[f]
            b[sq(f, 1)] = P
            b[sq(f, 6)] = -P
            b[sq(f, 7)] = -back_b[f]
        self.b = b
        self.side = 1
        self.ele = ele
        self.et_w, self.et_b, self.er_w, self.er_b = ELEPHANTS[ele]
        self.kpos = {1: sq(4, 0), -1: sq(3, 7) if setup == 'wiki' else sq(4, 7)}
        self.halfmove = 0
        self.hist = []

    # ---------- move generation ----------
    def pseudo(self, side):
        b = self.b
        moves = []
        fwd = 1 if side == 1 else -1
        et = self.et_w if side == 1 else self.et_b
        for s in range(64):
            p = b[s]
            if p == 0 or (p > 0) != (side == 1):
                continue
            t = p if p > 0 else -p
            if t == P:
                f, r = s % 8, s // 8
                r2 = r + fwd
                if 0 <= r2 < 8:
                    d = sq(f, r2)
                    if b[d] == 0:
                        moves.append((s, d))
                    if f > 0 and b[d - 1] * side < 0:
                        moves.append((s, d - 1))
                    if f < 7 and b[d + 1] * side < 0:
                        moves.append((s, d + 1))
            elif t == R:
                for ray in ROOK_RAYS[s]:
                    for d in ray:
                        v = b[d]
                        if v == 0:
                            moves.append((s, d))
                        else:
                            if v * side < 0:
                                moves.append((s, d))
                            break
            else:
                tbl = KNIGHT_T if t == N else KING_T if t == K else FERZ_T if t == F else et
                for d in tbl[s]:
                    if b[d] * side <= 0:
                        moves.append((s, d))
        return moves

    def make(self, m):
        s, d = m
        b = self.b
        p, cap = b[s], b[d]
        t = p if p > 0 else -p
        if t == P and d // 8 == (7 if p > 0 else 0):
            b[d] = F if p > 0 else -F                    # promotion to mantri only
        else:
            b[d] = p
        b[s] = 0
        if t == K:
            self.kpos[1 if p > 0 else -1] = d
        self.hist.append((s, d, p, cap, self.halfmove))
        self.halfmove = 0 if (cap != 0 or t == P) else self.halfmove + 1
        self.side = -self.side

    def unmake(self):
        s, d, p, cap, hm = self.hist.pop()
        b = self.b
        b[s] = p
        b[d] = cap
        if p == K or p == -K:
            self.kpos[1 if p > 0 else -1] = s
        self.halfmove = hm
        self.side = -self.side

    def attacked(self, t, by):
        b = self.b
        for s in (PAWN_REV_W[t] if by == 1 else PAWN_REV_B[t]):
            if b[s] == by * P:
                return True
        for s in KNIGHT_T[t]:
            if b[s] == by * N:
                return True
        for s in KING_T[t]:
            if b[s] == by * K:
                return True
        for s in FERZ_T[t]:
            if b[s] == by * F:
                return True
        for s in (self.er_w if by == 1 else self.er_b)[t]:
            if b[s] == by * E:
                return True
        for ray in ROOK_RAYS[t]:
            for s in ray:
                v = b[s]
                if v != 0:
                    if v == by * R:
                        return True
                    break
        return False

    def in_check(self):
        return self.attacked(self.kpos[self.side], -self.side)

    def legal(self):
        side = self.side
        out = []
        for m in self.pseudo(side):
            self.make(m)
            if not self.attacked(self.kpos[side], -side):
                out.append(m)
            self.unmake()
        return out

    def fen(self):
        rows = []
        for r in range(7, -1, -1):
            row, empty = '', 0
            for f in range(8):
                v = self.b[sq(f, r)]
                if v == 0:
                    empty += 1
                    continue
                if empty:
                    row += str(empty)
                    empty = 0
                ch = FEN_LETTER[abs(v)]
                row += ch.upper() if v > 0 else ch
            if empty:
                row += str(empty)
            rows.append(row)
        return '/'.join(rows) + (' w' if self.side == 1 else ' b') + ' - - 0 1'


def uci(m, pos=None):
    s, d = m
    txt = 'abcdefgh'[s % 8] + str(s // 8 + 1) + 'abcdefgh'[d % 8] + str(d // 8 + 1)
    if pos is not None:
        p = pos.b[s]
        if abs(p) == P and d // 8 in (0, 7):
            txt += 'q'
    return txt


# ---------- evaluation and search ----------
def evaluate(pos):
    b = pos.b
    ev = ELE_VAL[pos.ele]
    score, wn, bn = 0, 0, 0
    wk, bk = pos.kpos[1], pos.kpos[-1]
    for s in range(64):
        p = b[s]
        if p == 0:
            continue
        t = p if p > 0 else -p
        if t == K:
            continue
        v = ev if t == E else VAL[t]
        adv = (s // 8) if p > 0 else (7 - s // 8)          # ranks advanced from own back rank
        if t == P:
            v += (adv - 1) * 10 + (20 if adv >= 5 else 0)
        elif t == N or t == F or t == E:
            v += CENTER[s] * 3 + min(max(adv - 1, 0), 4) * 5
        # small bonus for pieces close to the enemy king (pushes the game forward)
        ek = bk if p > 0 else wk
        if t != P and max(abs(s % 8 - ek % 8), abs(s // 8 - ek // 8)) <= 2:
            v += 10
        if p > 0:
            score += v
            wn += 1
        else:
            score -= v
            bn += 1
    if bn == 0 and wn > 0:
        score += 3000          # baring the enemy king wins
    if wn == 0 and bn > 0:
        score -= 3000
    return score * pos.side


def ordered(pos, moves):
    b = pos.b
    return sorted(moves, key=lambda m: -(10 * abs(b[m[1]]) - abs(b[m[0]])) if b[m[1]] else 0)


def quiesce(pos, alpha, beta, qd, stats):
    stats[0] += 1
    stand = evaluate(pos)
    if stand >= beta or qd == 0:
        return stand
    if stand > alpha:
        alpha = stand
    b, side = pos.b, pos.side
    for m in ordered(pos, [m for m in pos.pseudo(side) if b[m[1]] != 0]):
        pos.make(m)
        if pos.attacked(pos.kpos[side], -side):
            pos.unmake()
            continue
        sc = -quiesce(pos, -beta, -alpha, qd - 1, stats)
        pos.unmake()
        if sc >= beta:
            return sc
        if sc > alpha:
            alpha = sc
    return alpha


def negamax(pos, depth, alpha, beta, ply, stats):
    if depth == 0:
        return quiesce(pos, alpha, beta, 4, stats)
    stats[0] += 1
    moves = pos.legal()
    if not moves:
        return -MATE + ply if pos.in_check() else 0      # stalemate counted as a draw
    best = -10 ** 9
    for m in ordered(pos, moves):
        pos.make(m)
        sc = -negamax(pos, depth - 1, -beta, -alpha, ply + 1, stats)
        pos.unmake()
        if sc > best:
            best = sc
        if sc > alpha:
            alpha = sc
        if alpha >= beta:
            break
    return best


def choose(pos, depth, rng, noise=10, reps=None):
    stats = [0]
    best, best_sc = None, -10 ** 9
    alpha, beta = -10 ** 9, 10 ** 9
    for m in ordered(pos, pos.legal()):
        pos.make(m)
        sc = -negamax(pos, depth - 1, -beta, -alpha, 1, stats) + rng.uniform(-noise, noise)
        if reps:
            sc -= 50 * reps.get((tuple(pos.b), pos.side), 0)   # avoid repeating positions
        pos.unmake()
        if sc > best_sc:
            best_sc, best = sc, m
        if sc > alpha:
            alpha = sc
    return best, best_sc, stats[0]


# ---------- one full game ----------
def play_game(ele, depth, seed, setup='wiki', max_plies=400, random_plies=4):
    rng = random.Random(seed)
    pos = Pos(ele, setup)
    reps = {(tuple(pos.b), pos.side): 1}
    st = {'plies': 0, 'ele_moves': 0, 'ele_caps': 0, 'caps': 0, 'nodes': 0, 'result': 0, 'reason': ''}
    ele_sq = set()
    while True:
        moves = pos.legal()
        if not moves:
            if pos.in_check():
                st['result'], st['reason'] = -pos.side, 'checkmate'
            else:
                st['result'], st['reason'] = 0, 'stalemate'
            break
        if st['plies'] < random_plies:
            m = rng.choice(moves)
        else:
            m, _, n = choose(pos, depth, rng, reps=reps)
            st['nodes'] += n
        mover = pos.side
        piece, cap = abs(pos.b[m[0]]), pos.b[m[1]]
        if cap:
            st['caps'] += 1
        if piece == E:
            st['ele_moves'] += 1
            ele_sq.add((mover, m[1]))
            if cap:
                st['ele_caps'] += 1
        pos.make(m)
        st['plies'] += 1
        opp = pos.side
        opp_n = sum(1 for v in pos.b if v * opp > 0 and v != opp * K)
        my_n = sum(1 for v in pos.b if v * mover > 0 and v != mover * K)
        if opp_n == 0 and my_n == 0:
            st['result'], st['reason'] = 0, 'kings only'
            break
        if opp_n == 0:
            # Bare-king rule: a win, unless the bare side can bare the winner back at once
            if my_n == 1 and any(pos.b[mm[1]] != 0 for mm in pos.legal()):
                st['result'], st['reason'] = 0, 'both bared'
            else:
                st['result'], st['reason'] = mover, 'bare king'
            break
        key = (tuple(pos.b), pos.side)
        reps[key] = reps.get(key, 0) + 1
        if reps[key] >= 3:
            st['result'], st['reason'] = 0, 'repetition'
            break
        if pos.halfmove >= 100:
            st['result'], st['reason'] = 0, '50-move'
            break
        if st['plies'] >= max_plies:
            st['result'], st['reason'] = 0, 'move cap'
            break
    st['ele_squares'] = len(ele_sq)
    return st
