import subprocess
def symbols(name,undefined):
 lines=subprocess.check_output(['readelf','-W','--dyn-syms',name],text=True).splitlines()
 return {s[7].replace('@@','@') for row in lines if len(s:=row.split())>=8 and s[4] in (['GLOBAL'] if undefined else ['GLOBAL','WEAK']) and s[5] in ['DEFAULT','PROTECTED'] and (s[6]=='UND')==undefined}
a=symbols('yt5760b_acc',True)
assert '__android_log_print@LIBLOG' in a
assert not a-symbols('libc.so',False)-symbols('liblog.so',False)
print(len(a),'required imports resolved against R32B libc and liblog')
