import re,sys,glob,os
keep={'Reference','Value','Datasheet','Description'}
for fn in glob.glob(os.path.join(sys.argv[1],'*.pretty','*.kicad_mod')):
    s=open(fn,encoding='utf-8').read(); out=[]; i=0; removed=0
    name=os.path.splitext(os.path.basename(fn))[0]
    while True:
        m=re.compile(r'\n\t\(property "([^"]+)" "((?:[^"\\]|\\.)*)"').search(s,i)
        if not m: out.append(s[i:]); break
        st=m.start()+1; d=0; j=st
        while True:
            if s[j]=='(': d+=1
            elif s[j]==')':
                d-=1
                if d==0: break
            elif s[j]=='"':
                j+=1
                while s[j]!='"': j+= 2 if s[j]=='\\' else 1
            j+=1
        out.append(s[i:m.start()])
        if m.group(1) in keep:
            blk=s[m.start():j+1]
            if m.group(1)=='Value': blk=blk.replace(f'"Value" "{m.group(2)}"',f'"Value" "{name}"',1)
            out.append(blk)
        else: removed+=1
        i=j+1
    open(fn,'w',encoding='utf-8',newline='\n').write(''.join(out)); print(os.path.basename(fn),'removed',removed)
