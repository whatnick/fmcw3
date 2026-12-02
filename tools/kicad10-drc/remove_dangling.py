import pcbnew,sys,json
b=pcbnew.LoadBoard(sys.argv[1]); j=json.load(open(sys.argv[2]))
if len(sys.argv)>3 and sys.argv[3]=='zones':
    zs=[z for z in b.Zones() if z.GetNetname()=='/3V3A' and z.GetLayer()==pcbnew.B_Cu and z.GetAssignedPriority()==1]
    zs.sort(key=lambda z:z.GetBoundingBox().GetY())
    print('3V3A prio1 zones',len(zs)); zs[-1].SetAssignedPriority(2)
ids={i['uuid'] for v in j['violations'] if v['type'] in ('track_dangling','via_dangling') for i in v['items'][:1]}
dels=[t for t in b.GetTracks() if t.m_Uuid.AsString() in ids]
for t in dels: print('delete',t.GetClass(),t.GetNetname(),t.GetLayerName(),round(pcbnew.ToMM(t.GetLength()) if t.GetClass()=='PCB_TRACK' else 0,3)); b.Remove(t)
pcbnew.SaveBoard(sys.argv[1],b)
