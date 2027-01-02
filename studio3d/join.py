"""Join the pictures of story3d.py into one silent film: python studio3d/join.py scene.json FRAMES_DIR OUT.mp4

Where the scene has two layers in a frame, one place melts into the next."""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

from calm import calm
from cinema import polish


def pictures(fr, folder):
    """The finished pictures in order, with the places melted into each other."""
    old, i = None, 0
    while i < len(fr):
        n = 1
        while len(fr[i]["layers"]) == 2 and i + n < len(fr) and len(fr[i + n]["layers"]) == 2:
            n += 1
        for m in range(n):
            ims = [cv2.imread("%s/f%05d_%d.jpg" % (folder, i + m, j)) for j in range(len(fr[i + m]["layers"]))]
            old = ims[0] if len(ims) == 1 else old if not ims else cv2.addWeighted(ims[0], 1 - (m + 1) / (n + 1), ims[1], (m + 1) / (n + 1), 0)
            yield old
        i += n


def main(scene, folder, out):
    with open(scene) as f:
        sc = json.load(f)
    fr = sc["frames"]
    lost = ["f%05d_%d" % (i, j) for i, q in enumerate(fr) for j in range(len(q["layers"])) if not os.path.exists("%s/f%05d_%d.jpg" % (folder, i, j))]
    if lost:
        raise SystemExit("%d pictures are missing: %s ..." % (len(lost), lost[:5]))
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", str(sc["fps"]), "-i", "-",
                          "-c:v", "libx264", "-crf", "13", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    cams = [q["layers"][0]["cam"] if len(q["layers"]) == 1 else None for q in fr]
    for im in calm(pictures(fr, folder), cams):
        big = cv2.resize(im, (1080, 1920), interpolation=cv2.INTER_LANCZOS4)
        k = .35 if im.shape[1] < 1080 else .18
        big = cv2.addWeighted(big, 1 + k, cv2.GaussianBlur(big, (0, 0), 1.3), -k, 0)      # crisp eyes and fur
        p.stdin.write(np.ascontiguousarray(polish(big)).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")


if __name__ == "__main__":
    main(*sys.argv[1:4])
