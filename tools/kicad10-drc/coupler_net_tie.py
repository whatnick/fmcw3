import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]); fp=b.FindFootprintByReference('Z1')
fp.ClearNetTiePadGroups(); fp.AddNetTiePadGroup('1,2'); fp.AddNetTiePadGroup('3,4')
print(fp.IsNetTie()); pcbnew.SaveBoard(sys.argv[1],b)

