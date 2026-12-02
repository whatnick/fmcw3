"""Refill all copper zones (run with KiCad 10 Python). Usage: refill_zones.py <board>"""
import sys
import pcbnew

board = pcbnew.LoadBoard(sys.argv[1])
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(sys.argv[1], board)
print("refilled", len(board.Zones()), "zones")
