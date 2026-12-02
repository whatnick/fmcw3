import re,sys,collections,json
def parse(s):
    tok=re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+',s); i=0
    def p():
        nonlocal i
        t=tok[i]; i+=1
        if t=='(':
            l=[]
            while tok[i]!=')': l.append(p())
            i+=1; return l
        return t[1:-1].replace('\\"','"') if t.startswith('"') else t
    return p()
def find(l,k): return [x for x in l if isinstance(x,list) and x and x[0]==k]
def val(l,k):
    f=find(l,k); return f[0][1] if f else None
net=parse(open(sys.argv[1],encoding='utf-8').read())
schpad={}
for n in find(find(net,'nets')[0],'net'):
    nm=val(n,'name')
    for nd in find(n,'node'): schpad[(val(nd,'ref'),val(nd,'pin'))]=nm
comps={}
for c in find(find(net,'components')[0],'comp'):
    flds={val(f,'name'):(f[2] if len(f)>2 else '') for f in (find(find(c,'fields')[0],'field') if find(c,'fields') else [])}
    comps[val(c,'ref')]=dict(value=val(c,'value'),footprint=val(c,'footprint'),fields=flds)
json.dump({'schpad':{f'{a}\t{b}':v for (a,b),v in schpad.items()},'comps':comps},open(sys.argv[2],'w'))
print('pads',len(schpad),'comps',len(comps))
