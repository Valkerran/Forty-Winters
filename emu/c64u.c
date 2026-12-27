/* A small emulator of the parts of a C64 Ultimate that this demo uses.
 *
 * Not a general C64: it models the timing measured on the real machine
 * (probes/): 63 usable CPU cycles per phi2 at 64 MHz, CIA accesses that wait for
 * phi2, colour register writes that take effect at the pixel they happen in,
 * REU DMA at 4.36 bytes per phi2 (fetch), and the command interface's palette
 * commands. The VIC only shows its idle state ($D021) and borders ($D020).
 *
 *   c64u demo.prg demo.reu [-f frames] [-v raw rgb file or -] [-l event log] [-s first frame]  [-w] [-k frame:keys]
 *
 * -k 500:SR presses keys at frame 500: S = RUN/STOP, Q, R = RESTORE,
 * T = RESTORE again and again. When the program starts BASIC it says what state it leaves the machine in, and stops. -P n: the palette at power on
 * (0 the factory's, 1 another C64 palette, 2 one of the show's).
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64_;
#define CPP 63            /* CPU cycles per phi2 */
#define EARLY 91           /* measured on the HDMI picture against a text screen: colours show 11.5 pixels further left than the cycles say */
#define LINE (63 * CPP)
#define FRAME (312 * LINE)
#define W 384
#define H 272
#define TOP 16            /* first raster line in the picture */

static u8 ram[65536], io[4096], *reu;
static u64_ t;            /* CPU cycles since power on */
static u8 A, X, Y, S = 0xFD, P = 0x24; static u16 PC;
static u8 pal[16][3];
static u8 fb[H][W][3];
static u64_ painted;      /* pixels up to this time are drawn */
static u8 irqlatch; static int rline = 0;
static FILE *vlog; static int wantwarn;
static long frames_done, late_lines, total_lines, phase_bad;
static int border_open;

/* CIA 1 timer A (the only timer the demo uses) */
static u16 ta_latch; static u64_ ta_start; static int ta_on; static u8 cia_mask, cia_flag; static u64_ ta_next;
/* CIA 2 timer A, free running */
static u16 tb_latch = 0xffff; static u64_ tb_start; static int tb_on;

/* UCI */
static u8 cmd[1024]; static int cmdn; static u8 ucist; static u64_ uci_done; static u8 stat[8], resp[48]; static int statr, statn, respr, respn;
static u8 keyrow = 0xff; static int nmi, nmiheld, nmibad;
static u8 defpal[16][3] = {{0,0,0},{0xf7,0xf7,0xf7},{0x8d,0x2f,0x34},{0x6a,0xd4,0xcd},{0x98,0x35,0xa4},{0x4c,0xb4,0x42},{0x2c,0x29,0xb1},{0xef,0xef,0x5d},{0x98,0x4e,0x20},{0x5b,0x38,0},{0xd1,0x67,0x6d},{0x4a,0x4a,0x4a},{0x7b,0x7b,0x7b},{0x9f,0xef,0x93},{0x6d,0x6a,0xef},{0xb2,0xb2,0xb2}}, startpal[16][3];
static u8 sidreg[0x400], smpreg[0x100], leds[256];

static void warn(const char *m) { if (wantwarn) fprintf(stderr, "[frame %ld line %d] pc=%04x %s\n", (long)(t / FRAME), (int)(t % FRAME / LINE), PC, m); }

static inline int visible_y(int line) { return line - TOP; }

/* cycle 1 of a line starts at X = 404; the 40 column window is X 24..343 */
static void paint(u64_ until) {
    while (painted < until) {
        /* pixel index within the frame: 504 per line, one per 7.875 CPU cycles */
        u64_ ph = painted / CPP; int sub = (int)(painted % CPP);
        int line = (int)(ph / 63 % 312), cyc = (int)(ph % 63);
        int px = sub * 8 / CPP;
        int x = (404 + cyc * 8 + px) % 504;
        int y = visible_y(line);
        /* the picture runs from X = 488 (left border) to X = 367 */
        int sx = x >= 488 ? x - 488 : x + 16;
        /* X wraps inside the raster line: pixels before the wrap belong to the line above */
        if (y >= 0 && y < H && sx >= 0 && sx < W && !(x >= 404 && x < 488)) {
            int in = border_open && line >= 51 && line < 251 && x >= 24 && x < 344;
            u8 *c = pal[(in ? io[0x021] : io[0x020]) & 15];
            memcpy(fb[y][sx], c, 3);
        }
        /* next pixel boundary */
        int npx = px + 1; int nsub = (npx * CPP + 7) / 8;
        painted += (u64_)(nsub - sub);
    }
}

static inline u16 ta_value(void) { if (!ta_on) return ta_latch; u64_ e = t / CPP - ta_start; return (u16)(ta_latch - e % (ta_latch + 1u)); }

static u8 rd(u16 a);
static u16 tb_hold;
static void sync_phi2(void) { t = (t / CPP + 1) * CPP; }

static u64_ *prof;           /* PROF=file: cycles per address from the first frame on; address 0 = interrupts */
static int reuwrap;
static void reu_go(u8 c) {
    if (reuwrap) warn("REU: goes on after a 512 KB boundary"); reuwrap = 0;
    u16 ca = io[0xf02] | io[0xf03] << 8; u32 ra = io[0xf04] | io[0xf05] << 8 | io[0xf06] << 16;
    u32 n = io[0xf07] | io[0xf08] << 8; if (!n) n = 65536;
    int fixc = io[0xf0a] & 0x80, fixr = io[0xf0a] & 0x40; int ty = c & 3;
    u16 ca0 = ca; u32 ra0 = ra;
    for (u32 i = 0; i < n; i++) {
        u32 r = (ra0 & 0xf80000) | (ra & 0x7ffff);           /* the top five bits do not count on */
        if (i && !(ra & 0x7ffff) && !fixr) warn("REU: transfer over a 512 KB boundary");
        if (ty == 0) reu[r] = ram[ca];
        else if (ty == 1) { if (ca >= 0xd000 && ca < 0xe000 && (ram[1] & 3)) warn("REU into I/O"); ram[ca] = reu[r]; }
        else if (ty == 2) { u8 v = ram[ca]; ram[ca] = reu[r]; reu[r] = v; }
        if (!fixc) ca++; if (!fixr) ra++;
    }
    if (!(c & 0x20)) { io[0xf02] = ca; io[0xf03] = ca >> 8; io[0xf04] = ra; io[0xf05] = ra >> 8; io[0xf06] = (ra0 >> 16 & 0xf8) | (ra >> 16 & 7); if ((ra ^ ra0) >> 19) reuwrap = 1; io[0xf07] = 1; io[0xf08] = 0; }
    else { (void)ca0; (void)ra0; }
    double per = ty == 1 ? 0.2293 : ty == 0 ? 0.127 : 0.36;
    t += (u64_)((2.0 + n * per) * CPP);
}

static void uci_exec(void) {
    memcpy(stat, "00,OK", 6); statr = 0; statn = 5; respr = respn = 0;
    if (cmdn >= 2 && cmd[0] == 4) {
        if (cmd[1] == 0x52 && cmdn == 50) { paint(t - EARLY); memcpy(pal, cmd + 2, 48); }
        else if (cmd[1] == 0x53 && cmdn == 6) { paint(t - EARLY); memcpy(pal[cmd[2] & 15], cmd + 3, 3); }
        else if (cmd[1] == 0x51 && cmdn == 2) { memcpy(resp, pal, 48); respn = 48; }
        else if (cmd[1] == 0x54 && cmdn == 2) { paint(t - EARLY); memcpy(pal, defpal, 48); }
        else warn("UCI: other command");
    }
    cmdn = 0;
}

static u8 rdio(u16 a) {
    u16 o = a & 0xfff;
    if (o < 0x400) {
        int r = o & 0x3f;
        if (r == 0x11) return (io[0x11] & 0x7f) | ((t % FRAME / LINE) & 0x100 ? 0x80 : 0);
        if (r == 0x12) { t += 1; return (u8)(t % FRAME / LINE); }
        if (r == 0x19) return irqlatch | ((irqlatch & io[0x1a]) ? 0x80 : 0);
        return io[r];
    }
    if (o >= 0xc00 && o < 0xd00) {
        sync_phi2();
        if ((o & 15) == 4) return (u8)ta_value();
        if ((o & 15) == 5) return ta_value() >> 8;
        if ((o & 15) == 13) { u8 v = cia_flag; if (v & cia_mask) v |= 0x80; cia_flag = 0; return v; }
        if ((o & 15) == 1) return io[0xc00] & 0x80 ? 0xff : keyrow;
        return io[o];
    }
    if (o >= 0xd00 && o < 0xe00) {
        sync_phi2();
        if ((o & 15) == 13) { nmiheld = 0; return 0; }
        if ((o & 15) == 4 || (o & 15) == 5) { u16 v = tb_on ? (u16)(tb_latch - (t / CPP - tb_start) % (tb_latch + 1u)) : tb_hold; return (o & 1) ? v >> 8 : v; }
        return io[o];
    }
    if (o >= 0xf00) sync_phi2();
    if (o == 0xf1c) {
        if (ucist == 0x10 && t >= uci_done) { ucist = 0x20; }
        return ucist | (ucist == 0x20 && statr < statn ? 0x40 : 0) | (ucist == 0x20 && respr < respn ? 0x80 : 0);
    }
    if (o == 0xf1e) return respr < respn ? resp[respr++] : 0;
    if (o == 0xf1d) return 0xc9;
    if (o == 0xf1f) { return statr < statn ? stat[statr++] : 0; }
    if (o == 0xf06) return io[o] | 0xf8;                    /* only three bits come back */
    if (o == 0xf21) return 0x10;
    if (o == 0xf20) return 0;
    return io[o];
}

static void wrio(u16 a, u8 v) {
    u16 o = a & 0xfff;
    if (o < 0x200) {
        int r = o & 0x3f;
        if ((r == 0x20 || r == 0x21) && t > EARLY) paint(t - EARLY);
        if (r == 0x19) { irqlatch &= ~v; return; }
        if (r == 0x11) { io[r] = v; rline = (rline & 0xff) | (v & 0x80) << 1; int l = (int)(t % FRAME / LINE); if (l >= 48 && l < 51 && (v & 0x10) && l == 48) warn("DEN on in line 48"); return; }
        if (r == 0x12) { rline = (rline & 0x100) | v; }
        io[r] = v; return;
    }
    if (o >= 0x200 && o < 0x300) { leds[o & 0xff] = v; if (vlog) fprintf(vlog, "L %llu %02x %02x\n", (unsigned long long)t, o & 0xff, v); return; }
    if (o >= 0x400 && o < 0x800) { t += 1; io[o] = v; sidreg[o - 0x400] = v; if (vlog) fprintf(vlog, "S %llu %03x %02x\n", (unsigned long long)t, o, v); return; }
    if (o >= 0xc00 && o < 0xd00) {
        int r = o & 15; sync_phi2();
        if (r == 4) ta_latch = (ta_latch & 0xff00) | v;
        else if (r == 5) ta_latch = (ta_latch & 0xff) | v << 8;
        else if (r == 13) { if (v & 0x80) cia_mask |= v & 0x1f; else cia_mask &= ~(v & 0x1f); }
        else if (r == 14) { if ((v & 1) && !ta_on) { ta_start = t / CPP; ta_next = ta_start + ta_latch + 1; } ta_on = v & 1; }
        io[o] = v; return;
    }
    if (o >= 0xd00 && o < 0xe00) {
        int r = o & 15; sync_phi2();
        if (r == 4) tb_latch = (tb_latch & 0xff00) | v; else if (r == 5) tb_latch = (tb_latch & 0xff) | v << 8;
        else if (r == 13) { if (v == 0x81 && tb_on) nmi = 1; }
        else if (r == 14) { if (v & 1) { tb_start = t / CPP; tb_hold = tb_latch; } else if (tb_on) tb_hold = (u16)(tb_latch - (t / CPP - tb_start) % (tb_latch + 1u)); tb_on = v & 1; }
        io[o] = v; return;
    }
    if (o >= 0xf00) sync_phi2();                            /* the whole page answers at the speed of the old bus: 63 cycles (measured) */
    if (o >= 0xf00 && o < 0xf0b) { io[o] = v; if (o == 0xf06) reuwrap = 0; if (o == 0xf01 && (v & 0x80)) { if (!(v & 0x10)) warn("REU: FF00 trigger"); reu_go(v); } return; }
    if (o == 0xf1d) { if (cmdn < 1000) cmd[cmdn++] = v; return; }
    if (o == 0xf1c) {
        if (v & 1) { if (ucist) warn("UCI push while busy"); else { uci_exec(); ucist = 0x10; uci_done = t + 200 * CPP; } }
        if (v & 2) { if (ucist == 0x20 || ucist == 0x10) { if (ucist == 0x10) warn("UCI ack while busy"); ucist = 0; statn = respn = 0; } }
        return;
    }
    if (o >= 0xf20) { io[o] = v; smpreg[o & 0xff] = v; if (vlog) fprintf(vlog, "A %llu %03x %02x\n", (unsigned long long)t, o, v); return; }
    io[o] = v;
}

static inline int isio(u16 a) { return (a & 0xf000) == 0xd000 && (ram[1] & 4) && (ram[1] & 3); }
static u8 rd(u16 a) { return isio(a) ? rdio(a) : ram[a]; }
static void wr(u16 a, u8 v) { if (isio(a)) wrio(a, v); else ram[a] = v; }

#define NZ(v) (P = (P & 0x7d) | ((v) & 0x80) | ((v) ? 0 : 2))
static inline void push(u8 v) { ram[0x100 + S--] = v; }
static inline u8 pull(void) { return ram[0x100 + ++S]; }
static void adc(u8 v) { unsigned r = A + v + (P & 1); P = (P & 0xbe) | (r > 255) | ((~(A ^ v) & (A ^ r) & 0x80) ? 0x40 : 0); A = (u8)r; NZ(A); }
static void cmp(u8 r, u8 v) { P = (P & 0xfe) | (r >= v); u8 d = r - v; NZ(d); }

/* addressing: 0 imp 1 imm 2 zp 3 zpx 4 zpy 5 abs 6 abx 7 aby 8 izx 9 izy 10 rel 11 ind 12 acc */
enum { ADC, AND, ASL, BCC, BCS, BEQ, BIT, BMI, BNE, BPL, BRK, BVC, BVS, CLC, CLD, CLI, CLV, CMP, CPX, CPY, DEC, DEX, DEY, EOR, INC, INX, INY, JMP, JSR, LDA, LDX, LDY, LSR, NOP, ORA, PHA, PHP, PLA, PLP, ROL, ROR, RTI, RTS, SBC, SEC, SED, SEI, STA, STX, STY, TAX, TAY, TSX, TXA, TXS, TYA, XXX, LAX, DCP, ISC, SAX, SLO, SBX, ANC, ALR };
static u8 op_[256], mode_[256], cyc_[256];
static void def(int c, int o, int m, int cy) { op_[c] = o; mode_[c] = m; cyc_[c] = cy; }
static void init_ops(void) {
    for (int i = 0; i < 256; i++) def(i, XXX, 0, 2);
#define G(o, imm, zp, zx, ab, ax, ay, ix, iy) if (imm) def(imm, o, 1, 2); def(zp, o, 2, 3); def(zx, o, 3, 4); def(ab, o, 5, 4); def(ax, o, 6, 4); def(ay, o, 7, 4); def(ix, o, 8, 6); def(iy, o, 9, 5)
    G(ADC, 0x69, 0x65, 0x75, 0x6d, 0x7d, 0x79, 0x61, 0x71); G(AND, 0x29, 0x25, 0x35, 0x2d, 0x3d, 0x39, 0x21, 0x31);
    G(CMP, 0xc9, 0xc5, 0xd5, 0xcd, 0xdd, 0xd9, 0xc1, 0xd1); G(EOR, 0x49, 0x45, 0x55, 0x4d, 0x5d, 0x59, 0x41, 0x51);
    G(LDA, 0xa9, 0xa5, 0xb5, 0xad, 0xbd, 0xb9, 0xa1, 0xb1); G(ORA, 0x09, 0x05, 0x15, 0x0d, 0x1d, 0x19, 0x01, 0x11);
    G(SBC, 0xe9, 0xe5, 0xf5, 0xed, 0xfd, 0xf9, 0xe1, 0xf1); G(STA, 0, 0x85, 0x95, 0x8d, 0x9d, 0x99, 0x81, 0x91);
    cyc_[0x9d] = cyc_[0x99] = 5; cyc_[0x91] = 6;
#define R(o, ac, zp, zx, ab, ax) if (ac) def(ac, o, 12, 2); def(zp, o, 2, 5); def(zx, o, 3, 6); def(ab, o, 5, 6); def(ax, o, 6, 7)
    R(ASL, 0x0a, 0x06, 0x16, 0x0e, 0x1e); R(LSR, 0x4a, 0x46, 0x56, 0x4e, 0x5e); R(ROL, 0x2a, 0x26, 0x36, 0x2e, 0x3e); R(ROR, 0x6a, 0x66, 0x76, 0x6e, 0x7e);
    R(DEC, 0, 0xc6, 0xd6, 0xce, 0xde); R(INC, 0, 0xe6, 0xf6, 0xee, 0xfe);
    int br[] = {0x90, BCC, 0xb0, BCS, 0xf0, BEQ, 0x30, BMI, 0xd0, BNE, 0x10, BPL, 0x50, BVC, 0x70, BVS}; for (int i = 0; i < 16; i += 2) def(br[i], br[i + 1], 10, 2);
    def(0x24, BIT, 2, 3); def(0x2c, BIT, 5, 4); def(0, BRK, 0, 7);
    int im[] = {0x18, CLC, 0xd8, CLD, 0x58, CLI, 0xb8, CLV, 0xca, DEX, 0x88, DEY, 0xe8, INX, 0xc8, INY, 0xea, NOP, 0x38, SEC, 0xf8, SED, 0x78, SEI, 0xaa, TAX, 0xa8, TAY, 0xba, TSX, 0x8a, TXA, 0x9a, TXS, 0x98, TYA}; for (int i = 0; i < 36; i += 2) def(im[i], im[i + 1], 0, 2);
    def(0xe0, CPX, 1, 2); def(0xe4, CPX, 2, 3); def(0xec, CPX, 5, 4); def(0xc0, CPY, 1, 2); def(0xc4, CPY, 2, 3); def(0xcc, CPY, 5, 4);
    def(0x4c, JMP, 5, 3); def(0x6c, JMP, 11, 5); def(0x20, JSR, 5, 6);
    def(0xa2, LDX, 1, 2); def(0xa6, LDX, 2, 3); def(0xb6, LDX, 4, 4); def(0xae, LDX, 5, 4); def(0xbe, LDX, 7, 4);
    def(0xa0, LDY, 1, 2); def(0xa4, LDY, 2, 3); def(0xb4, LDY, 3, 4); def(0xac, LDY, 5, 4); def(0xbc, LDY, 6, 4);
    def(0x48, PHA, 0, 3); def(0x08, PHP, 0, 3); def(0x68, PLA, 0, 4); def(0x28, PLP, 0, 4); def(0x40, RTI, 0, 6); def(0x60, RTS, 0, 6);
    def(0x86, STX, 2, 3); def(0x96, STX, 4, 4); def(0x8e, STX, 5, 4); def(0x84, STY, 2, 3); def(0x94, STY, 3, 4); def(0x8c, STY, 5, 4);
}

static void interrupt(u16 vec) {
    push(PC >> 8); push((u8)PC); push((P & 0xef) | 0x20); P |= 4; PC = ram[vec] | ram[vec + 1] << 8; t += 7;
}

static int step(void) {
    u8 c = ram[PC]; u16 pc0 = PC; PC++;
    int m = mode_[c], cy = cyc_[c]; u16 a = 0; u8 v = 0; int o = op_[c];
    int write = (o == STA || o == STX || o == STY);
    switch (m) {
    case 1: a = PC++; break;
    case 2: a = ram[PC++]; break;
    case 3: a = (u8)(ram[PC++] + X); break;
    case 4: a = (u8)(ram[PC++] + Y); break;
    case 5: a = ram[PC] | ram[PC + 1] << 8; PC += 2; break;
    case 6: case 7: { u16 b = ram[PC] | ram[PC + 1] << 8; PC += 2; a = b + (m == 6 ? X : Y); if (!write && (b ^ a) & 0xff00 && cy == 4) cy++; } break;
    case 8: { u8 z = ram[PC++] + X; a = ram[z] | ram[(u8)(z + 1)] << 8; } break;
    case 9: { u8 z = ram[PC++]; u16 b = ram[z] | ram[(u8)(z + 1)] << 8; a = b + Y; if (!write && (b ^ a) & 0xff00) cy++; } break;
    case 10: a = (u16)(PC + 1 + (int8_t)ram[PC]); PC++; break;
    case 11: { u16 b = ram[PC] | ram[PC + 1] << 8; a = ram[b] | ram[(b & 0xff00) | (u8)(b + 1)] << 8; } break;
    }
    t += cy;
#define BR(cond) if (cond) { t += 1 + ((PC ^ a) >> 8 ? 1 : 0); PC = a; } break
#define LDV (v = rd(a))
#define RMW(e) { u8 w; if (m == 12) { v = A; w = (e); A = w; } else { v = rd(a); w = (e); wr(a, w); } NZ(w); }
    switch (o) {
    case LDA: A = rd(a); NZ(A); break; case LDX: X = rd(a); NZ(X); break; case LDY: Y = rd(a); NZ(Y); break;
    case STA: wr(a, A); break; case STX: wr(a, X); break; case STY: wr(a, Y); break;
    case ADC: if (P & 8) warn("decimal"); adc(rd(a)); break; case SBC: if (P & 8) warn("decimal"); adc((u8)~rd(a)); break;
    case AND: A &= rd(a); NZ(A); break; case ORA: A |= rd(a); NZ(A); break; case EOR: A ^= rd(a); NZ(A); break;
    case CMP: cmp(A, rd(a)); break; case CPX: cmp(X, rd(a)); break; case CPY: cmp(Y, rd(a)); break;
    case BIT: LDV; P = (P & 0x3d) | (v & 0xc0) | ((A & v) ? 0 : 2); break;
    case ASL: RMW((P = (P & 0xfe) | v >> 7, (u8)(v << 1))); break;
    case LSR: RMW((P = (P & 0xfe) | (v & 1), (u8)(v >> 1))); break;
    case ROL: { int k = P & 1; RMW((P = (P & 0xfe) | v >> 7, (u8)(v << 1 | k))); } break;
    case ROR: { int k = P & 1; RMW((P = (P & 0xfe) | (v & 1), (u8)(v >> 1 | k << 7))); } break;
    case INC: v = rd(a) + 1; wr(a, v); NZ(v); break; case DEC: v = rd(a) - 1; wr(a, v); NZ(v); break;
    case INX: X++; NZ(X); break; case INY: Y++; NZ(Y); break; case DEX: X--; NZ(X); break; case DEY: Y--; NZ(Y); break;
    case TAX: X = A; NZ(X); break; case TAY: Y = A; NZ(Y); break; case TXA: A = X; NZ(A); break; case TYA: A = Y; NZ(A); break;
    case TSX: X = S; NZ(X); break; case TXS: S = X; break;
    case PHA: push(A); break; case PLA: A = pull(); NZ(A); break; case PHP: push(P | 0x30); break; case PLP: P = (pull() & 0xef) | 0x20; break;
    case JMP: PC = a; break; case JSR: push((u8)((PC - 1) >> 8)); push((u8)(PC - 1)); PC = a; break;
    case RTS: PC = pull(); PC |= pull() << 8; PC++; break; case RTI: P = (pull() & 0xef) | 0x20; PC = pull(); PC |= pull() << 8; break;
    case BCC: BR(!(P & 1)); case BCS: BR(P & 1); case BEQ: BR(P & 2); case BNE: BR(!(P & 2)); case BMI: BR(P & 0x80); case BPL: BR(!(P & 0x80)); case BVC: BR(!(P & 0x40)); case BVS: BR(P & 0x40);
    case CLC: P &= 0xfe; break; case SEC: P |= 1; break; case CLI: P &= 0xfb; break; case SEI: P |= 4; break; case CLD: P &= 0xf7; break; case SED: P |= 8; break; case CLV: P &= 0xbf; break;
    case NOP: break;
    default: fprintf(stderr, "stopped: opcode %02x at %04x (A=%02x X=%02x Y=%02x S=%02x frame %ld)\n", c, pc0, A, X, Y, S, (long)(t / FRAME)); return 0;
    }
    return 1;
}

int main(int argc, char **argv) {
    if (getenv("PROF")) prof = calloc(65536, 8);
    long maxf = 500, first = 0; const char *vf = 0, *dumpram = 0, *klist = 0; long idlepc = -1; u64_ idlecy = 0, idletot = 0; long idlemin = 1 << 30, idleminf = 0, idlen = 0, missed = 0, waits = 0, missf[5] = {0}; int inw = 0; int every = 1; long keyframe = -1; const char *keys = ""; int startwith = 0, quit = 0;
    if (argc < 3) return 1;
    reu = calloc(1, 1 << 24);
    FILE *f = fopen(argv[1], "rb"); if (!f) return perror(argv[1]), 1;
    u8 h[2]; fread(h, 1, 2, f); u16 la = h[0] | h[1] << 8; size_t n = fread(ram + la, 1, 65536 - la, f); fclose(f); (void)n;
    f = fopen(argv[2], "rb"); if (f) { n = fread(reu, 1, 1 << 24, f); fclose(f); }
    for (int i = 3; i < argc; i++) {
        if (!strcmp(argv[i], "-f")) maxf = atol(argv[++i]); else if (!strcmp(argv[i], "-v")) vf = argv[++i];
        else if (!strcmp(argv[i], "-l")) { vlog = fopen(argv[++i], "w"); } else if (!strcmp(argv[i], "-s")) first = atol(argv[++i]);
        else if (!strcmp(argv[i], "-w")) wantwarn = 1; else if (!strcmp(argv[i], "-e")) every = atoi(argv[++i]);
        else if (!strcmp(argv[i], "-K")) { klist = argv[++i]; } else if (!strcmp(argv[i], "-i")) idlepc = strtol(argv[++i], 0, 16);
        else if (!strcmp(argv[i], "-r")) dumpram = argv[++i]; else if (!strcmp(argv[i], "-k")) { char *e; keyframe = strtol(argv[++i], &e, 10); keys = *e ? e + 1 : "SQ"; } else if (!strcmp(argv[i], "-P")) startwith = atoi(argv[++i]);
        else if (!strcmp(argv[i], "-p")) { char *e; long ad = strtol(argv[++i], &e, 16); ram[ad] = (u8)strtol(e + 1, 0, 16); }
    }
    memcpy(startpal, defpal, 48);
    if (startwith == 1) for (int i = 0; i < 48; i++) startpal[i / 3][i % 3] = defpal[i / 3][i % 3] * 7 / 8 + 3;
    if (startwith == 2) { u8 *x = reu + 0x10000 + 1000 * 16 + 3; memcpy(startpal, reu + (x[0] | x[1] << 8 | x[2] << 16), 48); }
    memcpy(pal, startpal, 48); init_ops(); ram[1] = 0x37; ram[0xffd2] = 0x60; PC = 2061; io[0x31] = 0;
    FILE *vo = vf ? (strcmp(vf, "-") ? fopen(vf, "wb") : stdout) : 0;
    int curline = 0; u64_ nextline = LINE; int den48 = 0; static long hist[256]; u64_ idle = 0; (void)idle;
    while (frames_done < maxf) {
        while (t >= nextline) {
            paint(nextline); nextline += LINE; curline++;
            if (curline == 48) den48 = 0;
            if (curline == 49 && (den48 || (io[0x11] & 0x10))) warn("DEN set in line 48: bad lines would happen");
            if (curline == 51) border_open = (io[0x11] & 0x18) == 0x18;
            if (curline == 60 && ram[0x3fff]) warn("$3FFF is not 0: stripes on a real VIC");
            if (curline == 251) { if (io[0x11] & 8) border_open = 0; }
            if (curline == 312) {
                curline = 0;
                int want = frames_done >= first && frames_done % every == 0;
                if (klist) { want = 0; for (const char *q = klist; q; q = strchr(q, ',')) { if (*q == ',') q++; if (atol(q) == frames_done) want = 1; } }
                if (frames_done >= first + 10) { idletot += idlecy; idlen++; if ((long)idlecy < idlemin) { idlemin = idlecy; idleminf = frames_done; } if (!waits) { missed++; if (getenv("MISSED")) fprintf(stderr, "missed %ld\n", frames_done); if (missed <= 5) missf[missed - 1] = frames_done; } if (waits > 1) {} }
                waits = 0;
                idlecy = 0;
                if (vo && want) fwrite(fb, 1, sizeof fb, vo);
                frames_done++;
                { int k = keyframe >= 0 && frames_done >= keyframe && frames_done < keyframe + 8;
                  keyrow = k ? 0xff & ~(strchr(keys, 'S') ? 0x80 : 0) & ~(strchr(keys, 'Q') ? 0x40 : 0) : 0xff; }
            }
            if (curline == 40 + keyframe % 250 && keyframe >= 0 && frames_done == keyframe + 2 && strchr(keys, 'R')) nmi = 1;
            if (curline % 5 == 0 && keyframe >= 0 && frames_done >= keyframe + 2 && frames_done < keyframe + 9 && strchr(keys, 'T') && !nmiheld) nmi = 1;
            if (curline == rline) irqlatch |= 1;
        }
        if (nmi) { nmi = 0; if (io[0xd0d] == 0x81) nmiheld = 1; if ((ram[1] & 2)) { nmibad++; continue; } interrupt(0xfffa); continue; }
        if (ram[1] & 2) {                                       /* the KERNAL is there: only what quitting uses */
            if (PC == 0xff84) { cia_mask = 0; io[0xd0d] = 0x7f; }
            if (PC == 0xff87) { memset(ram + 2, 0, 0x100); memset(ram + 0x200, 0, 0x200); t += 2400000; }
            if (PC == 0xff81) { quit = 1; break; }
            if (PC == 0xff84 || PC == 0xff87 || PC == 0xff8a) { PC = pull(); PC |= pull() << 8; PC++; continue; }
        }
        while (ta_on && t / CPP >= ta_next) { cia_flag |= 1; ta_next += ta_latch + 1; }
        if (!(P & 4) && ((irqlatch & io[0x1a] & 1) || (cia_flag & cia_mask))) {
            if (cia_flag & cia_mask) { u64_ due = (ta_next - ta_latch - 1) * CPP; long late = (long)(t - due); int lin = (int)(t % FRAME / LINE); total_lines++; hist[late > 255 ? 255 : late < 0 ? 0 : late]++; if (late > 30) { late_lines++; if (wantwarn) fprintf(stderr, "[frame %ld line %d] pc=%04x line interrupt %ld cycles late\n", frames_done, lin, PC, late); } }
            interrupt(0xfffe); continue;
        }
        { u64_ t0 = t; u16 pcw = PC; int irqw = P & 4; int w = idlepc >= 0 && PC >= idlepc && PC < idlepc + 9; if (!step()) break; if (prof && frames_done >= first) prof[irqw ? 0 : pcw] += t - t0; if (w) idlecy += t - t0; else if (inw && !(P & 4)) waits++; if (!(P & 4)) inw = w; }
    }
    if (quit) {
        int s = 0, m = 0, l = 1, sc = 0; for (int i = 0; i < 0x200; i++) if (i % 0x100 < 0xc0 && sidreg[i]) s++;
        for (int i = 0x20; i < 0x100; i += 0x20) if ((smpreg[i] & 1) || smpreg[i + 1]) m++;
        for (int i = 0x400; i < 0x800; i++) if (ram[i] != 0x20) sc++;
        for (int i = 1; i < 252; i++) if (leds[i] != leds[0]) l = 0;
        printf("quit after %ld frames: palette %s, SID registers not 0: %d, sampler channels not silent: %d, turbo %02x, screen %s, interrupts %s, command interface %s, lights %s %02x, text screen not blank: %d, RESTORE at a bad moment: %d%s\n", frames_done,
            !memcmp(pal, startpal, 48) ? "as before the show" : !memcmp(pal, defpal, 48) ? "the factory's" : "WRONG", s, m, io[0x31], io[0x11] & 0x10 ? "ON" : "off",
            (P & 4) && !(io[0x1a] & 1) && !cia_mask ? "off" : "ON", ucist ? "BUSY" : "free", l ? "even" : "UNEVEN", leds[0], sc, nmibad, nmiheld ? ", RESTORE LEFT DEAD" : "");
    }
    if (vlog) fclose(vlog);
    if (prof) { FILE *q = fopen(getenv("PROF"), "w"); for (int i = 0; i < 65536; i++) if (prof[i]) fprintf(q, "%04x %llu\n", i, (unsigned long long)prof[i]); fclose(q); }
    if (dumpram) { f = fopen(dumpram, "wb"); fwrite(ram, 1, 65536, f); fclose(f); }
    if (idlepc >= 0 && idlen) fprintf(stderr, "idle: %ld cycles a frame on average, least %ld (frame %ld), %ld frames missed by the program (first %ld %ld %ld)\n", (long)(idletot / idlen), idlemin, idleminf, missed, missf[0], missf[1], missf[2]);
    fprintf(stderr, "%ld frames, %ld display lines, %ld late\n", frames_done, total_lines, late_lines); (void)phase_bad;
    return late_lines != 0;
}
