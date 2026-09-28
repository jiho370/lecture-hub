"""WASAPI capture devices, without opening a recording stream."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class DeviceError(RuntimeError):
    """The requested WASAPI device or backend is unavailable."""


@dataclass(frozen=True, slots=True)
class Device:
    index: int
    name: str
    sample_rate: int
    channels: int
    is_loopback: bool
    is_default: bool


def _load_pyaudio() -> Any:
    try:
        import pyaudiowpatch
    except ImportError as exc:
        raise DeviceError(
            "WASAPI capture requires Windows and PyAudioWPatch. "
            'Install with .venv\\Scripts\\python.exe -m pip install -e ".[dev,recorder]".'
        ) from exc
    return pyaudiowpatch


def _validate_mode(mode: str | None) -> None:
    if mode not in (None, "mic", "loopback"):
        raise ValueError("mode must be 'mic' or 'loopback'")


def _enumerate_devices(audio: Any, backend: Any, mode: str | None = None) -> list[Device]:
    """Use one PortAudio snapshot so indices and defaults agree."""
    _validate_mode(mode)
    try:
        host = audio.get_host_api_info_by_type(backend.paWASAPI)
    except OSError as exc:
        raise DeviceError("The WASAPI audio host is unavailable.") from exc
    default_input = int(host.get("defaultInputDevice", -1))
    default_loopback = -1
    if int(host.get("defaultOutputDevice", -1)) >= 0:
        try:
            default_loopback = int(audio.get_default_wasapi_loopback()["index"])
        except (OSError, LookupError):
            # Microphone listing must still work when no output endpoint exists.
            pass
    result = []
    for index in range(audio.get_device_count()):
        info = audio.get_device_info_by_index(index)
        if info["hostApi"] != host["index"] or int(info["maxInputChannels"]) <= 0:
            continue
        loopback = bool(info.get("isLoopbackDevice", False))
        if mode is not None and loopback != (mode == "loopback"):
            continue
        result.append(
            Device(
                index=int(info["index"]),
                name=str(info["name"]),
                sample_rate=int(info["defaultSampleRate"]),
                channels=int(info["maxInputChannels"]),
                is_loopback=loopback,
                is_default=int(info["index"]) == (default_loopback if loopback else default_input),
            )
        )
    return result


def list_devices(mode: str | None = None) -> list[Device]:
    """List WASAPI microphones and loopbacks, marking the default for each mode.

    Loopback IDs are virtual *input* IDs, rather than the corresponding speaker
    output IDs. Every available loopback is listed, including the default output.
    """
    _validate_mode(mode)
    backend = _load_pyaudio()
    audio = backend.PyAudio()
    try:
        return _enumerate_devices(audio, backend, mode)
    finally:
        audio.terminate()


def _choose_device(devices: list[Device], mode: str, device_id: int | None) -> Device:
    _validate_mode(mode)
    if mode is None:
        raise ValueError("mode must be 'mic' or 'loopback'")
    if device_id is not None:
        for device in devices:
            if device.index == device_id and device.is_loopback == (mode == "loopback"):
                return device
        raise DeviceError(f"Device {device_id} is not an available WASAPI {mode} input.")
    for device in devices:
        if device.is_default and device.is_loopback == (mode == "loopback"):
            return device
    raise DeviceError(f"No default WASAPI {mode} input. List devices and select one with --device ID.")


def select_device(mode: str, device_id: int | None = None) -> Device:
    """Select an explicit input ID or the WASAPI default; never guess a default."""
    _validate_mode(mode)
    if mode is None:
        raise ValueError("mode must be 'mic' or 'loopback'")
    return _choose_device(list_devices(mode), mode, device_id)
