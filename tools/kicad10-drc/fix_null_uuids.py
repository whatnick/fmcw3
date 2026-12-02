import re,uuid,sys
fn=sys.argv[1]; s=open(fn,encoding='utf-8').read(); n=0
def r(m):
    global n; n+=1; return f'(uuid "{uuid.uuid4()}")'
s=re.sub(r'\(uuid "00000000-0000-0000-0000-000000000000"\)',r,s)
open(fn,'w',encoding='utf-8',newline='\n').write(s); print('replaced',n)
