from functools import lru_cache
from pathlib import Path

from django.conf import settings

from challenges.adapters.audio import probe_audio
from challenges.domain.challengePackage import AudioValidationError
from play.useCases.ports import AudioDuration


@lru_cache(maxsize=256)
def _duration(path: Path, modified_ns: int, size: int) -> float:
    try:
        return probe_audio(path).duration
    except AudioValidationError as exc:
        raise ValueError("Opening audio could not be measured.") from exc


class FfprobeAudioDuration(AudioDuration):
    def seconds(self, audio_file: str) -> float:
        media_root = Path(settings.MEDIA_ROOT).resolve()
        path = (media_root / audio_file).resolve()
        if not path.is_relative_to(media_root):
            raise ValueError("Audio must be inside the media directory.")
        metadata = path.stat()
        return _duration(path, metadata.st_mtime_ns, metadata.st_size)
