"""Text size tokens and pixel heights."""

SIZE_SMALL = 1
SIZE_MEDIUM = 2
SIZE_LARGE = 3
SIZE_XL = 4

_TEXT_PX = (8, 16, 24, 32)


def clamp_size(size):
    if size < SIZE_SMALL:
        return SIZE_SMALL
    if size > SIZE_XL:
        return SIZE_XL
    return size


def text_px(size=SIZE_SMALL):
    return _TEXT_PX[clamp_size(size) - 1]
