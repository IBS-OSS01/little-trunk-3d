"""Takes the shimmer out of grass, leaves and fur: every still spot is averaged over the pictures just before and after it.
Whatever moves (friends, props, the camera) is left exactly as it was drawn."""
import cv2
import numpy as np

REACH = 5          # pictures looked at on each side
STILL, MOVES = 4., 7.   # difference of the softened small pictures: below = still, above = moving


def small(im):
    h, w = im.shape[:2]
    return cv2.GaussianBlur(cv2.resize(im, (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), 1.2).astype(np.float32)


def _blend(near, i):
    im, sm = near[i]
    h, w = im.shape[:2]
    total, weight = im.astype(np.float32), np.ones((h, w), np.float32)
    for k, (other, so) in near.items():
        if k == i:
            continue
        diff = cv2.dilate(np.abs(so - sm).max(2), np.ones((3, 3), np.uint8))
        q = np.clip((MOVES - diff) / (MOVES - STILL), 0, 1)
        if q.max() > 0:
            q = cv2.resize(q, (w, h), interpolation=cv2.INTER_LINEAR)
            total += cv2.multiply(other.astype(np.float32), cv2.merge([q, q, q]))
            weight += q
    return cv2.divide(total, cv2.merge([weight] * 3)).round().clip(0, 255).astype(np.uint8)


def calm(pictures):
    """pictures: any iterable of same-sized BGR pictures, in order. Yields as many, calmed."""
    near, i, n = {}, 0, 0
    for im in pictures:
        near[n] = (im, small(im))
        n += 1
        while i + REACH < n:
            yield _blend(near, i)
            i += 1
            near.pop(i - REACH - 1, None)
    while i < n:
        yield _blend(near, i)
        i += 1
        near.pop(i - REACH - 1, None)
