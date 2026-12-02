"""Enlarge sub-minimum silkscreen text and drop redundant same-net vias.

Usage: python fix_text_and_vias.py <board.kicad_pcb>

Run with KiCad 10's bundled Python (needs pcbnew).
"""
import sys

import pcbnew

TEXT_FIELDS = [
    ("U32", "Value"),
    ("C179", "Reference"), ("C180", "Reference"), ("C206", "Reference"),
    ("C213", "Reference"), ("C214", "Reference"), ("C215", "Reference"),
]

# One via from each same-net pair closer than 0.2 mm hole-to-hole.
# Each via is a parallel stitch/feed via; the remaining via keeps connectivity.
REDUNDANT_VIAS = [
    ("GND", 194.89, 116.13),
    ("GND", 197.59, 118.85),
    ("/3V3A", 190.53, 81.83),
    ("/3V6", 181.60, 81.10),
    ("/5V", 191.14, 96.86),
]


def main(path):
    board = pcbnew.LoadBoard(path)
    for ref, field in TEXT_FIELDS:
        fp = board.FindFootprintByReference(ref)
        txt = fp.Reference() if field == "Reference" else fp.Value()
        txt.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.6), pcbnew.FromMM(0.6)))
        txt.SetTextThickness(max(txt.GetTextThickness(), pcbnew.FromMM(0.1)))
        print("text", ref, field)

    vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    for net, x, y in REDUNDANT_VIAS:
        best = None
        for t in vias:
            if t.GetNetname() != net:
                continue
            p = t.GetPosition()
            d = (pcbnew.ToMM(p.x) - x) ** 2 + (pcbnew.ToMM(p.y) - y) ** 2
            if best is None or d < best[0]:
                best = (d, t)
        if best and best[0] < 0.01 ** 2 * 100:
            board.Remove(best[1])
            print("removed via", net, x, y)
        else:
            print("NOT FOUND", net, x, y)
    pcbnew.SaveBoard(path, board)


if __name__ == "__main__":
    main(sys.argv[1])
