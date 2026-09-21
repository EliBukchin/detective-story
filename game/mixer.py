from typing import Callable, Dict, List, Optional, Tuple, cast

import sounddevice  # pyright: ignore[reportMissingTypeStubs]
import soundfile  # pyright: ignore[reportMissingTypeStubs]
import threading

import numpy as np
from _cffi_backend import FFI
from piper import PiperVoice, SynthesisConfig
from scipy.signal import (  # pyright: ignore[reportMissingTypeStubs]
    resample_poly,  # pyright: ignore[reportUnknownVariableType]
)


class AudioLane:
    def __init__(
        self,
        data: np.ndarray,
        channels: int,
        volume: float = 1.0,
        streaming: bool = False,
    ) -> None:
        self.buffer: np.ndarray = data
        self.pos: int = 0
        self.volume = volume
        self.channels = channels
        self.streaming = streaming

    def play(self, frames: int) -> Tuple[np.ndarray, bool]:
        to_copy = min(frames, self.buffer.shape[0] - self.pos)

        result = self.buffer[self.pos : self.pos + to_copy, :]
        np.zeros((frames, self.channels), dtype=np.float32)
        done = to_copy < frames
        if done:
            result = np.pad(result, ((0, frames - to_copy), (0, 0)), mode="constant")

        self.pos += to_copy

        return result * self.volume, done and not self.streaming

    def append(self, data: np.ndarray):
        self.buffer = np.append(self.buffer, data, axis=0)[self.pos : -1, :]
        self.pos = 0

    def destroy(self):
        self.streaming = False


class Mixer:
    def __init__(
        self,
        target_sample_rate: int = 44100,
        channels: int = 1,
        block_size: int = 512,
        message_callback: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.sample_rate = target_sample_rate
        self.channels = channels
        self.block_size = block_size
        self._preloaded: Dict[str, np.ndarray] = {}
        self.message_callback = message_callback
        self.threads: List[threading.Thread] = []
        self.running = False

        self._preloaded["new_msg"] = self._resample(
            *soundfile.read("data/audio/new_msg.wav"), target_sample_rate, 0.3
        )
        self._preloaded["type"] = self._resample(
            *soundfile.read("data/audio/type.wav"), target_sample_rate, 0.3
        )
        self._preloaded["theme"] = self._resample(
            *soundfile.read("data/audio/theme.mp3"), target_sample_rate, 0.3
        )

        self.voice = PiperVoice.load(
            "data/tts/en_US-libritts-high.onnx",
            config_path="data/tts/en_US-libritts-high.onnx.json",
            include_alignments=True,
        )

        self._lanes: List[AudioLane] = []

        self.stream = sounddevice.OutputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            blocksize=self.block_size,
            callback=self._mixer_callback,
            dtype="float32",
        )

    def start(self):
        self.stream.start()
        self.running = True

    def stop(self):
        self.running = False
        for th in self.threads:
            th.join()
        self.stream.stop()

    def close(self):
        self.stream.close()

    def _is_closed(self) -> bool:
        return not self.running

    def play(self, name: str, volume: float = 1.0) -> Optional[AudioLane]:
        if name in self._preloaded:
            lane = AudioLane(
                self._preloaded[name], volume=volume, channels=self.channels
            )
            self._lanes.append(lane)
            return lane
        return None

    def speak(self, text: str, volume: float = 1.0) -> Optional[AudioLane]:
        lane = AudioLane(
            np.zeros((0, self.channels)),
            volume=volume,
            channels=self.channels,
            streaming=True,
        )
        self._lanes.append(lane)
        my_thread = threading.Thread(
            target=self.generate_speach,
            args=(self.voice, text, self.sample_rate, lane, self._is_closed),
        )
        my_thread.start()
        return lane

    @staticmethod
    def generate_speach(
        voice: PiperVoice,
        text: str,
        sample_rate: int,
        lane: AudioLane,
        is_canceled: Optional[Callable[[], bool]],
    ):
        syn_config = SynthesisConfig(
            noise_scale=0.3,
            noise_w_scale=0.2,
            normalize_audio=True,
            speaker_id=57,
        )
        for chunk in voice.synthesize(text, syn_config, include_alignments=True):
            if is_canceled and is_canceled():
                break
            lane.append(
                Mixer._resample(
                    chunk.audio_float_array[:, np.newaxis],
                    chunk.sample_rate,
                    sample_rate,
                )
            )
        lane.destroy()

    def _mixer_callback(
        self,
        outdata: np.ndarray,
        frames: int,
        time: FFI.CData,
        status: sounddevice.CallbackFlags,
    ) -> None:
        if status and self.message_callback:
            self.message_callback(str(status))

        mixed = np.zeros((frames, self.channels), dtype=np.float32)
        next_lanes: List[AudioLane] = []
        for l in self._lanes:
            data, done = l.play(frames)
            mixed += data[:, : self.channels]
            if not done:
                next_lanes.append(l)
        self._lanes = next_lanes

        outdata[:] = np.clip(mixed, -1.0, 1.0)

    @staticmethod
    def _resample(
        data: np.ndarray,
        native_sample_rate: int,
        target_sample_rate: int,
        normalize: Optional[float] = None,
    ) -> np.ndarray:
        if native_sample_rate != target_sample_rate:
            gcd = np.gcd(native_sample_rate, target_sample_rate)
            up = target_sample_rate // gcd
            down = native_sample_rate // gcd
            r_data = resample_poly(  # pyright: ignore[reportUnknownVariableType]
                data, up, down, axis=0
            )
            data = cast(np.ndarray, r_data)
            if len(data.shape) == 1:
                data = data[:, np.newaxis]
            data = data.astype(np.float32)

        if normalize:
            a = np.average(np.abs(data))
            data = data * (normalize / a)

        return data
