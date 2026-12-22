"""Visual beat guide; the STM32 remains the source of scoring timestamps."""

PATTERNS = {
    0: ('Offbeat：每兩次節拍聲的中間拍手', ((0.0, '拍', False), (0.5, '&', True))),
    1: ('Triplet：每拍的第 2、3 等分拍手', ((0.0, '拍', False), (1/3, '2', True), (2/3, '3', True))),
    2: ('Horse 1–4：第一、第四個十六分音符拍手', ((0.0, '1', True), (0.75, '4', True))),
    3: ('Horse 1–2：第一、第二個十六分音符拍手', ((0.0, '1', True), (0.25, '2', True))),
}


def phase(now, last_beat, bpm, running):
    """Interpolate for at most one beat; return None when no recent beat arrived."""
    if not running or last_beat is None or not 40 <= bpm <= 240:
        return None
    elapsed = now - last_beat
    duration = 60 / bpm
    if elapsed < 0 or elapsed > 1.5 * duration:
        return None
    return min(1.0, elapsed / duration)
