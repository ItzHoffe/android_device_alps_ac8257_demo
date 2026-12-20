"""Offline stock ADAU1701 comparison. No device I/O."""
import hashlib,math,struct,sys
from pathlib import Path
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import *
d=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(d).hexdigest()=='88a7f2ee069aa6aa165c476e10002a3cee98454e0861b17bd5381a4c93efabda'
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
u.mem_map(0,0x20000)
u.mem_write(0,d[:0x3f0a])
u.mem_write(0x5de0,d[0x4de0:0x5070])
u.reg_write(UC_ARM_REG_C1_C0_2,0xf00000)
u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
for a,v in [(0x5f5c,0x9000),(0x5f54,0x9010),(0x9010,1),(0x6080,100),(0x6088,63)]:
 u.mem_write(a,struct.pack('<I',v))
rows=Path(sys.argv[2]).read_text().splitlines()[:64]
assert len(rows)==64 and rows[0]=='0,0,000000'
for step in range(1,64):
 u.reg_write(UC_ARM_REG_SP,0x18000)
 u.reg_write(UC_ARM_REG_R0,step)
 u.reg_write(UC_ARM_REG_R1,4)
 u.emu_start(0xf19,0x104a,count=500)
 assert u.reg_read(UC_ARM_REG_PC)==0x104a
 db=struct.unpack('<d',struct.pack('<Q',u.reg_read(UC_ARM_REG_D8)))[0]
 lo,hi=struct.unpack('<II',struct.pack('<d',2**(db/6)))
 for r,v in [(UC_ARM_REG_R0,0x9800),(UC_ARM_REG_R1,0),(UC_ARM_REG_R2,lo),(UC_ARM_REG_R3,hi),(UC_ARM_REG_LR,0x9901)]:
  u.reg_write(r,v)
 u.emu_start(0x18f9,0x9900,count=2000)
 assert u.reg_read(UC_ARM_REG_PC)==0x9900
 g=int.from_bytes(u.mem_read(0x9800,4),'big')
 assert rows[step]==f'{step},{g},{g:06x}',(step,db,g,rows[step])
print('All 63 nonzero steps match factory ARM gain and Q5.23 conversion with amp offset 100. Step zero mutes.')
