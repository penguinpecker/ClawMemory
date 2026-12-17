from pathlib import Path
import subprocess

steps = [
    (0, 6),
    (1, 5),
    ("wait0", 5),
    (2, 7),
    (3, 6),
    (4, 7),
    (5, 6),
    ("wait2", 5),
    (6, 7),
    (7, 4),
    (8, 6),
    (9, 6),
]
Path("frames/demo.txt").write_text(
    "".join(f"file {i}.png\nduration {s}\n" for i, s in steps) + "file 9.png\n"
)
subprocess.run(
    "ffmpeg -loglevel error -y -f concat -safe 0 -i frames/demo.txt -vf fps=12 -c:v libx264 -pix_fmt yuv420p -movflags +faststart ClawMemory.mp4".split(),
    check=True,
)
