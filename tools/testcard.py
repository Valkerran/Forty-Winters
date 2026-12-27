import sys; sys.path.insert(0, "tools")
from show import *
N = 300
s = Show(N)
img = np.zeros((200, 320), np.uint8)
yy, xx = np.mgrid[0:200, 0:320]
img[:168] = ((xx // 20 + yy // 21) % 16)[:168]
img[0, :] = 1; img[:, 0] = 1; img[:, 319] = 1; img[167, :] = 1; img[199, :] = 7
img[100:140, 100:220] = (((xx + yy) & 1) * 15)[100:140, 100:220]
img[172:196, 8:312:8] = 5
rng = np.random.default_rng(1)
P = [dict(x=rng.uniform(0, 160, 256), y=rng.uniform(0, 166, 256), vx=rng.uniform(-.1, .1, 256), vy=rng.uniform(.2, 1, 256), col=[1] * 200 + [0x11] * 56) for _ in range(2)]
sc = s.scene(s.picture(img), P)
base = np.array([[0,0,0],[0xf7]*3,[0x8d,0x2f,0x34],[0x6a,0xd4,0xcd],[0x98,0x35,0xa4],[0x4c,0xb4,0x42],[0x2c,0x29,0xb1],[0xef,0xef,0x5d],[0x98,0x4e,0x20],[0x5b,0x38,0],[0xd1,0x67,0x6d],[0x4a]*3,[0x7b]*3,[0x9f,0xef,0x93],[0x6d,0x6a,0xef],[0xb2]*3], float)
for i in range(N): s.pal[i] = base * min(1, i / 50)
d = s.patch_data(np.full((16, 32), 7, np.uint8))
s.patch(100, 200, 20, d)
s.ev[10] = [(0x05, 0x0A), (0x06, 0xF0), (0x18, 0x0F), (0x00, 0x00), (0x01, 0x20), (0x04, 0x21), (0x45, 0x0A), (0x44, 0x21)]
s.led[:] = 40
s.part(N - 1, "part_scene.asm", sc)
s.build()
