"""Build the F chanter with the G-sharp and F holes raised 1 mm."""
import os
import sys

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
sys.path.insert(0, os.path.join(HERE, "..", "libraries"))
import chanter_hole_shift

if __name__ == "__main__":
    chanter_hole_shift.run(__file__, "reference-v0.23.0.FCStd",
                           "3716c6e3886aee086b6bd5ea3de7cb63710f634ec7db640d4c900aaf9c87c055",
                           "chanter-F-archaic-round-back.FCStd", "archaic F", "0.24.0")
