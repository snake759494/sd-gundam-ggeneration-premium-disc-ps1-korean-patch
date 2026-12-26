import struct,sys
from capstone import *
b=open('work/ex/SLPS_015.61','rb').read();md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32);md.skipdata=True
with open('work/all.s','w') as f:
    for i in md.disasm(b[0x800:],0x80010000): print('%x %s %s'%(i.address,i.mnemonic,i.op_str),file=f)
