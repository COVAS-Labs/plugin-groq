import importlib
import io
import json
import os
import sys
import wave
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import pytest

PLUGIN_DIR = Path(__file__).resolve().parents[1]
COVAS_SRC = os.environ.get("COVAS_SRC")
if not COVAS_SRC:
    pytest.skip("Set COVAS_SRC to the COVAS:NEXT src folder", allow_module_level=True)
for path in (COVAS_SRC, str(PLUGIN_DIR.parent)):
    if path not in sys.path:
        sys.path.insert(0, path)

from lib.Models import LLMError, OpenAISTTModel  # noqa: E402
from lib.PluginBase import PluginManifest  # noqa: E402

# The host imports plugins as "<folder>.<module>", so do the same here.
groq = importlib.import_module(f"{PLUGIN_DIR.name}.cn-plugin-groq")
helpers = importlib.import_module(f"{PLUGIN_DIR.name}.groq_helpers")


def make_plugin() -> Any:
    manifest = PluginManifest(json.dumps(json.loads((PLUGIN_DIR / "manifest.json").read_text())))
    return groq.GroqPlugin(manifest)


def wav_bytes(samples: Any, rate: int, channels: int = 1) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(np.asarray(samples, dtype="<i2").tobytes())
    return buffer.getvalue()


def test_providers_cover_llm_roles_stt_and_tts() -> None:
    providers = {p["id"]: p["slots"] for p in make_plugin().model_providers or []}
    assert providers == {"llm": ["llm"], "agent-llm": ["agent_llm"], "stt": ["stt"], "tts": ["tts"]}
    with pytest.raises(ValueError):
        make_plugin().create_model("vlm", {})


def test_stt_uses_fixed_endpoint_and_whisper_settings() -> None:
    model = make_plugin().create_model("stt", {"api_key": "groq-secret", "stt_language": "fr"})
    assert isinstance(model, OpenAISTTModel)
    assert str(model.client.base_url).rstrip("/") == groq.GROQ_API_URL
    assert model.model_name == groq.GROQ_STT_MODEL
    assert model.language == "fr"


def test_llm_roles_use_independent_models_and_tool_toggle() -> None:
    plugin = make_plugin()
    main = plugin.create_model("llm", {"api_key": "groq-secret"})
    agent = plugin.create_model("agent-llm", {
        "agent_llm_model": "openai/gpt-oss-20b", "agent_llm_reasoning_effort": "low",
        "agent_llm_tools_enabled": False,
    })
    assert isinstance(main, helpers.ToolToggleOpenAILLMModel)
    assert str(main.client.base_url).rstrip("/") == groq.GROQ_API_URL
    assert main.model_name == groq.GROQ_LLM_MODEL and main.tools_enabled
    assert agent.model_name == "openai/gpt-oss-20b"
    assert agent.reasoning_effort == "low" and not agent.tools_enabled


def test_tts_text_split_respects_request_limit() -> None:
    text = "Première phrase courte. " + "mot " * 80 + "x" * 450
    chunks = groq.split_tts_text(text)
    assert chunks[0] == "Première phrase courte."
    assert all(0 < len(chunk) <= 200 for chunk in chunks)
    assert "".join(chunks).replace(" ", "") == text.replace(" ", "")


def test_wav_conversion_downmixes_and_resamples_to_playback_format() -> None:
    stereo = np.array([[1000, 3000]] * 480, dtype="<i2").reshape(-1)
    pcm = np.frombuffer(groq.wav_to_pcm16(wav_bytes(stereo, 48000, channels=2)), dtype="<i2")
    assert len(pcm) == 240
    assert np.all(np.abs(pcm - 2000) <= 1)
    with pytest.raises(LLMError):
        groq.wav_to_pcm16(b"not a wav")


def test_tts_requests_each_chunk_and_maps_voice_to_model() -> None:
    requests: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content))
        assert request.headers["Authorization"] == "Bearer groq-secret"
        return httpx.Response(200, content=wav_bytes([100] * 10, 24000))

    model = make_plugin().create_model("tts", {"api_key": "groq-secret"})
    assert isinstance(model, groq.GroqTTSModel)
    model.client = httpx.Client(base_url=f"{groq.GROQ_API_URL}/", headers=model.client.headers,
                                transport=httpx.MockTransport(handler))
    audio = b"".join(model.synthesize("a " * 150, "fahad"))

    assert len(audio) == 2 * 10 * 2
    assert [request["voice"] for request in requests] == ["troy", "troy"]

    model.client = httpx.Client(base_url=f"{groq.GROQ_API_URL}/", transport=httpx.MockTransport(
        lambda request: httpx.Response(400, json={"error": {"message": "requires terms acceptance"}})))
    with pytest.raises(LLMError, match="requires terms acceptance"):
        list(model.synthesize("hello", "troy"))
