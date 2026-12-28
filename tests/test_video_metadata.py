import struct
import tempfile
import unittest
from pathlib import Path

from src.video_metadata import get_video_duration


def mp4_box(box_type: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", len(payload) + 8, box_type) + payload


def duration_box(
    box_type: bytes,
    timescale: int,
    duration: int,
    version: int = 0,
) -> bytes:
    if version == 0:
        payload = (
            bytes([version, 0, 0, 0])
            + struct.pack(">II", 0, 0)
            + struct.pack(">II", timescale, duration)
        )
    else:
        payload = (
            bytes([version, 0, 0, 0])
            + struct.pack(">QQ", 0, 0)
            + struct.pack(">IQ", timescale, duration)
        )
    return mp4_box(box_type, payload)


class VideoMetadataTests(unittest.TestCase):
    def test_reads_movie_header_duration(self):
        data = mp4_box(b"moov", duration_box(b"mvhd", 1000, 12345))

        with tempfile.TemporaryDirectory() as directory:
            video_path = Path(directory) / "movie.mp4"
            video_path.write_bytes(data)

            self.assertEqual(get_video_duration(video_path), 12.345)

    def test_reads_version_one_movie_header_duration(self):
        data = mp4_box(
            b"moov",
            duration_box(b"mvhd", 1000, 12345, version=1),
        )

        with tempfile.TemporaryDirectory() as directory:
            video_path = Path(directory) / "movie-v1.mp4"
            video_path.write_bytes(data)

            self.assertEqual(get_video_duration(video_path), 12.345)

    def test_falls_back_to_track_duration_when_movie_duration_is_zero(self):
        track = mp4_box(
            b"trak",
            mp4_box(b"mdia", duration_box(b"mdhd", 900, 27000)),
        )
        movie = mp4_box(
            b"moov",
            duration_box(b"mvhd", 1000, 0) + track,
        )

        with tempfile.TemporaryDirectory() as directory:
            video_path = Path(directory) / "fragmented.mp4"
            video_path.write_bytes(movie)

            self.assertEqual(get_video_duration(video_path), 30.0)

    def test_rejects_mp4_without_measurable_duration(self):
        data = mp4_box(b"moov", duration_box(b"mvhd", 1000, 0))

        with tempfile.TemporaryDirectory() as directory:
            video_path = Path(directory) / "unknown-duration.mp4"
            video_path.write_bytes(data)

            with self.assertRaisesRegex(ValueError, "measurable duration"):
                get_video_duration(video_path)


if __name__ == "__main__":
    unittest.main()
