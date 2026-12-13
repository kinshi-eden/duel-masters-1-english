"""dis.py ROM START END : Thumb disassembly with literal-pool values (capstone; run without -I)."""
import sys, struct, capstone
d = open(sys.argv[1], 'rb').read(); s = int(sys.argv[2], 16); e = int(sys.argv[3], 16)
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB); md.skipdata = True
for i in md.disasm(d[s:e], 0x08000000 + s):
    x = ''
    if i.mnemonic == 'ldr' and 'pc' in i.op_str:
        a = ((i.address + 4) & ~3) + int(i.op_str.split('#')[1].rstrip(']'), 16)
        x = '; =%08X' % struct.unpack_from('<I', d, a - 0x08000000)[0]
    print('%08X %-6s %s %s' % (i.address, i.mnemonic, i.op_str, x))
