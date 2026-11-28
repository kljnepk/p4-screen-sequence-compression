"""Regenerate the README figure from this repository's versioned CSV tables (Matplotlib)."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
GREEN, BLUE, ORANGE, GRAY, INK = "#137064", "#376a83", "#b1562c", "#99a9ad", "#16383f"


def rows(filename):
    with (ROOT / "data" / filename).open(newline="") as source:
        return list(csv.DictReader(source))


def axes_style(axis):
    axis.spines[:].set_visible(False)
    axis.tick_params(length=0, colors=INK, labelsize=10, pad=5)
    axis.set_axisbelow(True)
    axis.grid(axis="x", color="#dce6e5", linewidth=0.7)


def finish(fig, output):
    fig.savefig(ROOT / "figures" / output, dpi=155, facecolor="white", metadata={"Software": "Matplotlib"})
    plt.close(fig)

groups = rows("per_application.csv")
png = sum(int(r["png_bytes"]) for r in groups)
p4 = 8 + sum(int(r["p4_group_bytes"]) for r in groups)
zstd = 6 + sum(int(r["zstd_group_bytes"]) for r in groups)
extras = rows("paparazzi_results.csv")
changes = [100 * (int(r["p4_bytes"]) / int(r["grouped_zstd_bytes"]) - 1) for r in extras]
fig, (left, right) = plt.subplots(1, 2, figsize=(10.8, 3.45))
fig.subplots_adjust(left=.153, right=.963, top=.66, bottom=.22, wspace=.54)
gain = 100 * (1 - p4 / png)
fig.text(.025,.915,f"P4 used {gain:.2f}% less space than separate PNGs",size=19,weight="bold",color=INK)
fig.text(.025,.80,"Both P4 and grouped Zstandard recovered every RGB frame exactly.",size=11,color=INK)
for ax in (left,right):
    axes_style(ax)
left.set_title("256 screens from 13 applications",loc="left",size=11,weight="bold",color=INK)
sizes = [v/1e6 for v in (png,p4,zstd)]
left.barh(range(3),sizes,height=.49,color=[GRAY,GREEN,BLUE])
left.set_yticks(range(3),["Separate PNGs","P4","Grouped Zstandard"])
left.invert_yaxis()
left.set_xlim(0,65)
for i,num in enumerate(sizes):
    left.text(num+1,i,f"{num:.2f}",va="center",color=INK,fontsize=10)
left.set_xlabel("Archive size in decimal MB",color=INK)
right.set_title("Transfer to Android snapshot tests",loc="left",size=11,weight="bold",color=INK)
right.barh(range(2),changes,height=.42,color=[GREEN if n<0 else ORANGE for n in changes])
right.set_yticks(range(2),[f"{r['suite'].replace('ViewTest','').replace('Test','')} ({r['frames']})" for r in extras])
right.invert_yaxis()
right.set_xlim(-20,10)
right.set_xticks([-15,-10,-5,0,5,10])
right.axvline(0,color=INK,linewidth=1)
for i,num in enumerate(changes):
    right.text(num+(.4 if num>0 else -.4),i,f"{num:+.2f}%",va="center",ha="left" if num>0 else "right",color=INK,fontsize=9)
right.set_xlabel("P4 size change vs grouped Zstandard (%)",color=INK)
finish(fig,"screen-archives.png")
