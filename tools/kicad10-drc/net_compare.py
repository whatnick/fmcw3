import pcbnew,json,sys,collections
d=json.load(open(sys.argv[2])); schpad={tuple(k.split('\t')):v for k,v in d['schpad'].items()}
b=pcbnew.LoadBoard(sys.argv[1])
m=collections.defaultdict(collections.Counter); missing=[]; nopcb=[]
for fp in b.GetFootprints():
    r=fp.GetReference()
    for p in fp.Pads():
        num=p.GetNumber()
        if not num: continue
        pn=p.GetNetname(); sn=schpad.get((r,num))
        if sn is None:
            if pn: missing.append((r,num,pn))
            continue
        if sn.startswith('unconnected-') and pn=='': continue
        m[pn][sn]+=1
split=[(k,v) for k,v in m.items() if len(v)>1]
rev=collections.defaultdict(set)
for k,v in m.items():
    for s in v: rev[s].add(k)
merge=[(s,k) for s,k in rev.items() if len(k)>1]
ren={k:next(iter(v)) for k,v in m.items() if len(v)==1 and k!=next(iter(v))}
print('pcb nets',len(m),'renames',len(ren),'splits',len(split),'merges',len(merge),'pads-not-in-sch',len(missing))
for k,v in split[:20]: print(' SPLIT',repr(k),dict(v))
for s,k in merge[:20]: print(' MERGE',repr(s),k)
for x in missing[:20]: print(' NOSCH',x)
json.dump(ren,open(sys.argv[3],'w'),indent=0)
