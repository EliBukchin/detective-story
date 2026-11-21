import io
from typing import Callable, Dict, List, Literal, Optional, Tuple, cast
import wave

from pydantic import BaseModel
import sounddevice  # pyright: ignore[reportMissingTypeStubs]
import soundfile  # pyright: ignore[reportMissingTypeStubs]
import threading

import numpy as np
import queue
from _cffi_backend import FFI

from scipy.signal import (  # pyright: ignore[reportMissingTypeStubs]
    resample_poly,  # pyright: ignore[reportUnknownVariableType]
)

from game.settings import Settings
from game.tts import TTS

RECORD_SAMPLE_RATE = 16000  # 44100


class AudioDevice(BaseModel):
    host_api_index: int
    name: str
    input_channels: int
    output_channels: int
    native_sample_rate: int


class AudioAPI(BaseModel):
    name: str
    devices: Dict[int, AudioDevice]
    default_input: int
    default_output: int


class AudioLane:
    def __init__(
        self,
        type: Literal["music", "sfx", "speach"],
        data: np.ndarray,
        channels: int,
        volume: float = 1.0,
        keep_open: bool = False,
    ) -> None:
        if len(data.shape) < 2:
            data = data[:, np.newaxis]
        self.type: Literal["music", "sfx", "speach"] = type
        self.buffer: np.ndarray = data
        self.pos: int = 0
        self.volume = volume
        self.channels = channels
        self.keep_open = keep_open
        self.valid = True

    def play(self, frames: int, general_volume: float) -> Tuple[np.ndarray, bool]:
        to_copy = min(frames, self.buffer.shape[0] - self.pos)

        result = self.buffer[self.pos : self.pos + to_copy, :]
        np.zeros((frames, self.channels), dtype=np.float32)
        done = to_copy < frames
        if done:
            result = np.pad(result, ((0, frames - to_copy), (0, 0)), mode="constant")

        self.pos += to_copy

        return result * self.volume * general_volume, done and not self.keep_open

    def append(self, data: np.ndarray):
        self.buffer = np.append(self.buffer, data, axis=0)[self.pos : -1, :]
        self.pos = 0

    def finish(self):
        self.keep_open = False

    def destroy(self):
        self.finish()
        self.valid = False


class Mixer:
    def __init__(
        self,
        settings: Settings,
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
        self.input_chunks: queue.Queue[np.ndarray] = queue.Queue()

        self._preloaded["new_msg"] = self._resample(
            *soundfile.read("data/audio/new_msg.wav"), target_sample_rate, 0.3
        )
        self._preloaded["type"] = self._resample(
            *soundfile.read("data/audio/type.wav"), target_sample_rate, 0.3
        )
        self._preloaded["theme"] = self._resample(
            *soundfile.read("data/audio/theme.mp3"), target_sample_rate, 0.3
        )

        self._lanes: List[AudioLane] = []
        self.tts = TTS()

        self.output_stream: sounddevice.OutputStream | None = None
        self.input_stream: sounddevice.InputStream | None = None

        self.reset(settings)

    @staticmethod
    def get_default_input_device() -> int:
        return sounddevice.default.device[0]

    @staticmethod
    def get_default_output_device() -> int:
        return sounddevice.default.device[1]

    @staticmethod
    def get_devices() -> Dict[int, AudioAPI]:
        devices: Dict[int, AudioDevice] = {}
        for idx, dev in enumerate(
            sounddevice.query_devices()  # pyright: ignore[reportUnknownMemberType]
        ):
            devices[idx] = AudioDevice(
                host_api_index=dev["hostapi"],
                name=dev["name"],
                input_channels=dev["max_input_channels"],
                output_channels=dev["max_output_channels"],
                native_sample_rate=dev["default_samplerate"],
            )

        result: Dict[int, AudioAPI] = {}

        for idx, api in enumerate(
            sounddevice.query_hostapis()  # pyright: ignore[reportUnknownMemberType]
        ):
            result[idx] = AudioAPI(
                name=api["name"],
                default_input=api["default_input_device"],
                default_output=api["default_output_device"],
                devices={k: devices[k] for k in devices if k in api["devices"]},
            )

        return result

    def reset(self, settings: Settings):
        self.input_chunks.queue.clear()
        if self.output_stream and self.output_stream.active:
            self.output_stream.stop()
        self.output_stream = None
        self.input_stream = None
        if settings.audio_output_device >= 0:
            self.output_stream = sounddevice.OutputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                blocksize=self.block_size,
                callback=self._mixer_callback,
                device=settings.audio_output_device,
                dtype="float32",
            )
        if settings.audio_input_device >= 0:
            self.input_stream = sounddevice.InputStream(
                samplerate=RECORD_SAMPLE_RATE,
                channels=1,
                dtype="float32",
                callback=self._record_callback,
                device=settings.audio_input_device,
            )

        self.settings = settings
        if self.output_stream:
            self.output_stream.start()

    def stop(self):
        for l in self._lanes:
            l.destroy()
        if self.output_stream and self.output_stream.active:
            self.output_stream.stop()

    def close(self):
        if self.output_stream:
            self.output_stream.close()

    def play(
        self, type: Literal["music", "sfx", "speach"], name: str, volume: float = 1.0
    ) -> Optional[AudioLane]:
        if name in self._preloaded:
            lane = AudioLane(
                type,
                self._preloaded[name],
                volume=volume,
                channels=self.channels,
            )
            self._lanes.append(lane)
            return lane
        return None

    def speak(
        self,
        text: str,
        speaker: int,
        volume: float = 1.0,
    ) -> Optional[AudioLane]:
        lane = AudioLane(
            "speach",
            np.zeros((0, self.channels)),
            volume=volume,
            channels=self.channels,
            keep_open=True,
        )
        self._lanes.append(lane)
        my_thread = threading.Thread(
            target=self.generate_speach,
            args=(self.tts, text, speaker, self.sample_rate, lane),
        )
        my_thread.start()
        return lane

    def _record_callback(
        self,
        indata: np.ndarray,
        frames: int,
        time: FFI.CData,
        status: sounddevice.CallbackFlags,
    ) -> None:
        if status and self.message_callback:
            self.message_callback(str(status))
        self.input_chunks.put(indata.copy() * self.settings.audio_input_level)

    def start_recording(self) -> bool:
        if not self.input_stream:
            return False

        if self.input_stream.active:
            return False

        self.input_stream.start()
        return True

    def stop_recording(self) -> Optional[bytes]:
        if self.input_stream and self.input_stream.active:
            self.input_stream.stop()
            audio = np.concatenate(list(self.input_chunks.queue), axis=0)
            self.input_chunks.queue.clear()
            if audio.ndim > 1:
                if audio.shape[0] < audio.shape[1]:
                    audio = audio.mean(axis=0)
                else:
                    audio = audio.mean(axis=1)

            audio = np.clip(audio, -1.0, 1.0)
            audio = (audio * 32767).astype(np.int16)

            wav_buffer = io.BytesIO()
            with wave.open(wav_buffer, "wb") as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2)  # 2 bytes = 16-bit
                wav_file.setframerate(RECORD_SAMPLE_RATE)  # 16kHz
                wav_file.writeframes(audio.tobytes())

            return wav_buffer.getvalue()

    def is_recording(self) -> bool:
        return self.input_stream is not None and self.input_stream.active

    @staticmethod
    def generate_speach(
        tts: TTS,
        text: str,
        speaker: int,
        sample_rate: int,
        lane: AudioLane,
    ):
        for chunk in tts.generate(text, speaker):
            if not lane.valid:
                break
            lane.append(
                Mixer._resample(
                    chunk.audio_float_array[:, np.newaxis],
                    chunk.sample_rate,
                    sample_rate,
                )
            )
        lane.finish()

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
            if not l.valid:
                continue
            vol = self.settings.audio_sfx_output_level
            if l.type == "music":
                vol = self.settings.audio_music_output_level
            elif l.type == "speach":
                vol = self.settings.audio_speach_output_level
            if vol > 0:
                data, done = l.play(frames, vol)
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
