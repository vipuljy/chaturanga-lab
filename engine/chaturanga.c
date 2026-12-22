/* Chaturanga Lab - fast self-play engine for ancient Indian chess.
 * Three historical hypotheses for the elephant (gaja): 0 = alfil (2-square diagonal leap),
 * 1 = silver (1 diagonal or 1 straight forward), 2 = dabbaba (2-square orthogonal leap).
 * Everything else is held constant. Board index = rank*8 + file, rank 0 = White's back rank.
 * Usage: ./chat perft <ele> <depth>
 *        ./chat play <ele> <games> <seed> <depth> <node_limit> <random_plies> [remove|-] [options]
 * Options (v2; leaving them out reproduces the v1 games exactly):
 *   black=<ele>    Black uses a different elephant from White (head-to-head games)
 *   evw=<cp> evb=<cp>  elephant value used in the evaluation, per colour (v1: alfil 130, silver 250, dabbaba 140)
 *   corner=1       elephants on a/h, chariots on c/f (al-Adli's description of the Indian array)
 *   adli=1         al-Adli's Indian endings: baring wins at once; a stalemated player wins
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>

#define P 1
#define F 2
#define E 3
#define N 4
#define R 5
#define K 6
#define MATE 100000
#define INF 1000000
#define TTSIZE (1 << 20)

typedef struct { int from, to, score; } Move;
typedef struct { int from, to, piece, cap, hm; uint64_t key; } Undo;
typedef struct { uint64_t key; int score, best; short depth; char flag; } TTE;

static int board[64], side, kpos[2], halfmove, ele, ele_b = -1, corner, adli, evw = -1, evb = -1;
static const int V1VAL[3] = {130, 250, 140};
static int kn_t[64][8], kn_n[64], kg_t[64][8], kg_n[64], fz_t[64][8], fz_n[64];
static int alf_t[64][8], alf_n[64], dab_t[64][8], dab_n[64], svw_t[64][8], svw_n[64], svb_t[64][8], svb_n[64];
static int pw_t[64][8], pw_n[64], pb_t[64][8], pb_n[64];
static int (*ew_t)[8], *ew_n, (*eb_t)[8], *eb_n, (*rw_t)[8], *rw_n, (*rb_t)[8], *rb_n;
static int ray_t[64][4][8], ray_n[64][4], center3[64];
static uint64_t zob[13][64], zside, key;
static Undo ustack[2048];
static int sp;
static uint64_t hist_keys[4096];
static int hist_n;
static TTE *tt;
static int killers[128][2];
static long nodes, nodelimit;
static int stop, root_side, contempt = 20;
static uint64_t rng_state;
static int remove_sq[8], n_remove;

static uint64_t rnd(void) {
    rng_state ^= rng_state >> 12; rng_state ^= rng_state << 25; rng_state ^= rng_state >> 27;
    return rng_state * 2685821657736338717ULL;
}

static void fill(int t[64][8], int *n, const int d[][2], int nd) {
    for (int s = 0; s < 64; s++) {
        int f = s % 8, r = s / 8;
        n[s] = 0;
        for (int i = 0; i < nd; i++) {
            int ff = f + d[i][0], rr = r + d[i][1];
            if (ff >= 0 && ff < 8 && rr >= 0 && rr < 8) t[s][n[s]++] = rr * 8 + ff;
        }
    }
}

static void init_tables(void) {
    static const int kg[8][2] = {{1,0},{-1,0},{0,1},{0,-1},{1,1},{1,-1},{-1,1},{-1,-1}};
    static const int fz[4][2] = {{1,1},{1,-1},{-1,1},{-1,-1}};
    static const int kn[8][2] = {{1,2},{2,1},{-1,2},{-2,1},{1,-2},{2,-1},{-1,-2},{-2,-1}};
    static const int al[4][2] = {{2,2},{2,-2},{-2,2},{-2,-2}};
    static const int db[4][2] = {{2,0},{-2,0},{0,2},{0,-2}};
    static const int sw[5][2] = {{0,1},{1,1},{-1,1},{1,-1},{-1,-1}};
    static const int sb[5][2] = {{0,-1},{1,-1},{-1,-1},{1,1},{-1,1}};
    static const int pw[2][2] = {{1,-1},{-1,-1}};   /* squares a White pawn attacks t from */
    static const int pb[2][2] = {{1,1},{-1,1}};
    fill(kg_t, kg_n, kg, 8); fill(fz_t, fz_n, fz, 4); fill(kn_t, kn_n, kn, 8);
    fill(alf_t, alf_n, al, 4); fill(dab_t, dab_n, db, 4);
    fill(svw_t, svw_n, sw, 5); fill(svb_t, svb_n, sb, 5);
    fill(pw_t, pw_n, pw, 2); fill(pb_t, pb_n, pb, 2);
    static const int dirs[4][2] = {{1,0},{-1,0},{0,1},{0,-1}};
    for (int s = 0; s < 64; s++) {
        int f = s % 8, r = s / 8;
        for (int d = 0; d < 4; d++) {
            ray_n[s][d] = 0;
            int ff = f + dirs[d][0], rr = r + dirs[d][1];
            while (ff >= 0 && ff < 8 && rr >= 0 && rr < 8) {
                ray_t[s][d][ray_n[s][d]++] = rr * 8 + ff;
                ff += dirs[d][0]; rr += dirs[d][1];
            }
        }
        center3[s] = (int)(3.0 * ((3.5 - fabs(3.5 - f)) + (3.5 - fabs(3.5 - r))));
    }
    rng_state = 0x1234567ULL;
    for (int p = 0; p < 13; p++) for (int s = 0; s < 64; s++) zob[p][s] = rnd();
    zside = rnd();
}

static void set_ele(void) {
    if (ele_b < 0) ele_b = ele;
    if (evw < 0) evw = V1VAL[ele];
    if (evb < 0) evb = V1VAL[ele_b];
    /* e?_t: moves of that colour's elephant; r?_t: squares from which it attacks a target.
       The leapers are symmetric; the reverse of a White silver step is a Black silver step. */
    if (ele == 0) { ew_t = rw_t = alf_t; ew_n = rw_n = alf_n; }
    else if (ele == 1) { ew_t = svw_t; ew_n = svw_n; rw_t = svb_t; rw_n = svb_n; }
    else { ew_t = rw_t = dab_t; ew_n = rw_n = dab_n; }
    if (ele_b == 0) { eb_t = rb_t = alf_t; eb_n = rb_n = alf_n; }
    else if (ele_b == 1) { eb_t = svb_t; eb_n = svb_n; rb_t = svw_t; rb_n = svw_n; }
    else { eb_t = rb_t = dab_t; eb_n = rb_n = dab_n; }
}

static void setup(void) {
    static const int bw[8] = {R, N, E, F, K, E, N, R};   /* raja e1 */
    static const int bb[8] = {R, N, E, K, F, E, N, R};   /* raja d8 (per Wikipedia's setup) */
    memset(board, 0, sizeof board);
    for (int f = 0; f < 8; f++) {
        board[f] = bw[f]; board[8 + f] = P; board[48 + f] = -P; board[56 + f] = -bb[f];
    }
    if (corner) for (int r = 0; r < 64; r += 56) {          /* swap elephants and chariots */
        int t = board[r]; board[r] = board[r + 2]; board[r + 2] = t;
        t = board[r + 7]; board[r + 7] = board[r + 5]; board[r + 5] = t;
    }
    for (int i = 0; i < n_remove; i++) board[remove_sq[i]] = 0;
    side = 1; kpos[0] = 4; kpos[1] = 59; halfmove = 0; sp = 0;
    key = 0;
    for (int s = 0; s < 64; s++) if (board[s]) key ^= zob[board[s] + 6][s];
    hist_n = 0; hist_keys[hist_n++] = key;
}

static void make(int from, int to) {
    Undo *u = &ustack[sp++];
    int p = board[from], t = abs(p), np = p;
    u->from = from; u->to = to; u->piece = p; u->cap = board[to]; u->hm = halfmove; u->key = key;
    key ^= zob[p + 6][from];
    if (u->cap) key ^= zob[u->cap + 6][to];
    if (t == P && ((p > 0 && to / 8 == 7) || (p < 0 && to / 8 == 0))) np = p > 0 ? F : -F;
    board[to] = np; board[from] = 0;
    key ^= zob[np + 6][to];
    if (t == K) kpos[p > 0 ? 0 : 1] = to;
    halfmove = (u->cap || t == P) ? 0 : halfmove + 1;
    side = -side; key ^= zside;
    hist_keys[hist_n++] = key;
}

static void unmake(void) {
    Undo *u = &ustack[--sp];
    board[u->from] = u->piece; board[u->to] = u->cap;
    if (abs(u->piece) == K) kpos[u->piece > 0 ? 0 : 1] = u->from;
    halfmove = u->hm; key = u->key; side = -side; hist_n--;
}

static int attacked(int t, int by) {
    int i, s;
    if (by == 1) { for (i = 0; i < pw_n[t]; i++) if (board[pw_t[t][i]] == P) return 1; }
    else { for (i = 0; i < pb_n[t]; i++) if (board[pb_t[t][i]] == -P) return 1; }
    for (i = 0; i < kn_n[t]; i++) if (board[kn_t[t][i]] == by * N) return 1;
    for (i = 0; i < kg_n[t]; i++) if (board[kg_t[t][i]] == by * K) return 1;
    for (i = 0; i < fz_n[t]; i++) if (board[fz_t[t][i]] == by * F) return 1;
    if (by == 1) { for (i = 0; i < rw_n[t]; i++) if (board[rw_t[t][i]] == E) return 1; }
    else { for (i = 0; i < rb_n[t]; i++) if (board[rb_t[t][i]] == -E) return 1; }
    for (int d = 0; d < 4; d++)
        for (i = 0; i < ray_n[t][d]; i++) {
            s = ray_t[t][d][i];
            if (board[s]) { if (board[s] == by * R) return 1; break; }
        }
    return 0;
}

#define ADD(a, b) do { mv[n].from = (a); mv[n].to = (b); mv[n].score = 0; n++; } while (0)
static int gen(Move *mv, int caps_only) {
    int n = 0, sd = side;
    for (int s = 0; s < 64; s++) {
        int p = board[s];
        if (!p || (p > 0) != (sd == 1)) continue;
        int t = abs(p);
        if (t == P) {
            int f = s % 8, r2 = s / 8 + (sd == 1 ? 1 : -1);
            if (r2 < 0 || r2 > 7) continue;
            int d = r2 * 8 + f;
            if (!caps_only && board[d] == 0) ADD(s, d);
            if (f > 0 && board[d - 1] * sd < 0) ADD(s, d - 1);
            if (f < 7 && board[d + 1] * sd < 0) ADD(s, d + 1);
        } else if (t == R) {
            for (int dd = 0; dd < 4; dd++)
                for (int i = 0; i < ray_n[s][dd]; i++) {
                    int d = ray_t[s][dd][i], v = board[d];
                    if (!v) { if (!caps_only) ADD(s, d); }
                    else { if (v * sd < 0) ADD(s, d); break; }
                }
        } else {
            int (*tb)[8] = t == N ? kn_t : t == K ? kg_t : t == F ? fz_t : (sd == 1 ? ew_t : eb_t);
            int *tn = t == N ? kn_n : t == K ? kg_n : t == F ? fz_n : (sd == 1 ? ew_n : eb_n);
            for (int i = 0; i < tn[s]; i++) {
                int d = tb[s][i], v = board[d];
                if (!v) { if (!caps_only) ADD(s, d); }
                else if (v * sd < 0) ADD(s, d);
            }
        }
    }
    return n;
}

static int legal_moves(Move *out) {
    Move mv[160];
    int n = gen(mv, 0), k = 0, me = side;
    for (int i = 0; i < n; i++) {
        make(mv[i].from, mv[i].to);
        if (!attacked(kpos[me == 1 ? 0 : 1], -me)) out[k++] = mv[i];
        unmake();
    }
    return k;
}

static int evaluate(void) {
    static const int val[7] = {0, 100, 180, 0, 300, 480, 0};
    int score = 0, wn = 0, bn = 0, wk = kpos[0], bk = kpos[1];
    for (int s = 0; s < 64; s++) {
        int p = board[s];
        if (!p) continue;
        int t = abs(p);
        if (t == K) continue;
        int v = t == E ? (p > 0 ? evw : evb) : val[t];
        int adv = p > 0 ? s / 8 : 7 - s / 8;
        if (t == P) v += (adv - 1) * 10 + (adv >= 5 ? 20 : 0);
        else if (t == N || t == F || t == E) { int a = adv - 1; if (a < 0) a = 0; if (a > 4) a = 4; v += center3[s] + a * 5; }
        int ek = p > 0 ? bk : wk;
        if (t != P) { int df = abs(s % 8 - ek % 8), dr = abs(s / 8 - ek / 8); if ((df > dr ? df : dr) <= 2) v += 10; }
        if (p > 0) { score += v; wn++; } else { score -= v; bn++; }
    }
    if (bn == 0 && wn > 0) score += 3000;     /* baring the enemy king wins */
    if (wn == 0 && bn > 0) score -= 3000;
    return score * side;
}

static int drawscore(void) { return side == root_side ? -contempt : contempt; }

static void score_moves(Move *mv, int n, int ply, int ttmove) {
    for (int i = 0; i < n; i++) {
        int m = mv[i].from * 64 + mv[i].to, cap = board[mv[i].to];
        if (m == ttmove) mv[i].score = 1000000;
        else if (cap) mv[i].score = 100000 + 100 * abs(cap) - abs(board[mv[i].from]);
        else if (ply < 128 && killers[ply][0] == m) mv[i].score = 90000;
        else if (ply < 128 && killers[ply][1] == m) mv[i].score = 80000;
        else mv[i].score = 0;
    }
}

static void pick(Move *mv, int n, int i) {
    int b = i;
    for (int j = i + 1; j < n; j++) if (mv[j].score > mv[b].score) b = j;
    Move t = mv[i]; mv[i] = mv[b]; mv[b] = t;
}

static int quiesce(int alpha, int beta, int ply) {
    nodes++;
    int stand = evaluate();
    if (stand >= beta) return stand;
    if (stand > alpha) alpha = stand;
    if (ply >= 100) return stand;
    Move mv[160];
    int n = gen(mv, 1), me = side;
    score_moves(mv, n, ply, -1);
    for (int i = 0; i < n; i++) {
        pick(mv, n, i);
        make(mv[i].from, mv[i].to);
        if (attacked(kpos[me == 1 ? 0 : 1], -me)) { unmake(); continue; }
        int sc = -quiesce(-beta, -alpha, ply + 1);
        unmake();
        if (sc >= beta) return sc;
        if (sc > alpha) alpha = sc;
    }
    return alpha;
}

static int negamax(int depth, int alpha, int beta, int ply) {
    if (ply > 0) {
        if (halfmove >= 100) return drawscore();
        for (int i = hist_n - 3; i >= 0 && i >= hist_n - 1 - halfmove; i -= 2)
            if (hist_keys[i] == key) return drawscore();
    }
    if (depth <= 0) return quiesce(alpha, beta, ply);
    nodes++;
    if (nodelimit && nodes > nodelimit) stop = 1;
    if (stop) return 0;
    TTE *e = &tt[key & (TTSIZE - 1)];
    int ttmove = -1;
    if (e->key == key) {
        ttmove = e->best;
        if (e->depth >= depth && ply > 0) {
            int s = e->score;
            if (s > MATE - 1000) s -= ply; else if (s < -MATE + 1000) s += ply;
            if (e->flag == 0) return s;
            if (e->flag == 1 && s >= beta) return s;
            if (e->flag == 2 && s <= alpha) return s;
        }
    }
    Move mv[160];
    int n = gen(mv, 0), legal = 0, best = -INF, bestm = -1, a0 = alpha, me = side;
    score_moves(mv, n, ply, ttmove);
    for (int i = 0; i < n; i++) {
        pick(mv, n, i);
        make(mv[i].from, mv[i].to);
        if (attacked(kpos[me == 1 ? 0 : 1], -me)) { unmake(); continue; }
        legal++;
        int sc = -negamax(depth - 1, -beta, -alpha, ply + 1);
        unmake();
        if (stop) return 0;
        if (sc > best) { best = sc; bestm = mv[i].from * 64 + mv[i].to; }
        if (sc > alpha) alpha = sc;
        if (alpha >= beta) {
            int m = mv[i].from * 64 + mv[i].to;
            if (!board[mv[i].to] && ply < 128 && killers[ply][0] != m) { killers[ply][1] = killers[ply][0]; killers[ply][0] = m; }
            break;
        }
    }
    if (!legal) return attacked(kpos[me == 1 ? 0 : 1], -me) ? -MATE + ply : adli ? MATE - ply : drawscore();   /* stalemate = draw (v1) or a win for the stalemated side */
    int st = best;
    if (st > MATE - 1000) st += ply; else if (st < -MATE + 1000) st -= ply;
    e->key = key; e->depth = depth; e->score = st; e->best = bestm;
    e->flag = best <= a0 ? 2 : best >= beta ? 1 : 0;
    return best;
}

static void search_root(int maxdepth, long nlimit, int *from, int *to) {
    nodes = 0; nodelimit = nlimit; stop = 0; root_side = side;
    memset(killers, 0, sizeof killers);
    int bf = -1, bt = -1;
    for (int d = 1; d <= maxdepth; d++) {
        negamax(d, -INF, INF, 0);
        if (stop && d > 1) break;
        TTE *e = &tt[key & (TTSIZE - 1)];
        if (e->key == key && e->best >= 0) { bf = e->best / 64; bt = e->best % 64; }
        if (stop) break;
    }
    if (bf < 0) { Move lm[160]; legal_moves(lm); bf = lm[0].from; bt = lm[0].to; }
    *from = bf; *to = bt;
}

static long perft(int d) {
    Move lm[160];
    int n = legal_moves(lm);
    if (d == 1) return n;
    long c = 0;
    for (int i = 0; i < n; i++) { make(lm[i].from, lm[i].to); c += perft(d - 1); unmake(); }
    return c;
}

static void play_game(int depth, long nl, int random_plies, int maxplies) {
    memset(tt, 0, sizeof(TTE) * TTSIZE);
    setup();
    int emw = 0, ecw = 0, plies = 0, ele_moves = 0, ele_caps = 0, caps = 0, result = 0, ele_lost_w = 0, ele_lost_b = 0;
    const char *reason = "";
    for (;;) {
        Move lm[160];
        int n = legal_moves(lm), from, to;
        if (!n) {
            if (attacked(kpos[side == 1 ? 0 : 1], -side)) { result = -side; reason = "checkmate"; }
            else { result = adli ? side : 0; reason = "stalemate"; }
            break;
        }
        if (plies < random_plies) { int i = (int)(rnd() % n); from = lm[i].from; to = lm[i].to; }
        else search_root(depth, nl, &from, &to);
        int mover = side, piece = abs(board[from]), cap = board[to];
        if (cap) { caps++; if (cap == E) ele_lost_w++; if (cap == -E) ele_lost_b++; }
        if (piece == E) { ele_moves++; if (cap) ele_caps++; if (mover == 1) { emw++; if (cap) ecw++; } }
        make(from, to);
        plies++;
        int opp = side, oppn = 0, myn = 0;
        for (int s = 0; s < 64; s++) {
            int v = board[s];
            if (!v || abs(v) == K) continue;
            if ((v > 0) == (opp == 1)) oppn++; else myn++;
        }
        if (oppn == 0 && myn == 0) { result = 0; reason = "kings_only"; break; }
        if (oppn == 0) {
            if (myn == 1 && !adli) {
                Move l2[160];
                int n2 = legal_moves(l2), capok = 0;
                for (int j = 0; j < n2; j++) if (board[l2[j].to]) { capok = 1; break; }
                if (capok) { result = 0; reason = "both_bared"; break; }
            }
            result = mover; reason = "bare_king"; break;
        }
        int reps = 0;
        for (int i = hist_n - 1; i >= 0; i--) if (hist_keys[i] == key) reps++;
        if (reps >= 3) { result = 0; reason = "repetition"; break; }
        if (halfmove >= 100) { result = 0; reason = "50_move"; break; }
        if (plies >= maxplies) { result = 0; reason = "move_cap"; break; }
    }
    static const int mv_[7] = {0, 100, 180, 0, 300, 480, 0};
    int mat = 0;
    for (int s = 0; s < 64; s++) { int v = board[s], t = abs(v); if (!v || t == K) continue; mat += (v > 0 ? 1 : -1) * (t == E ? (v > 0 ? evw : evb) : mv_[t]); }
    printf("%d %s %d %d %d %d %d %d %d %d %d\n", result, reason, plies, ele_moves, ele_caps, caps, ele_lost_w, ele_lost_b, mat, emw, ecw);
    fflush(stdout);
}

int main(int argc, char **argv) {
    init_tables();
    tt = calloc(TTSIZE, sizeof(TTE));
    if (argc >= 4 && !strcmp(argv[1], "perft")) {
        ele = atoi(argv[2]); set_ele(); setup();
        for (int d = 1; d <= atoi(argv[3]); d++) printf("perft %d = %ld\n", d, perft(d));
        return 0;
    }
    if (argc >= 8 && !strcmp(argv[1], "play")) {
        ele = atoi(argv[2]);
        for (int i = 9; i < argc; i++) {
            if (sscanf(argv[i], "black=%d", &ele_b) == 1 || sscanf(argv[i], "evw=%d", &evw) == 1 ||
                sscanf(argv[i], "evb=%d", &evb) == 1 || sscanf(argv[i], "corner=%d", &corner) == 1 ||
                sscanf(argv[i], "adli=%d", &adli) == 1) continue;
            fprintf(stderr, "unknown option %s\n", argv[i]); return 1;
        }
        set_ele();
        if (argc >= 9 && strcmp(argv[8], "-")) { char *p = argv[8]; while (*p && n_remove < 8) { remove_sq[n_remove++] = (int)strtol(p, &p, 10); if (*p == ',') p++; } }
        int games = atoi(argv[3]), depth = atoi(argv[5]), rp = atoi(argv[7]);
        unsigned long long seed = strtoull(argv[4], 0, 10);
        long nl = atol(argv[6]);
        for (int g = 0; g < games; g++) {
            rng_state = seed * 1000003ULL + (unsigned long long)g * 0x9E3779B97F4A7C15ULL + 1;
            play_game(depth, nl, rp, 400);
        }
        return 0;
    }
    fprintf(stderr, "usage: chat perft <ele> <depth> | chat play <ele> <games> <seed> <depth> <nodes> <random_plies>\n");
    return 1;
}
