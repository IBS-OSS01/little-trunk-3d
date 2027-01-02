"""Takes the shimmer out of grass, leaves and fur: every still spot is averaged over the pictures just before and after it.
Whatever moves (friends, props) is left exactly as it was drawn. When the camera moves, the other pictures are first laid
exactly over this one, and the faster it moves the fewer of them count: otherwise the grass would smear."""
import cv2
import numpy as np

REACH = 5          # pictures looked at on each side
STILL, MOVES = 4., 7.   # difference of the softened small pictures: below = still, above = moving


def small(im):
    h, w = im.shape[:2]
    return cv2.GaussianBlur(cv2.resize(im, (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), 1.2).astype(np.float32)


SLOW, FAST = 1., 5.     # how far (in pixels of a 1080 wide picture) the camera carries the picture's corners away


def _lay_over(a, b, w, h):
    """(matrix, share): how the picture of camera a has to be moved to lie over the one of camera b, and how much it counts."""
    if a is None or b is None:
        return None, 0.
    k, q = w / 1080, b[0] / a[0]
    m = np.float32([[q, 0, (b[1] - q * a[1]) * k], [0, q, (b[2] - q * a[2]) * k]])
    far = max(np.hypot(*(m @ (x, y, 1) - (x, y))) for x in (0, w) for y in (0, h)) / k
    return (m if far > .05 else None), float(np.clip((FAST - far) / (FAST - SLOW), 0, 1))


def _blend(near, i):
    im, sm, cam = near[i]
    h, w = im.shape[:2]
    total, weight = im.astype(np.float32), np.ones((h, w), np.float32)
    for k, (other, so, his) in near.items():
        if k == i:
            continue
        m, share = _lay_over(his, cam, w, h)
        if not share:
            continue
        if m is not None:
            other = cv2.warpAffine(other, m, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            so = small(other)
        diff = cv2.dilate(np.abs(so - sm).max(2), np.ones((3, 3), np.uint8))
        q = np.clip((MOVES - diff) / (MOVES - STILL), 0, 1) * np.float32(share)
        if q.max() > 0:
            q = cv2.resize(q, (w, h), interpolation=cv2.INTER_LINEAR)
            total += cv2.multiply(other.astype(np.float32), cv2.merge([q, q, q]))
            weight += q
    return cv2.divide(total, cv2.merge([weight] * 3)).round().clip(0, 255).astype(np.uint8)


def calm(pictures, cams=None):
    """pictures: any iterable of same-sized BGR pictures, in order. Yields as many, calmed.
    cams: for each picture the camera of scene.json (scale, x, y), or None while one place melts into the next."""
    near, i, n = {}, 0, 0
    for im in pictures:
        near[n] = (im, small(im), cams[n] if cams else (1., 0., 0.))
        n += 1
        while i + REACH < n:
            yield _blend(near, i)
            i += 1
            near.pop(i - REACH - 1, None)
    while i < n:
        yield _blend(near, i)
        i += 1
        near.pop(i - REACH - 1, None)
