"""Footprint library repairs for KiCad 10 DRC, mirrored onto the board.

Usage (KiCad 10 bundled Python, cwd = hardware/):
  python fp_repair.py courtyard <board> <fpname,...> [excess_mm]
      Redraw the F.CrtYd rectangle of each library footprint as the bounding
      box of its pads and F.Fab body plus `excess_mm` (default 0.10 mm, the
      IPC-7351B least-density courtyard excess).
  python fp_repair.py clipsilk <board> [fpname,...]
      Cut silkscreen segments where they cross the footprint's own pad mask
      apertures (fabs clip these anyway; KiCad 10 reports silk_over_copper).
  python fp_repair.py sync <board> <layer,...> [fpname,...]
      Replace graphics on the given layers of every board instance with the
      library version so lib_footprint_mismatch stays clean.

Library footprints are located through hardware/fp-lib-table.
"""
import math
import os
import re
import sys

import pcbnew

GRAVEYARD = []  # removed SWIG items must outlive the loop or proxies corrupt
IO = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
MM = pcbnew.FromMM


def lib_dirs():
    text = open("fp-lib-table", encoding="utf-8").read()
    out = {}
    for name, uri in re.findall(r'\(name "?([^")\s]+)"?\).*?\(uri "?([^")\s]+)"?\)', text):
        out[name] = uri.replace("${KIPRJMOD}", os.getcwd())
    return out


def used_footprints(board):
    return sorted({(str(f.GetFPID().GetLibNickname()), str(f.GetFPID().GetLibItemName()))
                   for f in board.Footprints()})


def select(board, names):
    used = used_footprints(board)
    return [u for u in used if not names or u[1] in names]


def load(dirs, nick, name):
    return IO.FootprintLoad(dirs[nick], name)


def save(dirs, nick, fp):
    IO.FootprintSave(dirs[nick], fp)


def bbox_union(boxes):
    x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
    return x0, y0, x1, y1


def courtyard(board, names, excess):
    dirs = lib_dirs()
    for nick, name in select(board, names):
        fp = load(dirs, nick, name)
        boxes = []
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            boxes.append((bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
        for g in fp.GraphicalItems():
            if g.GetLayer() == pcbnew.F_Fab and g.GetClass() == "PCB_SHAPE":
                bb = g.GetBoundingBox()
                w = g.GetWidth() // 2
                boxes.append((bb.GetLeft() + w, bb.GetTop() + w, bb.GetRight() - w, bb.GetBottom() - w))
        x0, y0, x1, y1 = bbox_union(boxes)
        e = MM(excess)
        grid = MM(0.01)
        x0 = math.floor((x0 - e) / grid) * grid; y0 = math.floor((y0 - e) / grid) * grid
        x1 = math.ceil((x1 + e) / grid) * grid; y1 = math.ceil((y1 + e) / grid) * grid
        old = [g for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.F_CrtYd]
        width = old[0].GetWidth() if old else MM(0.05)
        for g in old:
            fp.Remove(g)
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for i in range(4):
            s = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT)
            s.SetLayer(pcbnew.F_CrtYd)
            s.SetWidth(width)
            s.SetStart(pcbnew.VECTOR2I(*corners[i]))
            s.SetEnd(pcbnew.VECTOR2I(*corners[(i + 1) % 4]))
            fp.Add(s)
        save(dirs, nick, fp)
        print("courtyard", nick, name, [round(pcbnew.ToMM(v), 2) for v in (x0, y0, x1, y1)])


def clipsilk(board, names):
    dirs = lib_dirs()
    step = MM(0.005)
    min_len = MM(0.1)
    margin = MM(0.02)
    for nick, name in select(board, names):
        fp = load(dirs, nick, name)
        changed = 0
        for layer, mask in ((pcbnew.F_SilkS, pcbnew.F_Mask), (pcbnew.B_SilkS, pcbnew.B_Mask)):
            segs = [g for g in fp.GraphicalItems()
                    if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == layer
                    and g.GetShape() == pcbnew.SHAPE_T_SEGMENT]
            pads = [p for p in fp.Pads() if p.IsOnLayer(mask)]
            for g in segs:
                keepout = pcbnew.SHAPE_POLY_SET()
                clr = g.GetWidth() // 2 + margin
                for p in pads:
                    p.TransformShapeToPolygon(keepout, mask, clr + p.GetSolderMaskExpansion(mask),
                                              MM(0.005), pcbnew.ERROR_OUTSIDE)
                a, b = g.GetStart(), g.GetEnd()
                length = math.hypot(b.x - a.x, b.y - a.y)
                n = max(1, int(length // step))
                pts = [pcbnew.VECTOR2I(int(a.x + (b.x - a.x) * i / n), int(a.y + (b.y - a.y) * i / n))
                       for i in range(n + 1)]
                inside = [keepout.Contains(q) for q in pts]
                if not any(inside):
                    continue
                runs, start = [], None
                for i, ins in enumerate(inside):
                    if not ins and start is None:
                        start = i
                    if (ins or i == n) and start is not None:
                        end = i if not ins else i - 1
                        runs.append((pts[start], pts[end]))
                        start = None
                fp.Remove(g)
                for s, e in runs:
                    if math.hypot(e.x - s.x, e.y - s.y) < min_len:
                        continue
                    ns = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT)
                    ns.SetLayer(layer)
                    ns.SetWidth(g.GetWidth())
                    ns.SetStart(s)
                    ns.SetEnd(e)
                    fp.Add(ns)
                changed += 1
        if changed:
            save(dirs, nick, fp)
            print("clipsilk", nick, name, changed)


def nosilk(board, names):
    dirs = lib_dirs()
    for nick, name in select(board, names):
        fp = load(dirs, nick, name)
        items = [g for g in list(fp.GraphicalItems())
                 if g.GetClass() == "PCB_SHAPE" and g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]
        for g in items:
            fp.Remove(g)
        GRAVEYARD.extend(items + [fp])
        save(dirs, nick, fp)
        print("nosilk", nick, name, len(items))


def clipedge(board, names, margin_mm=0.25, layer=pcbnew.Edge_Cuts):
    """Clip library silk that the board instance places over the board edge, or
    over board-level graphics on `layer` (e.g. F.Mask openings over RF lines)."""
    dirs = lib_dirs()
    outline = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(outline, False)
    edges = [(d.GetStart(), d.GetEnd(), d.GetWidth() // 2 if layer != pcbnew.Edge_Cuts else 0)
             for d in board.GetDrawings()
             if d.GetClass() == "PCB_SHAPE" and d.GetLayer() == layer
             and d.GetShape() == pcbnew.SHAPE_T_SEGMENT]
    step = MM(0.005)
    for nick, name in select(board, names):
        inst = [f for f in board.Footprints() if str(f.GetFPID().GetLibItemName()) == name]
        fp = load(dirs, nick, name)
        changed = 0
        for g in [g for g in list(fp.GraphicalItems())
                  if g.GetClass() == "PCB_SHAPE" and g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)
                  and g.GetShape() == pcbnew.SHAPE_T_SEGMENT]:
            a, b = g.GetStart(), g.GetEnd()
            n = max(1, int(math.hypot(b.x - a.x, b.y - a.y) // step))
            pts = [pcbnew.VECTOR2I(int(a.x + (b.x - a.x) * i / n), int(a.y + (b.y - a.y) * i / n))
                   for i in range(n + 1)]
            lim = MM(margin_mm) + g.GetWidth() // 2

            def bad(q):
                for f in inst:
                    if f.IsFlipped():
                        raise SystemExit("clipedge: flipped instance not supported")
                    ang = -math.radians(f.GetOrientationDegrees())
                    x = f.GetPosition().x + q.x * math.cos(ang) - q.y * math.sin(ang)
                    y = f.GetPosition().y + q.x * math.sin(ang) + q.y * math.cos(ang)
                    if layer == pcbnew.Edge_Cuts and not outline.Contains(pcbnew.VECTOR2I(int(x), int(y))):
                        return True
                    for s, e, ehw in edges:
                        vx, vy = e.x - s.x, e.y - s.y
                        L = vx * vx + vy * vy
                        t = 0 if L == 0 else max(0, min(1, ((x - s.x) * vx + (y - s.y) * vy) / L))
                        if math.hypot(x - s.x - t * vx, y - s.y - t * vy) < lim + ehw:
                            return True
                return False

            inside = [bad(q) for q in pts]
            if not any(inside):
                continue
            fp.Remove(g)
            start = None
            for i, ins in enumerate(inside + [True]):
                if not ins and start is None:
                    start = i
                elif ins and start is not None:
                    s, e = pts[start], pts[i - 1]
                    if math.hypot(e.x - s.x, e.y - s.y) >= MM(0.1):
                        ns = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT)
                        ns.SetLayer(g.GetLayer())
                        ns.SetWidth(g.GetWidth())
                        ns.SetStart(s)
                        ns.SetEnd(e)
                        fp.Add(ns)
                    start = None
            changed += 1
        if changed:
            save(dirs, nick, fp)
            print("clipedge", nick, name, changed)


def pin1(board, names):
    """Shrink silkscreen circles (pin-1 dots) that touch their own pad apertures."""
    dirs = lib_dirs()
    for nick, name in select(board, names):
        fp = load(dirs, nick, name)
        GRAVEYARD.append(fp)
        changed = 0
        for g in list(fp.GraphicalItems()):
            if not (g.GetClass() == "PCB_SHAPE" and g.GetShape() == pcbnew.SHAPE_T_CIRCLE
                    and g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)):
                continue
            mask = pcbnew.F_Mask if g.GetLayer() == pcbnew.F_SilkS else pcbnew.B_Mask
            c = g.GetCenter()
            hw = g.GetWidth() // 2
            dmin = None
            for p in fp.Pads():
                if not p.IsOnLayer(mask):
                    continue
                bb = p.GetBoundingBox()
                bb.Inflate(p.GetSolderMaskExpansion(mask) + MM(0.05))
                dx = max(bb.GetLeft() - c.x, 0, c.x - bb.GetRight())
                dy = max(bb.GetTop() - c.y, 0, c.y - bb.GetBottom())
                d = math.hypot(dx, dy)
                dmin = d if dmin is None else min(dmin, d)
            r = g.GetRadius()
            if dmin is not None and r + hw > dmin:
                new_r = int(dmin - hw)
                if new_r < MM(0.05):
                    fp.Remove(g)
                    GRAVEYARD.append(g)
                else:
                    g.SetEnd(pcbnew.VECTOR2I(c.x + new_r, c.y))
                changed += 1
        if changed:
            save(dirs, nick, fp)
            print("pin1", nick, name, changed)


def sync(board_path, layers, names):
    board = pcbnew.LoadBoard(board_path)
    dirs = lib_dirs()
    layer_ids = {board.GetLayerID(l) for l in layers}
    flipped_ids = layer_ids | {pcbnew.FlipLayer(l) for l in layer_ids}
    cache = {}
    graveyard = []  # keep SWIG wrappers alive; freeing them corrupts other proxies
    count = 0
    for fp in board.Footprints():
        nick, name = str(fp.GetFPID().GetLibNickname()), str(fp.GetFPID().GetLibItemName())
        if names and name not in names:
            continue
        if nick not in dirs:
            continue
        lib = load(dirs, nick, name)
        lib.SetParent(board)
        lib.SetPosition(fp.GetPosition())
        if fp.IsFlipped():
            lib.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
        lib.SetOrientation(fp.GetOrientation())
        lp = sorted((p.GetNumber(), p.GetPosition().x, p.GetPosition().y) for p in lib.Pads())
        bp = sorted((p.GetNumber(), p.GetPosition().x, p.GetPosition().y) for p in fp.Pads())
        if len(lp) != len(bp) or any(l[0] != b[0] or abs(l[1] - b[1]) > 2 or abs(l[2] - b[2]) > 2
                                     for l, b in zip(lp, bp)):
            print("SKIP pad mismatch", fp.GetReference(), name)
            continue
        new_items = [g for g in list(lib.GraphicalItems())
                     if g.GetClass() == "PCB_SHAPE" and g.GetLayer() in flipped_ids]
        for g in new_items:
            lib.Remove(g)
        for g in list(fp.GraphicalItems()):
            if g.GetClass() == "PCB_SHAPE" and g.GetLayer() in flipped_ids:
                fp.Remove(g)
                graveyard.append(g)
        for g in new_items:
            fp.Add(g)
        graveyard.append(lib)
        count += 1
    pcbnew.SaveBoard(board_path, board)
    print("synced", count, "footprints on", layers)


def main():
    cmd, board_path = sys.argv[1], sys.argv[2]
    if cmd == "sync":
        layers = sys.argv[3].split(",")
        names = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else set()
        sync(board_path, layers, names)
        return
    board = pcbnew.LoadBoard(board_path)
    names = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[3] else set()
    if cmd == "courtyard":
        courtyard(board, names, float(sys.argv[4]) if len(sys.argv) > 4 else 0.10)
    elif cmd == "clipsilk":
        clipsilk(board, names)
    elif cmd == "nosilk":
        nosilk(board, names)
    elif cmd == "clipedge":
        clipedge(board, names)
    elif cmd == "clipmask":
        clipedge(board, names, 0.05, pcbnew.F_Mask)
    elif cmd == "pin1":
        pin1(board, names)


if __name__ == "__main__":
    main()
