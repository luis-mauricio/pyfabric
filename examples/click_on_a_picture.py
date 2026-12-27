"""Read lines from the picture of a stereonet by clicking on them.

Run it in a terminal, from the pyfabric folder:

    python examples/click_on_a_picture.py
    python examples/click_on_a_picture.py my_stereonet.png
"""

import sys
from pathlib import Path

folder = Path(__file__).parents[1]
sys.path.insert(0, str(folder))  # finds the pyfabric folder

from pyfabric import Stereonet, click_points, stereonet_points, write_data  # noqa: E402

picture = sys.argv[1] if len(sys.argv) > 1 else folder / "data" / "stereonet.png"
output = Path("clicked_lines.csv")
if output.exists():
    sys.exit(f"{output} already exists. Move or rename it first.")

ends = click_points(picture, count=2, title="Click on the west end of the circle, then on the east")
if len(ends) < 2:
    sys.exit("Both ends of the circle are needed.")
west, east = ends
points = click_points(picture, title="Click on the lines")
if not len(points):
    sys.exit("No points.")

# For poles, use data="poles". For a Wulff net, use projection="equal_angle".
lines = stereonet_points(points, west, east)
print(lines)
write_data(output, lines)

# The lines over the picture, to check them.
net = Stereonet()
net.background(picture, west, east)
net.lines(lines, color="#D55E00", markersize=4)
net.save("clicked_lines.png")
print("Saved: clicked_lines.csv and clicked_lines.png")
