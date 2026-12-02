"""Re-place silkscreen reference/value fields so they do not overlap.

Usage: place_refs.py <board.kicad_pcb>   (KiCad 10 bundled Python)

Visible footprint fields on silkscreen that collide with pad mask openings,
F/B.Mask graphics, other silkscreen, other text, or the board edge are moved
to the nearest free candidate position around their footprint (0 or 90 deg).
Fields already clear are left untouched. If no clear position exists the
field is hidden and listed, so it still appears on the Fab layer drawing.
"""
import math
import sys
from collections import defaultdict

import pcbnew

GAP = 0.05          # mm clearance to other silk/text
MASK_GAP = 0.05     # mm clearance to mask apertures
EDGE_GAP = 0.25     # mm clearance to Edge.Cuts
CELL = 2.0
mm = pcbnew.ToMM


class Index:
    def __init__(self):
        self.grid = defaultdict(list)
        self.items = []

    def add(self, item, owner=None):
        idx = len(self.items)
        self.items.append((item, owner))
        x0, y0, x1, y1 = bbox(item)
        for gx in range(int(math.floor(x0 / CELL)), int(math.floor(x1 / CELL)) + 1):
            for gy in range(int(math.floor(y0 / CELL)), int(math.floor(y1 / CELL)) + 1):
                self.grid[(gx, gy)].append(idx)
        return idx

    def remove(self, idx):
        self.items[idx] = (None, None)

    def query(self, r):
        seen = set()
        for gx in range(int(math.floor(r[0] / CELL)), int(math.floor(r[2] / CELL)) + 1):
            for gy in range(int(math.floor(r[1] / CELL)), int(math.floor(r[3] / CELL)) + 1):
                for i in self.grid.get((gx, gy), ()):
                    if i not in seen:
                        seen.add(i)
                        if self.items[i][0] is not None:
                            yield i, self.items[i]


def bbox(item):
    if item[0] == "rect":
        return item[1:5]
    _, ax, ay, bx, by, hw = item
    return min(ax, bx) - hw, min(ay, by) - hw, max(ax, bx) + hw, max(ay, by) + hw


def pt_rect_dist(px, py, r):
    dx = max(r[0] - px, 0, px - r[2])
    dy = max(r[1] - py, 0, py - r[3])
    return math.hypot(dx, dy)


def pt_seg_dist(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * vx + (py - ay) * vy) / L))
    return math.hypot(px - ax - t * vx, py - ay - t * vy)


def seg_hits_rect(ax, ay, bx, by, r):
    t0, t1 = 0.0, 1.0
    dx, dy = bx - ax, by - ay
    for p, q in ((-dx, ax - r[0]), (dx, r[2] - ax), (-dy, ay - r[1]), (dy, r[3] - ay)):
        if p == 0:
            if q < 0:
                return False
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def collides(rect, item, gap):
    if item[0] == "rect":
        o = item[1:5]
        return not (rect[2] + gap <= o[0] or o[2] + gap <= rect[0] or
                    rect[3] + gap <= o[1] or o[3] + gap <= rect[1])
    _, ax, ay, bx, by, hw = item
    if seg_hits_rect(ax, ay, bx, by, rect):
        return True
    d = min(pt_rect_dist(ax, ay, rect), pt_rect_dist(bx, by, rect),
            *(pt_seg_dist(cx, cy, ax, ay, bx, by) for cx in (rect[0], rect[2]) for cy in (rect[1], rect[3])))
    return d < hw + gap


def shape_items(s):
    """Obstacle primitives for a PCB_SHAPE."""
    hw = mm(s.GetWidth()) / 2
    if s.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        a, b = s.GetStart(), s.GetEnd()
        return [("seg", mm(a.x), mm(a.y), mm(b.x), mm(b.y), hw)]
    if s.GetShape() == pcbnew.SHAPE_T_RECTANGLE and not s.IsFilled():
        a, b = s.GetStart(), s.GetEnd()
        x0, y0, x1, y1 = mm(a.x), mm(a.y), mm(b.x), mm(b.y)
        return [("seg", x0, y0, x1, y0, hw), ("seg", x1, y0, x1, y1, hw),
                ("seg", x1, y1, x0, y1, hw), ("seg", x0, y1, x0, y0, hw)]
    if s.GetShape() == pcbnew.SHAPE_T_ARC:
        pts = [s.GetStart(), s.GetArcMid(), s.GetEnd()]
        return [("seg", mm(p.x), mm(p.y), mm(q.x), mm(q.y), hw) for p, q in zip(pts, pts[1:])]
    bb = s.GetBoundingBox()
    return [("rect", mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))]


def text_rect(t):
    bb = t.GetBoundingBox()
    return (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))


def main(path):
    board = pcbnew.LoadBoard(path)
    sides = {pcbnew.F_SilkS: pcbnew.F_Mask, pcbnew.B_SilkS: pcbnew.B_Mask}
    idx = {l: Index() for l in sides}
    gaps = {}
    outline = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(outline, False)

    def add(layer, item, gap, owner=None):
        i = idx[layer].add(item, owner)
        gaps[(layer, i)] = gap
        return i

    for d in board.GetDrawings():
        if d.GetClass() != "PCB_SHAPE":
            if d.GetLayer() in sides and d.GetClass() in ("PCB_TEXT", "PCB_TEXTBOX"):
                add(d.GetLayer(), ("rect",) + text_rect(d), GAP)
            continue
        if d.GetLayer() == pcbnew.Edge_Cuts:
            for it in shape_items(d):
                for l in sides:
                    add(l, it, EDGE_GAP)
        elif d.GetLayer() in sides:
            for it in shape_items(d):
                add(d.GetLayer(), it, GAP)
        else:
            for l, m in sides.items():
                if d.GetLayer() == m:
                    for it in shape_items(d):
                        add(l, it, MASK_GAP)

    fields = []
    for fp in board.Footprints():
        ref = fp.GetReference()
        for p in fp.Pads():
            for l, m in sides.items():
                if p.IsOnLayer(m):
                    bb = p.GetBoundingBox()
                    e = mm(p.GetSolderMaskExpansion(m))
                    add(l, ("rect", mm(bb.GetLeft()) - e, mm(bb.GetTop()) - e,
                            mm(bb.GetRight()) + e, mm(bb.GetBottom()) + e), MASK_GAP, ref)
        for g in fp.GraphicalItems():
            if g.GetLayer() not in sides:
                continue
            if g.GetClass() == "PCB_SHAPE":
                for it in shape_items(g):
                    add(g.GetLayer(), it, GAP, ref)
            elif g.GetClass() in ("PCB_TEXT", "PCB_FIELD") and g.IsVisible():
                add(g.GetLayer(), ("rect",) + text_rect(g), GAP, ref)
        for f in (fp.Reference(), fp.Value()):
            if f.IsVisible() and f.GetLayer() in sides:
                fields.append((fp, f))

    def inside_board(r):
        corners = [(r[0], r[1]), (r[2], r[1]), (r[0], r[3]), (r[2], r[3])]
        return all(outline.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))) for x, y in corners)

    def free(layer, r, skip=None):
        if not inside_board(r):
            return False
        for i, (it, owner) in idx[layer].query((r[0] - 1, r[1] - 1, r[2] + 1, r[3] + 1)):
            if i == skip:
                continue
            if collides(r, it, gaps[(layer, i)]):
                return False
        return True

    field_idx = {}
    for fp, f in fields:
        field_idx[id(f)] = add(f.GetLayer(), ("rect",) + text_rect(f), GAP, fp.GetReference())

    pending = [(fp, f) for fp, f in fields if not free(f.GetLayer(), text_rect(f), field_idx[id(f)])]
    pending.sort(key=lambda x: -x[0].GetBoundingBox(False).GetArea())
    print("fields", len(fields), "in conflict", len(pending))

    moved = hidden = 0
    for fp, f in pending:
        layer = f.GetLayer()
        idx[layer].remove(field_idx[id(f)])
        orig_pos, orig_angle = f.GetPosition(), f.GetTextAngleDegrees()
        cy = fp.GetCourtyard(pcbnew.F_CrtYd if layer == pcbnew.F_SilkS else pcbnew.B_CrtYd).BBox()
        if cy.GetWidth() == 0:
            cy = fp.GetBoundingBox(False)
        bx0, by0, bx1, by1 = mm(cy.GetLeft()), mm(cy.GetTop()), mm(cy.GetRight()), mm(cy.GetBottom())
        cx, cyy = (bx0 + bx1) / 2, (by0 + by1) / 2
        best = None
        orig_size, orig_thick = f.GetTextSize(), f.GetTextThickness()
        small = pcbnew.VECTOR2I(pcbnew.FromMM(0.6), pcbnew.FromMM(0.6))
        attempts = [(None, (0.05, 0.3, 0.6, 1.0, 1.5, 2.2, 3.0), (0, -0.5, 0.5, -1.0, 1.0, -1.6, 1.6))]
        if orig_size.y > small.y:
            attempts.append((small, (0.05, 0.3, 0.6, 1.0, 1.5, 2.2, 3.0), (0, -0.5, 0.5, -1.0, 1.0, -1.6, 1.6)))
        attempts.append((small if orig_size.y > small.y else None,
                         [x / 10 for x in range(0, 41, 2)], [s / 10 for s in range(-30, 31, 3)]))
        for size, offsets, shifts in attempts:
            if size is not None:
                f.SetTextSize(size)
                f.SetTextThickness(pcbnew.FromMM(0.1))
            else:
                f.SetTextSize(orig_size)
                f.SetTextThickness(orig_thick)
            for ang in (0, 90):
                f.SetTextAngleDegrees(ang)
                f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(cx), pcbnew.FromMM(cyy)))
                r0 = text_rect(f)
                w, h = r0[2] - r0[0], r0[3] - r0[1]
                cands = [(cx, cyy)]
                for off in offsets:
                    for s in shifts:
                        cands += [(cx + s, by0 - off - h / 2), (cx + s, by1 + off + h / 2),
                                  (bx0 - off - w / 2, cyy + s), (bx1 + off + w / 2, cyy + s)]
                for x, y in cands:
                    dist = math.hypot(x - cx, y - cyy) + (0.2 if ang else 0)
                    if best and dist >= best[0]:
                        continue
                    r = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                    if free(layer, r):
                        best = (dist, x, y, ang, size)
            if best:
                break
        if best:
            _, x, y, ang, size = best
            if size is not None:
                f.SetTextSize(size)
                f.SetTextThickness(pcbnew.FromMM(0.1))
            f.SetTextAngleDegrees(ang)
            f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
            field_idx[id(f)] = add(layer, ("rect",) + text_rect(f), GAP, fp.GetReference())
            moved += 1
        else:
            f.SetTextSize(orig_size)
            f.SetTextThickness(orig_thick)
            f.SetTextAngleDegrees(orig_angle)
            f.SetPosition(orig_pos)
            f.SetVisible(False)
            hidden += 1
            print("hidden", fp.GetReference(), f.GetName(), f.GetText())
    pcbnew.SaveBoard(path, board)
    print("moved", moved, "hidden", hidden)


if __name__ == "__main__":
    main(sys.argv[1])
