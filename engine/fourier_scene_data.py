"""Mathematical paths and fixed portrait framing shared by EP050 renderers."""
import numpy as np

from engine.fourier import reconstruct
from engine.fourier_story import DURATION, chain_at, residual_vectors, state


def scene_data(z, center, k, c, terms, width, height, fps):
    """Fit the complete per-frame circle envelopes, original, traces and error bars."""
    ts = np.linspace(0, 1, len(z) + 1)
    curves = {m: reconstruct(ts, center, k, c, m) for m in terms}
    errors = residual_vectors(z, curves[64][:-1])
    xmin = xmax = center.real
    ymin = ymax = center.imag
    for f in range(DURATION * fps):
        j, shot, u = state(f, fps)
        if j >= 5:
            continue
        m = shot[2]
        chain = chain_at(center, k, c, m, u)
        radius = np.abs(c[:m])
        cx, cy = chain[:-1].real, chain[:-1].imag
        xmin, xmax = min(xmin, (cx-radius).min()), max(xmax, (cx+radius).max())
        ymin, ymax = min(ymin, (cy-radius).min()), max(ymax, (cy+radius).max())
    for path in (z, errors.ravel(), *curves.values()):
        xmin, xmax = min(xmin, path.real.min()), max(xmax, path.real.max())
        ymin, ymax = min(ymin, path.imag.min()), max(ymax, path.imag.max())
    mid = np.array([(xmin+xmax)/2, (ymin+ymax)/2])
    half_height = max((xmax-xmin+.17)/(2*(width/height)*.66), (ymax-ymin+.17)/(2*.34))
    return curves, errors, mid, float(half_height)
