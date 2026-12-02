import re,json,sys
ren=json.load(open(sys.argv[2])); fn=sys.argv[1]
s=open(fn,encoding='utf-8').read()
cnt={}
def r(m):
    old=m.group(2).replace('\\"','"')
    if old in ren:
        cnt[old]=cnt.get(old,0)+1
        return f'({m.group(1)} "{ren[old].replace(chr(34),chr(92)+chr(34))}"'
    return m.group(0)
s2=re.sub(r'\((net|net_name) "((?:[^"\\]|\\.)*)"',r,s)
open(fn,'w',encoding='utf-8',newline='\n').write(s2)
print('renamed nets',len(cnt),'refs',sum(cnt.values()),'unused',len(set(ren)-set(cnt)))
