/* Plays the show's sound events offline: eight SIDs (left: even, right: odd) and the seven
 * sampler channels. For checking and for the preview film; the SID model is a plain one.
 *   sidmix events.bin samples.bin out.wav [only: s = SIDs, p = sampler] [show.reu]
 * With the .reu the sampler follows the Ultimate's hardware design to the letter: it reads the
 * sample table and the samples from there, and a one-shot stops at its length only if its loop
 * end is somewhere else (the loop end is tested first, and ends nothing). The envelopes follow
 * the design as well, with the real SID's delay when a new rate is below the running counter.
 * events: (u32 frame, u8 reg, u8 value)*; samples: u32 count, then per sample the 32-byte
 * record of the C64's table, u32 length in samples, 16-bit data. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define CLK 985248.0
#define SR 44100
typedef struct { uint32_t acc, shift; int env, st, rate, expc; double lvl; } Voice;
typedef struct { uint8_t r[32]; Voice v[3]; double lp, bp; } Sid;
static Sid sid[8];
static const int base[8] = {0x00, 0x20, 0x80, 0xA0, 0x40, 0x60, 0xC0, 0xE0};
static const int per[16] = {8, 31, 62, 94, 148, 219, 266, 312, 391, 976, 1953, 3125, 3906, 11719, 19531, 31250};
static uint8_t *reu; static long nreu;
typedef struct { int on, loop; double pos, step; int vol, pan; int16_t *d; int n, a, b; uint16_t div; long at; } Chan;
static Chan ch[7];
static uint8_t (*rec)[32]; static int16_t **sd; static int *sn; static int ns;
static double L, Rr;

static int expp(int e) { return e > 93 ? 1 : e > 54 ? 2 : e > 26 ? 4 : e > 14 ? 8 : e > 6 ? 16 : e > 0 ? 30 : 1; }
#define SMP(c, p) (reu ? ((c)->at + 2L * (p) + 1 < nreu ? (int16_t)(reu[(c)->at + 2L * (p)] | reu[(c)->at + 2L * (p) + 1] << 8) : 0) : (p) < (c)->n ? (c)->d[p] : 0)
static void sidstep(Sid *s, int cyc, double *out) {
    double sum = 0, fsum = 0;
    for (int i = 0; i < 3; i++) {
        uint8_t *r = s->r + i * 7; Voice *v = &s->v[i];
        int fr = r[0] | r[1] << 8, pw = (r[2] | r[3] << 8) & 0xfff, c = r[4];
        uint32_t old = v->acc; if (c & 8) v->acc = 0; else v->acc = (v->acc + (uint32_t)fr * cyc) & 0xffffff;
        uint32_t steps = ((old & 0xfffff) + (uint32_t)fr * cyc) >> 20; if (steps > 24) steps = 24;
        for (uint32_t k = 0; k < steps; k++) { uint32_t b = ((v->shift >> 22) ^ (v->shift >> 17)) & 1; v->shift = ((v->shift << 1) | b) & 0x7fffff; }
        for (int rem = cyc; ; ) {                             /* st: 0 release, 1 attack, 2 decay */
            if (!(c & 1)) v->st = 0; else if (v->st == 0) v->st = 1;
            int p = per[v->st == 1 ? r[5] >> 4 : v->st == 2 ? r[5] & 15 : r[6] & 15];
            int d = v->rate <= p ? p - v->rate + 1 : 32768 - v->rate + p + 1;
            if (d > rem) { v->rate = (v->rate + rem) & 32767; break; }
            rem -= d; v->rate = 0;
            if (v->st == 1) { v->expc = 0; if (++v->env >= 255) { v->env = 255; v->st = 2; } }
            else if (++v->expc >= expp(v->env)) { v->expc = 0; if (v->env > 0 && !(v->st == 2 && v->env == (r[6] >> 4) * 17)) v->env--; }
        }
        double w = 0; int any = 0; double a = v->acc / 16777216.0, dt = fr * CLK / 16777216.0 / SR;
        #define BLEP(x) ((x) < dt ? (2*(x)/dt - (x)*(x)/dt/dt - 1) : (x) > 1 - dt ? (((x)-1)*((x)-1)/dt/dt + 2*((x)-1)/dt + 1) : 0)
        if (c & 0x10) { double q = a; if (c & 4) { uint32_t m = s->v[(i + 2) % 3].acc; if (m & 0x800000) q = fmod(a + .5, 1); } w += q < .5 ? 4 * q - 1 : 3 - 4 * q; any++; }
        if (c & 0x20) { w += 2 * a - 1 - (dt > 0 ? BLEP(a) : 0); any++; }
        if (c & 0x40) { double d = pw / 4096.0, z = a < d ? -1 : 1, a2 = fmod(a - d + 1, 1); if (dt > 0) z += -BLEP(a) + BLEP(a2); w += z; any++; }
        if (c & 0x80) { w += ((v->shift >> 15) & 255) / 127.5 - 1; any++; }
        if (any > 1) w /= any;
        v->lvl += (v->env / 255.0 - v->lvl) * .5;
        double o = any ? w * v->lvl : 0;
        if (s->r[0x17] >> i & 1) fsum += o; else if (!(i == 2 && s->r[0x18] & 0x80)) sum += o;
    }
    int co = (s->r[0x15] & 7) | s->r[0x16] << 3; double f = 2 * sin(M_PI * fmin((30 + co * 5.8) / (SR * 2.0), .22)), q = 1.0 / (.707 + (s->r[0x17] >> 4) / 15.0 * 1.6);
    for (int k = 0; k < 2; k++) { double hp = fsum - s->lp - q * s->bp; s->bp += f * hp; s->lp += f * s->bp; if (k) { int m = s->r[0x18]; if (m & 0x10) sum += s->lp; if (m & 0x20) sum += s->bp; if (m & 0x40) sum += hp; } }
    *out += sum * (s->r[0x18] & 15) / 15.0;
}
static void put(int reg, int v) {
    int k = reg & 31;
    if (k >= 0x1b) {
        Chan *c = &ch[reg >> 5];
        if (k == 0x1f) { memset(c, 0, sizeof *c); if (v >= ns) return; uint8_t *r = reu ? reu + 0x3000 + v * 32 : rec[v]; c->at = r[5] << 16 | r[6] << 8 | r[7]; c->on = r[0] & 1; c->loop = r[0] >> 1 & 1; c->vol = r[1]; c->pan = r[2]; c->d = sd[v]; c->n = reu ? (r[9] << 16 | r[10] << 8 | r[11]) / 2 : sn[v];
            c->a = (r[0x11] << 16 | r[0x12] << 8 | r[0x13]) / 2; c->b = (r[0x15] << 16 | r[0x16] << 8 | r[0x17]) / 2; c->div = r[14] << 8 | r[15]; }
        else if (k == 0x1b) c->div = (c->div & 0xff00) | v; else if (k == 0x1c) c->div = (c->div & 255) | v << 8;
        else if (k == 0x1d) c->on = v & 1; else c->vol = v;
        c->step = c->div ? 6250000.0 / (c->div + 2) / SR : 0; return;
    }
    for (int i = 0; i < 8; i++) if ((reg & 0xe0) == base[i]) {
        sid[i].r[k] = v; if (k < 21 && k % 7 == 4 && v & 8) sid[i].v[k / 7].acc = 0;   /* a frame's writes are microseconds apart: long enough for the test bit */
    }
}
int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "rb"); fseek(f, 0, SEEK_END); long n = ftell(f) / 6; rewind(f); uint8_t *ev = malloc(n * 6); fread(ev, 6, n, f); fclose(f);
    f = fopen(argv[2], "rb"); fread(&ns, 4, 1, f); rec = calloc(ns + 1, 32); sd = calloc(ns + 1, 8); sn = calloc(ns + 1, 4);
    for (int i = 0; i < ns; i++) { fread(rec[i], 32, 1, f); fread(&sn[i], 4, 1, f); sd[i] = malloc(sn[i] * 2); fread(sd[i], 2, sn[i], f); } fclose(f);
    int s_on = argc < 5 || strchr(argv[4], 's'), p_on = argc < 5 || strchr(argv[4], 'p');
    if (argc > 5) { FILE *g = fopen(argv[5], "rb"); if (!g) return perror(argv[5]), 1; reu = malloc(1 << 24); nreu = fread(reu, 1, 1 << 24, g); fclose(g); }
    uint32_t last = 0; for (long i = 0; i < n; i++) { uint32_t fr; memcpy(&fr, ev + i * 6, 4); if (fr > last) last = fr; }
    long N = (long)((last + 1) * 19656.0 / CLK * SR); f = fopen(argv[3], "wb");
    uint32_t h[11] = {0x46464952, 36 + N * 4, 0x45564157, 0x20746d66, 16, 0x00020001, SR, SR * 4, 0x00100004, 0x61746164, N * 4}; fwrite(h, 4, 11, f);
    for (int i = 0; i < 8; i++) for (int k = 0; k < 3; k++) sid[i].v[k].shift = 0x7ffff8, sid[i].v[k].st = 0;
    double cyc = 0; long e = 0, clip = 0; double hpl = 0, hpr = 0;
    for (long t = 0; t < N; t++) {
        uint32_t fr = (uint32_t)(t / (double)SR * CLK / 19656.0);
        while (e < n) { uint32_t q; memcpy(&q, ev + e * 6, 4); if (q > fr) break; put(ev[e * 6 + 4], ev[e * 6 + 5]); e++; }
        cyc += CLK / SR; int c = (int)cyc; cyc -= c;
        double l = 0, r = 0;
        if (s_on) { double a = 0, b = 0; for (int i = 0; i < 8; i++) sidstep(&sid[i], c, i & 1 ? &b : &a); l = (a * .8 + b * .2) * .115; r = (b * .8 + a * .2) * .115; }
        if (p_on) for (int i = 0; i < 7; i++) { Chan *c2 = &ch[i]; if (!c2->on || !c2->d) continue; int p = (int)c2->pos; double u = c2->pos - p; double x = SMP(c2, p) * (1 - u) + SMP(c2, p + 1) * u; x *= c2->vol / 63.0 / 32768 * .42;
            double pn = c2->pan / 15.0; l += x * fmin(1, 2 * (1 - pn)); r += x * fmin(1, 2 * pn); c2->pos += c2->step; if (c2->loop && c2->pos >= c2->b) c2->pos -= c2->b - c2->a; else if (!c2->loop && c2->pos >= c2->n - 1 && !(reu && c2->b == c2->n)) c2->on = 0; }
        hpl += (l - hpl) * .0012; hpr += (r - hpr) * .0012; l -= hpl; r -= hpr;
        if (fabs(l) > 1 || fabs(r) > 1) clip++;
        l = tanh(l); r = tanh(r); int16_t o[2] = {(int16_t)(l * 32000), (int16_t)(r * 32000)}; fwrite(o, 2, 2, f);
    }
    fclose(f); fprintf(stderr, "%.1f s, %ld samples over full scale\n", N / (double)SR, clip); return 0;
}
