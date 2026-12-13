"""extract.py ROM OUTDIR  (Duel Masters 1: text area 0x2DAD3C-0x2E8920, right after the 8x8 font)
Writes one UTF-8 script file per string bank plus banks.json. Banks = the 13 tables of the master table
(0x2E8920) plus any other pointer run (>= 4 entries) in the text area whose targets lie before it.
Script format (one entry per string):
  #### <bank-hex>:<index> @<string-offset-hex> term=<terminator-hex>
  <decoded text>          (see codec.py: FA = newline, FB = <wait>+newline)
"""
import sys,os,struct,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from codec import decode
from strtables import MASTER, raw_string, tables as master_tables
d=open(sys.argv[1],'rb').read(); out=sys.argv[2]; os.makedirs(out,exist_ok=True)
LO,HI=0x2DAD3C,MASTER
NEW_LO=0x800000  # inserted (translated) strings live here and above
W=struct.unpack('<%dI'%(len(d)//4),d)
def isptr(w): return 0x08000000+LO<=w<0x08000000+HI or 0x08000000+NEW_LO<=w<0x0A000000
banks=[]; i=(LO+3)//4
while i<HI//4:
    if isptr(W[i]):
        j=i
        while j<HI//4 and isptr(W[j]): j+=1
        tgt=[W[k]-0x08000000 for k in range(i,j)]
        if j-i>=4 and all(t<i*4 or t>=NEW_LO for t in tgt): banks.append((i*4,tgt))
        i=j
    else: i+=1
for addr,tgt in master_tables(d):
    if tgt and addr not in {a for a,_ in banks}:
        banks=[(a,t) for a,t in banks if not (addr<=a<addr+4*len(tgt))]
        banks.append((addr,tgt))
banks.sort()
meta=[]; total=0; seen=set()
for addr,tgt in banks:
    lines=[]
    for k,p in enumerate(tgt):
        b,term=raw_string(d,p)
        lines.append("#### %06X:%03d @%06X term=%02X\n%s\n"%(addr,k,p,term,decode(b)))
        seen.add(p)
    open(os.path.join(out,"bank_%06X.txt"%addr),"w",encoding="utf-8").write("".join(lines))
    meta.append({"table":addr,"count":len(tgt),"min":min(tgt),"max":max(tgt)})
    total+=len(tgt)
json.dump(meta,open(os.path.join(out,"banks.json"),"w"),indent=1)
print("banks",len(banks),"strings",total,"unique string offsets",len(seen))
