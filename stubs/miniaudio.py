"""Stand-in for the miniaudio library, used only when the real one is not installed.

pyatv needs miniaudio only to stream audio files to an Apple TV (AirPlay). This plugin never
streams audio, and the real library has to be compiled on the eisy, which fails on systems that
lack the C development files. Every name pyatv reads when it loads is defined here; anything that
would actually decode or stream audio raises an error."""
import enum


class SeekOrigin(enum.Enum):
    START = 0
    CURRENT = 1


class SampleFormat(enum.Enum):
    UNKNOWN = 0
    UNSIGNED8 = 1
    SIGNED16 = 2
    SIGNED24 = 3
    SIGNED32 = 4
    FLOAT32 = 5


class DecodeError(Exception):
    pass


class MiniaudioError(Exception):
    pass


class StreamableSource:
    def read(self, num_bytes):
        raise MiniaudioError("audio streaming is not available: miniaudio is not installed")

    def seek(self, offset, origin):
        raise MiniaudioError("audio streaming is not available: miniaudio is not installed")


class WavFileReadStream:
    def __init__(self, *args, **kwargs):
        raise MiniaudioError("audio streaming is not available: miniaudio is not installed")


class DecodedSoundFile:
    def __init__(self, *args, **kwargs):
        raise MiniaudioError("audio decoding is not available: miniaudio is not installed")


def _unavailable(*args, **kwargs):
    raise MiniaudioError("audio streaming is not available: miniaudio is not installed")


stream_any = decode_file = get_file_info = stream_file = decode = _unavailable
