import re,sys
for fn in ['fpga.kicad_sch','if.kicad_sch']:
    s=open(fn,encoding='utf-8').read(); n=0
    def fix_inst(m):
        global n
        ref,letter,unit=m.group(1),m.group(2),int(m.group(3))
        assert ord(letter)-64==unit,(ref,letter,unit); n+=1
        return f'(reference "{ref}")\n\t\t\t\t\t(unit {unit})'
    s=re.sub(r'\(reference "(U3[045])([A-G])"\)\s*\(unit (\d+)\)',fix_inst,s)
    # symbol body: (unit N) precedes property Reference within the same symbol
    def fix_prop(m):
        global n
        unit=int(m.group(1)); ref,letter=m.group(3),m.group(4)
        assert ord(letter)-64==unit,(ref,letter,unit); n+=1
        return m.group(0).replace(f'"Reference" "{ref}{letter}"',f'"Reference" "{ref}"')
    s=re.sub(r'\(unit (\d+)\)((?:(?!\(property|\(unit ).)*?)\(property "Reference" "(U3[045])([A-G])"',fix_prop,s,flags=re.S)
    open(fn,'w',encoding='utf-8',newline='\n').write(s); print(fn,n)

