"""Formula-only cues on the shared EP021 shot boundaries."""
from engine.lorenz_timeline import SHOTS


FORMULA_FADE_SECONDS = .4


def formula_fade_index(frame, fps, shot):
    """Return the frame within a real formula change, or None for a stable layer."""
    if not 0 <= shot < len(SHOTS) or fps not in (30,60):
        raise ValueError('invalid formula cue')
    start,end,*_ = SHOTS[shot]
    if not start*fps <= frame < end*fps:
        raise ValueError('formula cue does not match the global frame')
    if shot == 0 or SHOTS[shot][4] == SHOTS[shot-1][4]:
        return None
    step = frame - start*fps
    return step if step < round(FORMULA_FADE_SECONDS*fps) else None
