param($name)
$k="C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"; $o="$env:TEMP\fmcw3-drc-$name.json"
Push-Location $PSScriptRoot\..\..\hardware
& $k pcb drc --format json --severity-all --schematic-parity -o $o fmcw3.kicad_pcb 2>&1 | Select -Last 3
Pop-Location
python -c "import json,collections,sys;j=json.load(open(sys.argv[1]));[print(k, sorted(collections.Counter(v['type'] for v in j[k]).items(),key=lambda x:-x[1])) for k in ('violations','schematic_parity','unconnected_items')]" $o

