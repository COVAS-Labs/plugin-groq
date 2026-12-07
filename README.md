# COVAS:NEXT Groq Plugin

Adds [Groq](https://console.groq.com) as a provider in COVAS:NEXT:

- **LLM and Agent LLM**: `openai/gpt-oss-120b` (default), `openai/gpt-oss-20b` and `qwen/qwen3.8-27b`. GPT-OSS accepts `low`, `medium` or `high` reasoning effort; Qwen accepts `none` or `default`. Tool use can be disabled per role.
- **Speech-to-text**: `whisper-large-v3-turbo` and `whisper-large-v3`.
- **Text-to-speech**: Orpheus, English (`canopylabs/orpheus-v1-english`) and Saudi Arabic (`canopylabs/orpheus-arabic-saudi`) only. Accept the model terms in the Groq console before first use.

## Installation

Download the zip for your platform from the releases page and extract it into the COVAS:NEXT `plugins/cn-plugin-groq` folder, then restart COVAS:NEXT and select **Groq** as provider. Create an API key in the Groq console.

## Limits

The Groq free tier is rate-limited. In particular, a single request cannot exceed the tokens-per-minute limit of the model (8000 for `openai/gpt-oss-120b`), which COVAS:NEXT's prompt (history, memories and tools) can exceed: you then get a `Payload Too Large` error. Use a higher Groq tier or a model with a higher limit.

Orpheus accepts 200 characters per request, so long replies are split at sentence and word boundaries.

## Development

Run the tests against a COVAS:NEXT checkout:

```
$env:COVAS_SRC = "path\to\Elite-Dangerous-AI-Integration\src"
python -m pytest tests
```

Build the package with `./pack.ps1` or `./pack.sh`.

## Development transparency and AI use

Generative AI was used to generate code and assist with implementation, documentation and testing, under human direction.
