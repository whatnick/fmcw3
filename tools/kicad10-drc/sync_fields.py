import pcbnew,json,sys
d=json.load(open(sys.argv[2])); comps=d['comps']
b=pcbnew.LoadBoard(sys.argv[1])
skip={'Reference','Value','Footprint','Component Class'}
st=dict(added=0,changed=0,value=0,fpid=0)
for fp in b.GetFootprints():
    c=comps.get(fp.GetReference())
    if not c: print('no comp',fp.GetReference()); continue
    if fp.GetValue()!=c['value']: print('value',fp.GetReference(),fp.GetValue(),'->',c['value']); fp.SetValue(c['value']); st['value']+=1
    if fp.GetFPID().GetUniStringLibId()!=c['footprint']: print('fpid',fp.GetReference(),fp.GetFPID().GetUniStringLibId(),'!=',c['footprint']); st['fpid']+=1
    for name,v in c['fields'].items():
        if name in skip: continue
        if fp.HasField(name):
            if fp.GetFieldText(name)!=v: fp.SetField(name,v); st['changed']+=1
        else:
            fp.SetField(name,v); f=fp.GetField(name); f.SetVisible(False); f.SetLayer(pcbnew.F_Fab if fp.GetLayer()==pcbnew.F_Cu else pcbnew.B_Fab); f.SetPosition(fp.GetPosition()); st['added']+=1
print(st)
pcbnew.SaveBoard(sys.argv[1],b)
