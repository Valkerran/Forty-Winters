import sys, time; sys.path.insert(0, 'tools')
from u64 import *
u = U64()
prg = open(sys.argv[1], 'rb').read()
u.apply(DEMO)
u.write(0xC0FF, b'\0')
u.run_prg(prg)
for _ in range(30):
    time.sleep(0.7)
    r = u.read(0xC000, 256)
    if r[0xFF] == 0x5A: break
else: print("TIMEOUT")
open(sys.argv[2], 'wb').write(r)
