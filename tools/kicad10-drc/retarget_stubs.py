"""Move track endpoints that ended on removed redundant vias onto the kept via.

Usage: retarget_stubs.py <board>   (KiCad 10 Python)
"""
import sys
import pcbnew

# (net, removed via xy, kept via xy) from fix_text_and_vias.py
MOVES = [
    ("GND", (194.89, 116.13), (194.98, 116.55)),
    ("GND", (197.59, 118.85), (197.17, 118.81)),
    # U34 pad 22 stub lost its last 0.128 mm piece in a dangling pass.
    ("GND", (197.685, 118.761), (197.17, 118.81)),
    ("/3V3A", (190.53, 81.83), (190.47, 82.22)),
    ("/3V6", (181.60, 81.10), (181.65, 81.55)),
    ("/5V", (191.14, 96.86), (191.15, 96.42)),
]
TOL = 0.02

board = pcbnew.LoadBoard(sys.argv[1])
vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
for net, old, new in MOVES:
    kept = min((v for v in vias if v.GetNetname() == net),
               key=lambda v: (pcbnew.ToMM(v.GetPosition().x) - new[0]) ** 2
               + (pcbnew.ToMM(v.GetPosition().y) - new[1]) ** 2)
    kp = kept.GetPosition()
    for t in board.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() != net:
            continue
        for getter, setter in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            p = getter()
            if abs(pcbnew.ToMM(p.x) - old[0]) < TOL and abs(pcbnew.ToMM(p.y) - old[1]) < TOL:
                setter(pcbnew.VECTOR2I(kp.x, kp.y))
                print("retargeted", net, t.GetLayerName(), old, "->", new)
pcbnew.SaveBoard(sys.argv[1], board)
