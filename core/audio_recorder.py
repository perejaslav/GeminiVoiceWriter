"""Modern audio recorder with backwards-compatible API for GeminiVoiceWriter."""
import os
import tempfile
import threading
import time
from typing import Callable, Optional

import numpy as np
import sounddevice as sd
import soundfile as sf

from utils.logger import get_logger

log = get_logger()


class AudioRecorder:
    """Non-blocking recorder using sounddevice with legacy-compatible methods."""

    def __init__(
        self,
        output_filename: Optional[str] = None,
        on_chunk_callback: Optional[Callable[[bytes], None]] = None,
        use_flac: bool = True,
        sample_rate: int = 16000,
        channels: int = 1,
        dtype: str = "int16",
        output_dir: Optional[str] = None,
    ):
        self.sample_rate = sample_rate
        self.channels = channels
        self.dtype = dtype
        self.use_flac = use_flac
        self.on_chunk_callback = on_chunk_callback
        self.output_dir = output_dir or tempfile.gettempdir()
        self.output_filename = output_filename

        self.is_recording = False
        self._frames: list[np.ndarray] = []
        self._stream: Optional[sd.InputStream] = None
        self._device_id: Optional[int] = None
        self._lock = threading.Lock()

        self.on_recording_started: Optional[Callable[[], None]] = None
        self.on_recording_stopped: Optional[Callable[[str, float], None]] = None
        self.on_error: Optional[Callable[[str], None]] = None

    @property
    def _sample_width(self) -> int:
        return np.dtype(self.dtype).itemsize

    def get_devices(self) -> list[dict]:
        devices = []
        try:
            device_list = sd.query_devices()
            default_input = sd.query_devices(kind="input")
            for i, device in enumerate(device_list):
                if device["max_input_channels"] > 0:
                    devices.append(
                        {
                            "id": i,
                            "name": device["name"],
                            "channels": device["max_input_channels"],
                            "default": device == default_input,
                        }
                    )
        except Exception as e:
            if self.on_error:
                self.on_error(f"Failed to enumerate devices: {e}")
        return devices

    def set_device(self, device_id: Optional[int]) -> None:
        self._device_id = device_id

    def start(self) -> bool:
        return self.start_recording()

    def start_recording(self) -> bool:
        if self.is_recording:
            return False

        with self._lock:
            self._frames = []
            self.is_recording = True

        try:
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=self.dtype,
                device=self._device_id,
                callback=self._audio_callback,
            )
            self._stream.start()
            if self.on_recording_started:
                self.on_recording_started()
            return True
        except Exception as e:
            self.is_recording = False
            if self.on_error:
                self.on_error(f"Failed to start recording: {e}")
            if self._device_id is not None:
                self._device_id = None
                return self.start_recording()
            return False

    def stop(self) -> tuple[Optional[str], float]:
        return self.stop_recording()

    def stop_recording(self) -> tuple[Optional[str], float]:
        if not self.is_recording:
            return None, 0.0

        with self._lock:
            self.is_recording = False

        try:
            if self._stream:
                self._stream.stop()
                self._stream.close()
                self._stream = None
        except Exception as e:
            if self.on_error:
                self.on_error(f"Error stopping stream: {e}")

        filepath, duration = self._save_to_file()
        if self.on_recording_stopped and filepath:
            self.on_recording_stopped(filepath, duration)
        return filepath, duration

    def _audio_callback(self, indata: np.ndarray, frames: int, time_info, status):
        if status and self.on_error:
            self.on_error(f"Audio callback status: {status}")

        if not self.is_recording:
            return

        chunk = indata.copy()
        with self._lock:
            self._frames.append(chunk)

        if self.on_chunk_callback:
            try:
                self.on_chunk_callback(chunk.tobytes())
            except Exception as e:
                if self.on_error:
                    self.on_error(f"Chunk callback error: {e}")

    def _build_output_filename(self) -> str:
        if self.output_filename:
            return self.output_filename

        ext = ".flac" if self.use_flac else ".wav"
        return os.path.join(self.output_dir, f"GeminiVoiceWriter_audio_{int(time.time() * 1000)}{ext}")

    def _save_to_file(self) -> tuple[Optional[str], float]:
        with self._lock:
            frames = list(self._frames)

        if not frames:
            return None, 0.0

        try:
            audio_data = np.concatenate(frames, axis=0)
            filepath = self._build_output_filename()
            duration = len(audio_data) / float(self.sample_rate)

            if self.use_flac:
                sf.write(filepath, audio_data, self.sample_rate, format="FLAC")
            else:
                sf.write(filepath, audio_data, self.sample_rate, format="WAV")

            return os.path.abspath(filepath), duration
        except Exception as e:
            if self.on_error:
                self.on_error(f"Failed to save recording: {e}")
            return None, 0.0

    def get_frames(self) -> list[bytes]:
        with self._lock:
            return [frame.tobytes() for frame in self._frames]

    def get_audio_params(self) -> dict:
        return {
            "channels": self.channels,
            "sample_width": self._sample_width,
            "sample_rate": self.sample_rate,
            "chunk_size": 0,
        }

    def __del__(self):
        try:
            if self.is_recording:
                self.stop_recording()
        except Exception as e:
            log.debug(f"Error stopping recording in destructor: {e}")
