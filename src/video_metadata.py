import struct
from pathlib import Path
from typing import Iterator


def _iter_boxes(
    data: bytes,
    start: int,
    end: int,
) -> Iterator[tuple[bytes, int, int]]:
    offset = start

    while offset + 8 <= end:
        size = struct.unpack_from(">I", data, offset)[0]
        box_type = data[offset + 4 : offset + 8]
        header_size = 8

        if size == 1:
            if offset + 16 > end:
                raise ValueError("Invalid extended MP4 box header.")
            size = struct.unpack_from(">Q", data, offset + 8)[0]
            header_size = 16
        elif size == 0:
            size = end - offset

        if size < header_size or offset + size > end:
            raise ValueError("Invalid MP4 box size.")

        box_end = offset + size
        yield box_type, offset + header_size, box_end
        offset = box_end

    if offset != end:
        raise ValueError("Invalid MP4 box structure.")


def _read_media_duration(
    data: bytes,
    payload_start: int,
    box_end: int,
) -> tuple[int, int]:
    if payload_start + 4 > box_end:
        raise ValueError("Invalid MP4 duration box.")

    version = data[payload_start]
    if version == 0:
        timescale_offset = payload_start + 12
        duration_offset = payload_start + 16
        duration_format = ">I"
        unknown_duration = 0xFFFFFFFF
    elif version == 1:
        timescale_offset = payload_start + 20
        duration_offset = payload_start + 24
        duration_format = ">Q"
        unknown_duration = 0xFFFFFFFFFFFFFFFF
    else:
        raise ValueError(f"Unsupported MP4 duration version: {version}")

    duration_size = struct.calcsize(duration_format)
    if duration_offset + duration_size > box_end:
        raise ValueError("Truncated MP4 duration box.")

    timescale = struct.unpack_from(">I", data, timescale_offset)[0]
    duration = struct.unpack_from(duration_format, data, duration_offset)[0]

    if not timescale or duration in (0, unknown_duration):
        return timescale, 0

    return timescale, duration


def _read_fragment_duration(
    data: bytes,
    payload_start: int,
    box_end: int,
) -> int:
    if payload_start + 4 > box_end:
        raise ValueError("Invalid MP4 fragment duration box.")

    version = data[payload_start]
    duration_format = ">I" if version == 0 else ">Q" if version == 1 else None
    if duration_format is None:
        raise ValueError(f"Unsupported MP4 fragment duration version: {version}")

    duration_offset = payload_start + 4
    duration_size = struct.calcsize(duration_format)
    if duration_offset + duration_size > box_end:
        raise ValueError("Truncated MP4 fragment duration box.")

    duration = struct.unpack_from(duration_format, data, duration_offset)[0]
    unknown_duration = (
        0xFFFFFFFF if version == 0 else 0xFFFFFFFFFFFFFFFF
    )
    return 0 if duration in (0, unknown_duration) else duration


def get_video_duration(video_path: str | Path) -> float:
    """Read MP4 duration, falling back to track or fragment metadata."""

    data = Path(video_path).read_bytes()
    movie_timescale = 0
    movie_duration = 0
    fragment_duration = 0
    track_durations: list[float] = []
    found_movie_box = False

    for box_type, payload_start, box_end in _iter_boxes(data, 0, len(data)):
        if box_type != b"moov":
            continue

        found_movie_box = True
        for child_type, child_start, child_end in _iter_boxes(
            data,
            payload_start,
            box_end,
        ):
            if child_type == b"mvhd":
                movie_timescale, movie_duration = _read_media_duration(
                    data,
                    child_start,
                    child_end,
                )
            elif child_type == b"mvex":
                for extension_type, extension_start, extension_end in _iter_boxes(
                    data,
                    child_start,
                    child_end,
                ):
                    if extension_type == b"mehd":
                        fragment_duration = _read_fragment_duration(
                            data,
                            extension_start,
                            extension_end,
                        )
            elif child_type == b"trak":
                for track_type, track_start, track_end in _iter_boxes(
                    data,
                    child_start,
                    child_end,
                ):
                    if track_type != b"mdia":
                        continue
                    for media_type, media_start, media_end in _iter_boxes(
                        data,
                        track_start,
                        track_end,
                    ):
                        if media_type == b"mdhd":
                            timescale, duration = _read_media_duration(
                                data,
                                media_start,
                                media_end,
                            )
                            if timescale and duration:
                                track_durations.append(duration / timescale)

    if not found_movie_box:
        raise ValueError("Could not find the MP4 movie box.")

    if movie_timescale and movie_duration:
        return movie_duration / movie_timescale

    if movie_timescale and fragment_duration:
        return fragment_duration / movie_timescale

    if track_durations:
        return max(track_durations)

    raise ValueError("MP4 metadata does not contain a measurable duration.")
