import pcbnew,sys,os
b=pcbnew.LoadBoard(sys.argv[1]); root=sys.argv[2]; refs=sys.argv[3].split(',')
io=pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
done=set()
for r in refs:
    fp=b.FindFootprintByReference(r); lid=fp.GetFPID(); nick=str(lid.GetLibNickname()); name=str(lid.GetLibItemName())
    if (nick,name) in done: continue
    path=os.path.join(root,nick+'.pretty')
    if not os.path.isdir(path): os.makedirs(path)
    c=pcbnew.Cast_to_FOOTPRINT(fp.Duplicate(False)) if hasattr(fp,'Duplicate') else pcbnew.FOOTPRINT(fp)
    c.SetParent(None) if hasattr(c,'SetParent') else None
    if c.IsFlipped(): c.Flip(c.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    c.SetOrientationDegrees(0); c.SetPosition(pcbnew.VECTOR2I(0,0))
    for p in c.Pads(): p.SetNetCode(0)
    c.SetReference('REF**'); c.SetFPID(pcbnew.LIB_ID('',name))
    io.FootprintSave(path,c); done.add((nick,name)); print('saved',nick,name,'from',r)



