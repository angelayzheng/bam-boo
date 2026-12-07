"""Compatibility alias for :mod:`challenges.adapters.audio`."""

import sys

from challenges.adapters import audio as _audio

sys.modules[__name__] = _audio
