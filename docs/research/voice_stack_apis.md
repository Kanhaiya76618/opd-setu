# Voice stack APIs for a Tamil/Hindi voice-first prototype (Round 2 build)

Research date: 28 Nov 2026. Sources are live docs read that day; each claim names its source URL.
This file complements `round2_rules.md` (section F there covers the judge's "no keys, no `.env`, one `docker compose up`" rule). It does not repeat that file.

Notation:
- **UNDOCUMENTED**: I looked and the official source does not say. Treat it as unknown and test it.
- **DOC CONFLICT**: two official pages disagree. Both versions are quoted.
- **3rd-party**: the claim comes from a community or third-party source, not the vendor.

Already known, not re-researched: Sarvam STT `saaras:v4` (REST `POST https://api.sarvam.ai/speech-to-text`, header `api-subscription-key`, multipart `file`/`model`/`mode`/`language_code`, 30 s max; realtime via `client.speech_to_text_realtime_streaming.connect(...)`).

---

## 0. TL;DR

| Need | With `SARVAM_API_KEY` | No key (judge's run) |
|---|---|---|
| STT | Sarvam `saaras:v4` REST (≤30 s clips) | Browser `SpeechRecognition` (`ta-IN` / `hi-IN`) in Chrome desktop or Android, sent to Google's servers. No STT in Firefox or Brave, so offer typed input plus sample clips. |
| TTS | Sarvam `POST /text-to-speech` or `/text-to-speech/stream`, `bulbul:v3` (all 11 languages, female and male voices) or `bulbul:v4-flash` (cheaper; its Tamil personas are male only) | Bundled **Piper** voices `ta_IN-google-medium` (77 MB) and `hi_IN-*-medium` (63 MB), served from the same container. `speechSynthesis` is a second fallback, but Chrome desktop has no Tamil voice. |
| Translate | Sarvam `POST /translate`, `mayura:v1` (has `auto` detection, 1000 chars) or `sarvam-translate:v1` (2000 chars) | Optional: IndicTrans2-dist-200M or NLLB-600M as CTranslate2 int8 (215–623 MB, CPU). Otherwise skip translation and show "key not set". |
| LLM | `sarvam-105b` / `sarvam-105b-conversations` on `POST https://api.sarvam.ai/v1/chat/completions` (OpenAI-compatible, JSON schema, tools) | Rule/intent engine (no realistic CPU LLM fits a judge's machine in this time budget). |
| Free usage | ₹100 signup credit that never expires. No free tier beyond that (startup programme only). | n/a |

Key gotchas found:
1. The official IndicTrans2 and Indic Parler-TTS repos on Hugging Face are **gated**. Downloading them needs a logged-in HF token, which breaks a "no secrets" build. Only non-gated artifacts are safe to bake into the image.
2. `SpeechRecognition` is `[SecureContext]`. `http://localhost` works, but `http://192.168.x.x` from a phone does not.
3. Chrome desktop's built-in TTS voice list has Hindi (`Google हिन्दी`) but **no Tamil** voice.
4. `bulbul:v4-flash` speakers are language-tagged personas. v3 speaker names are rejected on v4-flash (and v4-flash personas on v3), with a 400.
5. MMS-TTS, NLLB-200 and two of the Hindi Piper voices are **non-commercial** (CC-BY-NC). That is fine for a hackathon prototype, but say so in the README.

---

## 1. Sarvam text-to-speech (Bulbul)

### 1.1 Models (current)
Source: https://docs.sarvam.ai/api/getting-started/models/bulbul.md and https://docs.sarvam.ai/api-reference-docs/text-to-speech/convert

- `bulbul:v4-flash`: "the latest model, recommended for new integrations", with 200+ persona voices. Default speaker `shubh_enhi_ads`.
- `bulbul:v3`: "the API default when `model` is omitted", with 37 named speakers. Default speaker `shubh`.
- Same request contract for both. "v3 names aren't valid on v4 Flash, and v4 persona IDs aren't valid on v3". A mismatched speaker returns `400` (REST) or `422` (WebSocket).
- `bulbul:v2` is not in the current REST enum. **DOC CONFLICT**: the API-reference stream page (https://docs.sarvam.ai/api-reference-docs/text-to-speech/stream) still shows `bulbul:v2` as a default. Do not use v2.
- Changelog (https://docs.sarvam.ai/changelog.md): Bulbul V3 reaches end of life **on the Voice Agents product only**, on 30 Nov 2026. "Bulbul V3 stays on the Text-to-Speech API."
- Languages (both models): `bn-IN`, `en-IN`, `gu-IN`, `hi-IN`, `kn-IN`, `ml-IN`, `mr-IN`, `od-IN`, `pa-IN`, `ta-IN`, `te-IN`.

### 1.2 REST: `POST https://api.sarvam.ai/text-to-speech`
Source: https://docs.sarvam.ai/api-reference-docs/text-to-speech/convert and https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/rest-api.md

Headers: `api-subscription-key: <key>`, `Content-Type: application/json`.

| Field | Type | Req | Values | Default |
|---|---|---|---|---|
| `text` | string | yes | 1–2,500 chars. "Write Indic words in their native script for the best quality." | — |
| `language_code` | enum | yes | the 11 codes above | — |
| `speaker` | enum | no | depends on model (see 1.3); lowercase, case-sensitive | `shubh` (v3) / `shubh_enhi_ads` (v4-flash) |
| `model` | enum | no | `bulbul:v3`, `bulbul:v4-flash` | `bulbul:v3` |
| `pace` | double | no | 0.5–2.0 | 1.0 |
| `pitch` | double | no | -0.5–0.5 | 0.0 |
| `loudness` | double | no | 0.1–2.5 | 1.0 |
| `temperature` | double | no | 0.01–1.0 | 0.6 |
| `speech_sample_rate` | enum | no | 8000, 16000, 22050, 24000, 32000, 44100, 48000 | 22050 |
| `output_audio_codec` | enum | no | `mp3`, `linear16`, `mulaw`, `alaw`, `opus`, `flac`, `aac`, `wav` | `wav` |
| `enable_preprocessing` | bool | no | | false |
| `dict_id` | string | no | `p_` + 8 hex characters (pronunciation dictionary) | — |
| `enable_cached_responses` | bool | no | beta | false |

- The field is **`language_code`**, not `target_language_code`. The current reference and REST guide never mention `target_language_code`. Older docs and SDK snippets found in search used `target_language_code=` in `client.text_to_speech.convert(...)`. With the latest SDK, use `language_code`. Calling REST directly with `httpx` avoids SDK churn.
- There is **no `inputs` array**. The body takes a single `text` string.
- `opus` at the default 22050 Hz returns `400`, so set `speech_sample_rate` to 8000, 16000, 24000 or 48000.

Response 200:
```json
{ "request_id": "<string|null>", "audios": ["<base64 audio in output_audio_codec>"] }
```
Decode it: `base64.b64decode(resp["audios"][0])`. Errors return `{"error": {"request_id", "message", "code"}}` with status 400, 403, 422, 429 or 500. Running out of credit returns `402` `insufficient_quota_error` (pricing page).

### 1.3 Speakers valid for Tamil and Hindi
Source: https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/voices/llms.txt and https://docs.sarvam.ai/api-reference-docs/api-guides-tutorials/text-to-speech/voices.md

- **bulbul:v3** (37): `shubh, aditya, ritu, priya, neha, rahul, pooja, rohan, simran, kavya, amit, dev, ishita, shreya, ratan, varun, manan, sumit, roopa, kabir, aayan, ashutosh, advait, anand, tanya, tarun, sunny, mani, gokul, vijay, shruti, suhani, mohit, kavitha, rehan, soham, rupali`.
  - The docs demo `shubh` (male) and `ishita` (female) reading the same line in all 11 languages, and note that "voice quality varies by language". So v3 speakers are not tied to one language.
  - **UNDOCUMENTED**: genders for most v3 speakers (the table did not render) and any per-language "best speaker" recommendation. The docs say `varun` has a deep "villain" tone, so avoid it as a neutral default.
- **bulbul:v4-flash, Tamil (`ta-IN`)**: exactly 4 personas, all male names: `aravind_ta_ads`, `aravind_ta_suspense`, `gokul_ta_narration`, `vijay_ta_narration`. For a **female Tamil voice, use v3** (for example `ishita`).
- **bulbul:v4-flash, Hindi (`hi-IN`)**: 116 personas. Examples: `ishita_hi_ads`, `ishita_hi_edtech`, `ritu_hi_conversation`, `ritu_hi_customer`, `simran_hi_assistant`, `shubh_hi_customer`, `aditya_hi_conversational`, `kavya_hi_conversational`, `rahul_hi_conversational`, `roopa_hi_conversational`, `sanchita_hi_assistant`. Names are irregular (for example `ritu_hi_conversation` but `kavya_hi_conversational`), so copy IDs exactly from the voices page. Hindi-English code-mixed personas use `enhi`, for example `shubh_enhi_ads` (the default) and `ishita_enhi_companion`.
- **UNDOCUMENTED**: whether a v4-flash persona can be used with a different `language_code`, for example a `_hi_` persona with `ta-IN`.

### 1.4 Streaming
**HTTP stream**: `POST https://api.sarvam.ai/text-to-speech/stream` (source: https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/streaming-api/http-stream.md)
- Same headers. `text` is 1–3,500 chars. `language_code` defaults to `en-IN`. Default `output_audio_codec` is `mp3`, plus `output_audio_bitrate` (`32k`, `64k`, `96k`, `128k`, `192k`; default `128k`). `speech_sample_rate` must be 8000, 16000, 22050 or 24000; higher rates return 400.
- The response is **raw audio bytes with chunked transfer** (not JSON, not base64). Content-Type depends on the codec: mp3 → `audio/mpeg`, wav → `audio/wav`, linear16 → `audio/pcm`, opus → `audio/opus` (Ogg).
- Validation errors come back as JSON, so check for status 200 before treating the body as audio. Unknown fields are silently ignored. "Always pass `speaker` explicitly", because the SDK default speaker is invalid.
- Easy browser playback: proxy this response straight through FastAPI as a `StreamingResponse` with `media_type="audio/mpeg"` and point `<audio src>` at it.

**WebSocket**: `wss://api.sarvam.ai/text-to-speech/ws?model=bulbul:v4-flash` (source: https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/streaming-api/web-socket.md)
- The model is set **only in the URL**.
- Auth: header `Api-Subscription-Key` or `Authorization: Bearer`. Browsers use the subprotocol `api-subscription-key.<key>`. A query-parameter key is rejected. Never ship the key to the browser; proxy through the backend.
- Client messages:
  - First: `{"type":"config","data":{"language_code":"ta-IN","speaker":"...","output_audio_codec":"mp3","min_buffer_size":50,"max_chunk_length":150}}`
  - Then any number of `{"type":"text","data":{"text":"..."}}` (≤2,500 chars each), `{"type":"flush"}` and `{"type":"ping"}`.
- Server messages:
  - `{"type":"audio","data":{"request_id","content_type","audio":"<base64>"}}`
  - `{"type":"event","data":{"event_type":"final"}}`, only if `send_completion_event` is enabled
  - `{"type":"error","data":{...}}`
- The server closes after 60 s idle (408). There is no cancel message: on barge-in, close the socket and reopen.

### 1.5 `sarvamai` Python SDK (TTS)
- Latest is `sarvamai` **0.1.50**, released 2026-11-27 (PyPI JSON, https://pypi.org/pypi/sarvamai/json; Python `>=3.8,<4.0`). npm `sarvamai` latest is 1.1.23.
- `from sarvamai import SarvamAI`, then `client = SarvamAI(api_subscription_key=...)`.
- REST: `client.text_to_speech.convert(text=..., language_code=..., model=..., speaker=...)`. It returns an object with `.audios`. Helpers `from sarvamai.play import play, save` (bulbul model page).
- HTTP stream: `client.text_to_speech.convert_stream(...)`, which yields byte chunks.
- WebSocket:
  - `AsyncSarvamAI(...)`, then `async with client.text_to_speech_streaming.connect(model=..., send_completion_event=True) as ws:`
  - `await ws.configure(target_language_code=..., speaker=..., output_audio_codec=...)`. Note that the SDK keeps `target_language_code` here and sends it as `language_code` on the wire.
  - `await ws.convert(text)`, `await ws.flush()`, then `async for message in ws:` (check for `AudioOutput` / `EventResponse`).
  - The SDK default speaker `anushka` is rejected by both models.

### 1.6 Pricing and limits (TTS)
Source: https://docs.sarvam.ai/api/getting-started/pricing and https://www.sarvam.ai/api-pricing. Prices are in ₹ per 1,000 characters, excluding GST.
- Bulbul v4 Flash: ₹2.00 (Pay as you go), ₹1.85 (Pro), ₹1.70 (Growth), ₹1.60 (Business).
- Bulbul v3: ₹3.00, ₹2.85, ₹2.70, ₹2.60.
- Rate limits on Pay as you go: TTS REST and HTTP stream 60 req/min; TTS WebSocket 60 concurrent.

---

## 2. Sarvam translate

Endpoint: `POST https://api.sarvam.ai/translate`. Source: https://docs.sarvam.ai/api-reference-docs/text/translate and https://docs.sarvam.ai/api/api-guides-tutorials/text-processing/overview

Headers: `api-subscription-key`, `Content-Type: application/json`.

| Field | Req | Values |
|---|---|---|
| `input` | yes | ≤1000 chars (`mayura:v1`), ≤2000 chars (`sarvam-translate:v1`) |
| `source_language_code` | yes | language code, or `auto` (**mayura:v1 only**) |
| `target_language_code` | yes | language code (`auto` not allowed) |
| `model` | no | `mayura:v1`, `sarvam-translate:v1` |
| `mode` | no | `formal` (default), `modern-colloquial`, `classic-colloquial`, `code-mixed`. sarvam-translate supports **only `formal`**. |
| `speaker_gender` | no | `Male`, `Female` |
| `output_script` | no | `roman`, `fully-native`, `spoken-form-in-native`, or `null` (default). mayura only. |
| `numerals_format` | no | `international` (default), `native` |

- `enable_preprocessing` is **UNDOCUMENTED** on this endpoint (it is not in the schema).
- Languages:
  - `mayura:v1` covers 11 languages: bn, en, gu, hi, kn, ml, mr, od, pa, ta, te (all `-IN`).
  - `sarvam-translate:v1` covers those plus as, brx, doi, kok, ks, mai, mni, ne, sa, sat, sd, ur (22 scheduled languages).
  - **Tamil↔English and Hindi↔English are supported by both models.** Use `ta-IN`, `hi-IN` and `en-IN`.
- Response 200: `{"request_id": "...", "translated_text": "...", "source_language_code": "..."}`. When the source is `auto`, `source_language_code` holds the detected language.
- SDK: `client.text.translate(input=..., source_language_code=..., target_language_code=..., model=..., mode=..., speaker_gender=...)`.
- Price: ₹2.00 per 1,000 chars (Pay as you go). Rate limit 60 req/min.
- Recommendation: use `mayura:v1` with `mode="modern-colloquial"` for chatty UI text. It also offers `auto` source detection, which removes a separate language-ID step.

---

## 3. Sarvam chat / LLM

### 3.1 Models and status
Source: https://docs.sarvam.ai/api-reference-docs/chat/chat-completions, https://docs.sarvam.ai/api/token-factory/chat-completions and https://docs.sarvam.ai/api/token-factory/models/sarvam-105b.md

- **v1** `POST https://api.sarvam.ai/v1/chat/completions` serves "only" these two models:
  - `sarvam-105b` (128K context): "complex reasoning and agentic tasks".
  - `sarvam-105b-conversations` (32K context): "real-time conversational and voice-agent workloads". This is the docs' recommended model for voice agents. Reasoning is always off.
  - Both run on Sarvam-105B-1711 weights since 22 Nov 2026 (changelog). IDs are unchanged.
- **v2** `POST https://api.sarvam.ai/v2/chat/completions` (plus `POST /v2/responses`) is described as "the OpenAI-compatible API". It serves `sarvam-105b` plus third-party open models: `glm5.3`, `glm5.3-flash`, `gemma4` and `deepseekv4.1-flash-1017`. `deepseekv4-pro` and `kimi-k3.1-pro` are on provisioned throughput only. `GET /v2/models` lists the served IDs.
- **Deprecated**:
  - `sarvam-m`: "has been deprecated and is no longer accepted by the Chat Completions API" (changelog https://docs.sarvam.ai/changelog/2026/6/5.md).
  - `sarvam-30b`: "Sarvam-30B has been deprecated. Please migrate to Sarvam-105B" (https://docs.sarvam.ai/api/getting-started/models/sarvam-30b). **UNDOCUMENTED** deprecation date. It was still listed as supported in the June 2026 changelog.

### 3.2 Auth and OpenAI compatibility
- Header `api-subscription-key: <key>`, or `Authorization: Bearer <key>`. Use one, not both: the Gemini migration guide warns against combining them.
- OpenAI SDK, from the official migration guides:
  ```python
  from openai import OpenAI
  client = OpenAI(api_key=SARVAM_API_KEY, base_url="https://api.sarvam.ai/v1")   # sarvam-105b / -conversations
  # or base_url="https://api.sarvam.ai/v2" for the v2 model set
  ```
  Sources: https://docs.sarvam.ai/api/migrations/from-gemini/chat-completion.md (v1) and https://docs.sarvam.ai/api/token-factory/migrations/from-openrouter/chat-completion.md (v2).
- Sarvam returns `400` for unsupported request fields, so strip vendor-specific `extra_body` fields.
- Reasoning text comes back in `message.reasoning_content`. With the `openai` package, read it with `getattr`.

### 3.3 Request features
- `messages`, `model`.
- `temperature` 0–2. Defaults: 1.0 on `sarvam-105b` with reasoning on, 0.6 with reasoning off, and 0.6 on `-conversations`.
- `max_tokens` defaults to 2048. **Reasoning tokens count toward it.** Per-plan caps: Starter 4096, Pro 16384, Business 128000.
- `reasoning_effort`. **DOC CONFLICT**:
  - The API reference says values are `none|low|medium|high|max` with default `medium`.
  - The model page says reasoning is "on by default, with a default `low` level".
  - Both say `null`/`None` turns it off. For voice latency, send `reasoning_effort: null` on `sarvam-105b`, or use `sarvam-105b-conversations`.
- `response_format`:
  - `{"type":"json_schema","json_schema":{"name":...,"strict":true,"schema":{...}}}` (recommended), `json_object`, or `text`. The result is a JSON string in `message.content`.
  - **UNDOCUMENTED** (the per-model matrix did not render): whether `sarvam-105b-conversations` honours `json_schema`. The examples use `sarvam-105b`.
- `tools` (only `type: "function"`) and `tool_choice` (`none|auto|required|{named}`). `finish_reason: "tool_calls"`, with `message.tool_calls[].function.arguments` as a JSON string. On v2, `parallel_tool_calls: false` is enforced on every model.
- `stream: true` sends SSE. Each chunk's `delta.content` holds text. The final chunk has `usage` and empty `choices`, then `data: [DONE]`.
- `n` must be 1; `n>1` returns `400` (changelog 7 Nov 2026).
- Response shape:
  - `{id, created, model, object:"chat.completion", choices:[{finish_reason, index, message:{content, role, refusal, reasoning_content, tool_calls}, logprobs}], usage:{completion_tokens, prompt_tokens, total_tokens, completion_tokens_details:{reasoning_tokens}, prompt_tokens_details:{cached_tokens}}}`.
- `sarvamai` SDK:
  - v1: `client.chat.completions(model="sarvam-105b", messages=[...], ...)`. Note that this is a method call, not `.create`.
  - v2: `client.chat.completions_v2(model="glm5.3", ...)`.
- `wiki_grounding` is **UNDOCUMENTED** on the current reference.

### 3.4 Pricing and free usage
Pricing in ₹ per 1M tokens, the same on every plan: `sarvam-105b` and `sarvam-105b-conversations` cost ₹10 input, ₹0.25 cached input and ₹25 output. These are "introductory pricing through the end of 2026" (https://docs.sarvam.ai/api/getting-started/pricing). Rate limit on Pay as you go is 60 req/min.

Free usage:
- "₹100 in free credits for every verified user on signup". Credits "never expire".
- There is **no free tier or Starter plan beyond this**. The "₹1,000" figure seen in one search snippet is contradicted by both the live pricing pages (https://www.sarvam.ai/api-pricing says "₹100 worth of free credits on signup").
- Beyond that there is only the Sarvam Startup Program (launched 5 Mar 2026): selected startups get 6–12 months of credits (https://www.sarvam.ai/startup-program). That is not useful within 48 h.
- Rough budget for ₹100: about 33k characters of v3 TTS, or 50k of v4-flash, or about 200 min of STT. That is plenty for demos, but **judges will not have a key anyway**.

---

## 4. Browser fallbacks (no server keys)

### 4.1 `SpeechRecognition` (STT)
Spec (W3C draft, 27 Oct 2026, https://webaudio.github.io/web-speech-api/): `[SecureContext, Exposed=Window] interface SpeechRecognition`.
- Error codes: `no-speech`, `aborted`, `audio-capture`, `network`, `not-allowed`, `service-not-allowed`, `language-not-supported`, `phrases-not-supported`.
- New members: `processLocally`, static `available({langs, processLocally})` and static `install({langs, processLocally})`.
- `SpeechSynthesis` is **not** `[SecureContext]`.

Secure context: `http://localhost` and `127.0.0.1` count as secure, but a LAN IP over http does not. A judge opening `http://localhost:PORT` on the same machine works. **Testing from a phone needs HTTPS**, for example a tunnel.

Support (caniuse, https://caniuse.com/speech-recognition, read 28 Nov 2026; MDN, https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition, last modified 16 Nov 2026):

| Browser | Status | Notes |
|---|---|---|
| Chrome desktop 25+ | Partial (prefixed `webkitSpeechRecognition`) | Server-based by default. MDN: "Your audio is sent to a web service for recognition processing, so recognition won't work offline unless you require on-device recognition using `processLocally`." Google's own demo lists `ta-IN`, `ta-LK`, `ta-MY`, `ta-SG` and `hi-IN` (https://www.google.com/intl/en/chrome/demos/speech.html). |
| Chrome Android | Partial | Uses Android/Google speech services. **UNDOCUMENTED** per-language guarantee. Community reports say `continuous=true` behaves differently (sessions end per phrase, beep on restart) and give duplicate final results. Iterate from `event.resultIndex` and restart in `onend`. |
| Edge desktop | caniuse currently marks 79–157 "Not supported" | Microsoft documents an **on-device** model only in Canary/Dev 150.0.4076+ behind the `edge://flags` flag "Speech Recognition with on-device model". On-device languages: en-US, de-DE, it-IT, pt-PT, es-ES, ko-KR. **No Tamil or Hindi** (https://learn.microsoft.com/en-us/microsoft-edge/web-ai/speech-recognition-api). |
| Safari macOS 14.1+ / iOS 14.5+ | Partial (prefixed) | Uses Apple speech. Siri/Dictation must be enabled (WebKit bug 225298). Apple's Dictation languages include "Hindi (India)" but **Tamil is not listed** (https://www.apple.com/macos/feature-availability/). Every iOS browser uses WebKit, so it behaves like Safari. |
| Firefox | "Disabled by default" through 164 | Treat as unsupported. |
| Brave / Electron / Chromium builds | The API object exists but fails with the `network` error | Brave lacks access to Google's service (https://github.com/brave/brave-browser/issues/2802). Feature detection is truthy anyway, so handle `onerror`. |

On-device (offline) recognition in Chrome:
- Shipped for desktop (Windows, Mac, Linux) per the Intent to Ship, with Chrome 135 as the target milestone. Each language pack is about 60 MB (https://groups.google.com/a/chromium.org/g/blink-dev/c/VNOok2dbmHM).
- There is **no documented language list. Tamil and Hindi on-device support is UNDOCUMENTED.** Probe at runtime with `await SpeechRecognition.available({langs:['ta-IN'], processLocally:true})`, which returns `available`, `downloadable`, `downloading` or `unavailable`.
- If you set `processLocally=true` and the pack is missing, recognition fails with `service-not-allowed` (MDN, https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API/Using_the_Web_Speech_API).
- Practical conclusion: the browser STT fallback for Tamil and Hindi **needs internet** (Google's servers), even though it needs no key.

Practical recipe:
```js
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const r = new SR();
r.lang = 'ta-IN';            // or 'hi-IN'
r.interimResults = true;     // show partials
r.continuous = false;        // more predictable across desktop/Android; restart on 'end' if needed
r.maxAlternatives = 1;
r.onresult = e => { for (let i = e.resultIndex; i < e.results.length; i++) { const res = e.results[i]; /* res.isFinal, res[0].transcript */ } };
r.onerror = e => { /* 'not-allowed' | 'network' | 'no-speech' | 'language-not-supported' -> show typed input */ };
startBtn.onclick = () => r.start();   // must be a user gesture (iOS especially)
```

### 4.2 `speechSynthesis` (TTS) voices for Tamil and Hindi
Source: Readium's maintained voice catalog, https://github.com/readium/speech (`json/ta.json`, `json/hi.json`) and https://raw.githubusercontent.com/readium/speech/HEAD/docs/WebSpeech.md. Windows names were cross-checked with Microsoft's Narrator appendix.

| Platform / browser | Tamil (`ta-IN`) | Hindi (`hi-IN`) |
|---|---|---|
| Chrome desktop (any OS) | **none from Chrome itself**. Only OS voices, if installed. | `Google हिन्दी` (online only) |
| macOS / iOS (Safari, also Chrome on Mac via OS voices) | `Vani` (female) | `Lekha` (female), `Kiyara` (female), `Neel` (male) |
| Windows (OS voices; need the language's speech pack) | `Microsoft Valluvar - Tamil (India)` (male) | `Microsoft Kalpana - Hindi (India)` (female), `Microsoft Hemant - Hindi (India)` (male) |
| Edge (online "Natural" voices) | `Microsoft Pallavi Online (Natural) - Tamil (India)`, `Microsoft Valluvar Online (Natural) - Tamil (India)` | `Microsoft Swara Online (Natural) - Hindi (India)`, `Microsoft Madhur Online (Natural) - Hindi (India)` |
| Android Chrome (Google TTS engine) | `ta-in-x-tac-network` (female), `ta-in-x-tad-network` (male) | `Google हिन्दी 1–4 (Natural)` |

Gotchas, quoted from Readium:
- Chrome desktop Google voices "require online access … without any fallback". They break on utterances longer than about 14 s, so split by sentence.
- Android Chrome "doesn't return the list of voices", and if the pack isn't downloaded it "will default to an English voice instead". Select by `lang`, not by `name`.
- Edge Natural voices need network and don't support pitch.
- Safari hides downloaded voices and marks all voices `default:true`.
- Firefox ships no voices.
- `getVoices()` is empty until `voiceschanged` fires in Chrome (MDN).

Implication: browser TTS **cannot be relied on for Tamil** in Chrome on Windows or Linux without OS voice packs. A server-side Piper voice is the dependable no-key path.

---

## 5. Offline, CPU-friendly translation and TTS (no keys)

Sizes and licences come from the Hugging Face API (`/api/models/<id>?blobs=true`) and PyPI JSON, both read 28 Nov 2026.

### 5.1 TTS

| Option | Size | Licence | CPU / runtime | Quality / notes | Bundle in hackathon image? |
|---|---|---|---|---|---|
| **Piper** `ta_IN-google-medium` (40 speakers, 22.05 kHz) | 76.8 MB `.onnx` (+ `.onnx.json`) | Code: `piper-tts` 1.8.0, **GPL-3.0-or-later** (embeds espeak-ng). Voice: MIT repo. Dataset OpenSLR 65, **CC BY-SA 4.0**. | onnxruntime only, no torch. Wheels exist for linux x86_64 and aarch64 (34 MB). "Requires Piper 1.5 or higher." | Fine-tuned from an English base voice. Latency is **not benchmarked by the vendor**; it is VITS-medium on ONNX, which is generally fast on CPU (measure it). | **Yes.** It is the best fit. |
| **Piper** `hi_IN-rohan-medium` / `hi_IN-pratham-medium` / `hi_IN-priyamvada-medium` | 63 MB each | rohan: IIT Madras IndicTTS licence (PDF, **not reviewed**). pratham and priyamvada: **CC BY-NC-SA 4.0**. | same | Single speaker each | **Yes** |
| **MMS-TTS** `facebook/mms-tts-tam`, `facebook/mms-tts-hin` (VITS, 36.3M params, 16 kHz) | 145 MB each | **CC-BY-NC-4.0** | Needs `torch` + `transformers>=4.33` (`VitsModel`, `AutoTokenizer`). Tokenizer config has `is_uroman: false` for both, so no romanizer is needed. "non-deterministic, and thus requires a fixed seed". | Robotic but intelligible (**3rd-party** impression, not measured) | Possible, but adds torch. Use the CPU wheel (`--index-url https://download.pytorch.org/whl/cpu`: about 210 MB x86_64, 171 MB aarch64). The default PyPI torch on Linux pulls `nvidia-*` CUDA packages. |
| **Indic Parler-TTS** `ai4bharat/indic-parler-tts` (0.9B params) | 3.75 GB | Apache-2.0, but **gated** on HF | torch + `pip install git+https://github.com/huggingface/parler-tts.git`. The model card gives no CPU speed figures. | Best quality, with named speakers (Tamil: Jaya; Hindi: Rohit, Divya) | **No.** It is gated (needs an HF token), large, and slow on CPU. |

Piper usage (https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_PYTHON.md and API_HTTP.md):
```python
from piper import PiperVoice           # pip install piper-tts
import wave
voice = PiperVoice.load("/models/ta_IN-google-medium.onnx")
with wave.open("out.wav", "wb") as wf:
    voice.synthesize_wav("வணக்கம்", wf)          # or: for chunk in voice.synthesize(text): chunk.audio_int16_bytes
```
- Download voices at **build time** from the public, non-gated URL pattern `https://huggingface.co/rhasspy/piper-voices/resolve/main/ta/ta_IN/google/medium/ta_IN-google-medium.onnx` (and `.onnx.json`), or with `python3 -m piper.download_voices ta_IN-google-medium`.
- There is also a ready HTTP server: `pip install "piper-tts[http]"`, then `python3 -m piper.http_server -m <voice>`.
  - It listens on port 5000.
  - `POST /synthesize` takes `{text, voice, speaker, speaker_id, length_scale, noise_scale, noise_w_scale}` and returns WAV.
  - In-process use inside FastAPI is simpler: one container, one port.
- GPL note: keep Piper as a separately invoked library or service and state the licence in the README. For a hackathon this is fine.

### 5.2 Translation

| Option | Size | Licence | CPU latency | Notes | Bundle? |
|---|---|---|---|---|---|
| **IndicTrans2 distilled 200M** (official `ai4bharat/indictrans2-en-indic-dist-200M` and `-indic-en-dist-200M`) | fp32: 1.10 GB (en→indic) / 0.91 GB (indic→en) | MIT, but **gated** ("You need to agree to share your Hugging Face information") | Not given by AI4Bharat. The model card recommends GPU with flash_attn. The paper says distilled models have ~36% lower inference time than the teacher. | Uses tags `eng_Latn`, `tam_Taml`, `hin_Deva`. Needs `trust_remote_code=True` and `IndicTransToolkit` preprocessing (`IndicProcessor`). **IndicTransToolkit 1.1.1 has no linux/aarch64 wheel**, so Apple-Silicon Docker builds would compile Cython from source. The model card now says "We recommend using **Indic-Translate**". I could not find that model on HF, so it is **UNDOCUMENTED**. | Official: no (gated). |
| ↳ community CTranslate2 int8: `zaidwhys/indictrans2-en-indic-dist-200M-ct2-int8` (**3rd-party**, non-gated, MIT) | 215 MB `model.bin` (224 MB total) | MIT (AI4Bharat LICENSE included; provenance sha256 given) | **3rd-party claim**: "About 0.3 s per sentence and 707 MB peak memory on a laptop CPU (4 threads)". chrF parity on FLORES: eng→tam 61.59 vs 61.33 reference, eng→hin 65.17 vs 65.69. | en→indic only. It is wrapped by the tiny `bhashantar` 0.1.1 package (3rd-party, young). | Feasible if you accept a 3rd-party conversion, or convert it yourself once with your own HF token and commit the CT2 output (MIT allows redistribution). |
| ↳ community ONNX int8: `hari31416/indictrans2-indic-en-dist-200M-ONNX-int8` / `-en-indic-` (**3rd-party**, non-gated) | about 270 MB / 318 MB | MIT | 3rd-party table: INT8 13.2 ms vs FP32 18.3 ms mean (per step, unclear). INT8 SacreBLEU is 90.44 *relative to* FP32 output, so some drift. | Covers indic→en, which the CT2 mirror lacks | Feasible, same caveat |
| **NLLB-200 distilled 600M** (`facebook/nllb-200-distilled-600M`) | fp32 2.46 GB; CT2 int8 about 623 MB (3rd-party `JustFrederik/nllb-200-distilled-600M-ct2-int8`, or self-convert) | **CC-BY-NC-4.0**. "primarily intended for research" | Not benchmarked here (**UNDOCUMENTED**) | One model for both directions. Codes `eng_Latn`, `tam_Taml`, `hin_Deva` (verified in `special_tokens_map.json`). Conversion is documented: `ct2-transformers-converter --model facebook/nllb-200-distilled-600M --output_dir ... --quantization int8`, and load with `ctranslate2.Translator(path, compute_type="int8")` (https://opennmt.net/CTranslate2/guides/transformers.html, https://opennmt.net/CTranslate2/quantization.html). The tokenizer needs `transformers` (no torch needed for tokenizers) or raw sentencepiece. | Feasible. It is the simplest non-gated two-way option, but has a non-commercial licence. |
| **OPUS-MT** `Helsinki-NLP/opus-mt-en-hi`, `opus-mt-hi-en`; Tamil only via multi-target `opus-mt-en-dra` / `opus-mt-dra-en` | about 300 MB per model | Apache-2.0, non-gated | Not measured | Tamil quality **not evaluated**. The Dravidian multi-target model needs a target token. There is no `opus-mt-en-ta` (401). | Fallback only |

Runtime libraries (PyPI, 28 Nov 2026):
- `ctranslate2` 4.9.1 (MIT): manylinux x86_64 (28 MB) and aarch64 (2.1 MB) wheels. The int8 backend for ARM64 is "Ruy".
- `onnxruntime` 1.32.0: needs Python ≥3.11; manylinux x86_64 and aarch64.
- `sentencepiece` 0.2.3.

Offline STT (not asked, for completeness):
- Vosk `vosk-model-small-hi-0.22` (42 MB, Apache-2.0, WER 20.89 on the IITM challenge set).
- **Vosk has no Tamil model** (https://alphacephei.com/vosk/models).
- `Systran/faster-whisper-small` is 484 MB (MIT); its Tamil and Hindi accuracy was not evaluated here.

---

## 6. Docker Compose: "first `docker compose up` works on a judge's machine"

(Complements `round2_rules.md` section F: env defaults, no `${VAR:?}`, LF line endings, a single container after the "No route to host" failure in another team's repo.)

- **Optional env, two documented ways**:
  - `env_file: [{ path: ./.env, required: false }]`. "As of Docker Compose version 2.24.0 … When `required` is set to `false` and the `.env` file is missing, Compose silently ignores the entry" (https://docs.docker.com/compose/how-tos/environment-variables/set-environment-variables/).
  - Interpolation: "`${VAR:-default}` → value of `VAR` if set and non-empty, otherwise `default`" (https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/).
  - The project-root `.env` is read automatically for interpolation and may be absent. `environment: { SARVAM_API_KEY: "${SARVAM_API_KEY:-}" }` alone is enough and also works on Compose versions older than 2.24.
  - Caveat: the long `env_file` syntax breaks `docker stack deploy` and some older parsers (docker/compose issue 11740). That is irrelevant for `docker compose up`.
- **Healthchecks** (https://docs.docker.com/reference/compose-file/workload-spec/):
  - Fields are `test` (`CMD`/`CMD-SHELL`), `interval`, `timeout`, `retries`, `start_period`, and `start_interval` ("Introduced in Docker Compose version 2.20.2").
  - `depends_on.condition` takes `service_started`, `service_healthy` or `service_completed_successfully`. `required: false` was added in 2.20.0.
  - `python:*-slim` has no `curl`, so use `["CMD","python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=3)"]`.
- **Optional heavy services via profiles**: "Services without a `profiles` attribute are always enabled". Enable others with `docker compose --profile offline up` or `COMPOSE_PROFILES=offline` (https://docs.docker.com/compose/how-tos/profiles/). Judges run plain `up`, so **the default path must already be the complete no-key demo**.
- **Pre-built multi-arch image**:
  - If a service has both `image` and `build` and no `pull_policy`, Compose "attempts to pull the image first and then builds from source" (https://docs.docker.com/reference/compose-file/build/).
  - Push `linux/amd64,linux/arm64` with `docker buildx build --platform linux/amd64,linux/arm64 --push`. Docker Desktop builds multi-platform "under emulation by default" via bundled QEMU, but "Emulation with QEMU can be much slower than native builds" (https://docs.docker.com/build/building/multi-platform/).
  - Then the judge pulls in seconds instead of building. Keep `build: .` as the fallback, and make the image public on GHCR.
- **Base image**: the official `python` image is multi-arch (amd64, arm64v8, …). Tags: `3.13-slim` = `3.13-slim-trixie` (3.13.18 today); `-slim-bookworm` is also available (https://hub.docker.com/_/python).
- **Do not pin `platform: linux/amd64`**: on Apple Silicon this forces emulation, and "Use Rosetta for x86_64/amd64 emulation" is "Disabled" by default (https://docs.docker.com/desktop/settings-and-maintenance/settings/).
  - Check that every native wheel has a `manylinux_aarch64` build. These do: `piper-tts`, `ctranslate2`, `onnxruntime`, `sentencepiece`, torch CPU. `IndicTransToolkit` does **not**.
- **Memory**: Docker Desktop memory "Defaults to 50% of your host's memory", with 1 GB swap. An 8 GB Mac gives about 4 GB to all containers, so keep resident models well under about 1.5 GB.
- **No secrets at build time**:
  - Bake only public, non-gated artifacts: Piper voices, non-gated CT2 mirrors, or files committed with Git LFS or as release assets.
  - Gated HF repos (IndicTrans2, Indic Parler) need `HF_TOKEN`, which judges won't have. Compose `build.secrets` exist, but each service "must request access explicitly", and judges won't have the secret either.
- **Node build pitfalls**:
  - Best: no front-end build at all. Plain ES modules served by FastAPI `StaticFiles` on the one port.
  - If you must use Node, run a multi-stage `node:<ver>-slim` stage with `npm ci` inside Docker, and add `node_modules` to `.dockerignore`. esbuild: "You cannot install esbuild on one OS, copy the `node_modules` directory to another OS without reinstalling" (https://esbuild.github.io/getting-started/).
- **Image size**:
  - python slim plus app is about 150 MB; Piper (34 MB wheel + onnxruntime) plus two voices (140 MB) is about 350–450 MB total.
  - Adding CT2 IndicTrans2 int8 adds about 0.25–0.5 GB, and NLLB int8 about 0.65 GB. Torch CPU adds roughly 0.7–1 GB unpacked (an estimate from wheel sizes).
  - Use `pip install --no-cache-dir` and a multi-stage build.
- **Downloading models at first start into a named volume** is possible, but it makes the first `up` slow, depends on the network, and can hit HF rate limits. Bake small models into the image instead (this agrees with `round2_rules.md`).

Minimal skeleton:
```yaml
services:
  app:
    image: ghcr.io/<owner>/<repo>:latest      # public multi-arch; pulled if present
    build: .                                   # fallback when pull fails
    ports: ["8000:8000"]
    environment:
      SARVAM_API_KEY: "${SARVAM_API_KEY:-}"    # empty = keyless mode
      OFFLINE_TTS: "${OFFLINE_TTS:-piper}"
    env_file:
      - path: ./.env
        required: false
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=3)"]
      interval: 10s
      timeout: 5s
      retries: 6
      start_period: 30s
    restart: unless-stopped
```

---

## 7. Recommended architecture

Build **one FastAPI container on one port** (for example 8000). It serves the plain-ES-module UI from `/`, plus `/api/stt`, `/api/tts`, `/api/translate`, `/api/chat` and a `/api/status` endpoint that reports each capability as `sarvam` / `browser` / `offline` / `key not set`.

**With `SARVAM_API_KEY` set**, the backend proxies everything, so the key never reaches the browser:
- **STT**: the browser records ≤30 s clips (MediaRecorder) and the backend calls Sarvam `saaras:v4` with `language_code` = `ta-IN` / `hi-IN` / `unknown`.
- **Understanding**: `sarvam-105b-conversations` on `https://api.sarvam.ai/v1/chat/completions` with a short system prompt, `stream: true`, and a hard 4–6 s timeout that falls back to the rule engine. Use `sarvam-105b` with `reasoning_effort: null` and `response_format: json_schema` if you need structured intent extraction; it is documented for `sarvam-105b`, but **UNDOCUMENTED** for `-conversations`.
- **Translation** (if the flow needs it): `mayura:v1` with `source_language_code: "auto"` and `mode: "modern-colloquial"`.
- **TTS**: `POST /text-to-speech/stream` returning MP3, piped to an `<audio>` element.
  - Tamil: `bulbul:v4-flash` + `vijay_ta_narration` or `gokul_ta_narration` (male), or `bulbul:v3` + a female v3 speaker.
  - Hindi: `bulbul:v4-flash` + `ritu_hi_conversation` or `simran_hi_assistant`.
- **Without a key** (the judge's run), the same UI degrades per capability:
  - **STT**: browser `webkitSpeechRecognition` with `lang='ta-IN'|'hi-IN'`. It works in Chrome desktop and Android on `http://localhost`, needs internet, and fails in Firefox and Brave. Always show typed input and "Try a sample" buttons. The samples can carry pre-written Tamil/Hindi transcripts, so the flow works with no microphone and no STT at all.
  - **Understanding**: a deterministic keyword/intent engine in Tamil and Hindi (plus transliterated Latin forms) for the one core flow.
  - **TTS**: server-side **Piper** `ta_IN-google-medium` and `hi_IN-rohan-medium` (or `-priyamvada-medium` for a female voice) baked into the image. That is about 140 MB, CPU-only and needs no network, so spoken replies work on any OS and browser, including Chrome on Linux or Windows, which has no Tamil system voice. Browser `speechSynthesis` is a tertiary fallback, filtered by `lang`.
  - **Translation**: leave it out of the default no-key path and show "key not set". If translation is core to the idea, bake the non-gated IndicTrans2 CT2 int8 (en→indic, about 215 MB) plus an indic→en int8 model, or NLLB-600M int8 (about 623 MB, both directions, CC-BY-NC), and load them lazily on first use.
  - The image stays under about 0.5 GB without MT, or about 1–1.2 GB with MT. It runs on amd64 and arm64 with no GPU and no token. Pre-push it as a public multi-arch image so the judge's `docker compose up` is a pull, not a build.

---

## 8. Open questions / verify before relying on them
1. v4-flash: can a persona be used with a different `language_code`? (UNDOCUMENTED)
2. `sarvam-105b-conversations` with `response_format: json_schema` and with `tools`. (UNDOCUMENTED per model)
3. `reasoning_effort` default (`medium` vs `low`): DOC CONFLICT. Set it explicitly.
4. Chrome on-device recognition for `ta-IN` / `hi-IN`: probe with `SpeechRecognition.available(...)`. (UNDOCUMENTED)
5. Piper Tamil/Hindi CPU latency on the target laptop: measure it. No vendor benchmark exists.
6. The `hi_IN-rohan-medium` dataset licence (IITM PDF) was not reviewed. Pick `priyamvada` or `pratham` (CC BY-NC-SA) if that is a concern.
7. AI4Bharat's recommended successor "Indic-Translate": I could not locate it on HF. (UNDOCUMENTED)

## Sources (all read 28 Nov 2026)
- Sarvam TTS reference: https://docs.sarvam.ai/api-reference-docs/text-to-speech/convert (+ `.md`)
- Bulbul model page: https://docs.sarvam.ai/api/getting-started/models/bulbul.md
- TTS overview: https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/overview.md
- TTS REST guide: https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/rest-api.md
- TTS HTTP stream: https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/streaming-api/http-stream.md
- TTS WebSocket: https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/streaming-api/web-socket.md
- Voices: https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/voices/llms.txt, https://docs.sarvam.ai/api-reference-docs/api-guides-tutorials/text-to-speech/voices.md
- Translate: https://docs.sarvam.ai/api-reference-docs/text/translate, https://docs.sarvam.ai/api/api-guides-tutorials/text-processing/overview
- Chat: https://docs.sarvam.ai/api-reference-docs/chat/chat-completions, https://docs.sarvam.ai/api/token-factory/chat-completions, https://docs.sarvam.ai/api/token-factory/models/sarvam-105b.md, https://docs.sarvam.ai/api/api-guides-tutorials/chat-completion/overview.md
- OpenAI SDK base URLs: https://docs.sarvam.ai/api/migrations/from-gemini/chat-completion.md, https://docs.sarvam.ai/api/token-factory/migrations/from-openrouter/chat-completion.md
- Deprecations: https://docs.sarvam.ai/changelog/2026/6/5.md, https://docs.sarvam.ai/api/getting-started/models/sarvam-30b, https://docs.sarvam.ai/changelog.md
- Pricing: https://docs.sarvam.ai/api/getting-started/pricing, https://www.sarvam.ai/api-pricing, https://www.sarvam.ai/startup-program
- SDK versions: https://pypi.org/pypi/sarvamai/json, https://registry.npmjs.org/sarvamai/latest
- Web Speech spec: https://webaudio.github.io/web-speech-api/
- MDN: https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition, https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API/Using_the_Web_Speech_API
- caniuse: https://caniuse.com/speech-recognition
- Google demo language list: https://www.google.com/intl/en/chrome/demos/speech.html
- Chrome on-device Intent to Ship: https://groups.google.com/a/chromium.org/g/blink-dev/c/VNOok2dbmHM
- Edge: https://learn.microsoft.com/en-us/microsoft-edge/web-ai/speech-recognition-api
- Brave: https://github.com/brave/brave-browser/issues/2802
- Safari/Siri: https://bugs.webkit.org/show_bug.cgi?id=225298, https://www.apple.com/macos/feature-availability/
- Voice catalogs: https://github.com/readium/speech (json/ta.json, json/hi.json), https://raw.githubusercontent.com/readium/speech/HEAD/docs/WebSpeech.md, https://support.microsoft.com/en-us/Accessibility/windows/narrator/appendix-a-supported-languages-and-voices
- Piper: https://github.com/OHF-Voice/piper1-gpl (docs/API_PYTHON.md, docs/API_HTTP.md), https://huggingface.co/rhasspy/piper-voices (voices.json, MODEL_CARD files), https://pypi.org/pypi/piper-tts/json
- MMS-TTS: https://huggingface.co/facebook/mms-tts-tam, https://huggingface.co/facebook/mms-tts-hin
- Indic Parler-TTS: https://huggingface.co/ai4bharat/indic-parler-tts
- IndicTrans2: https://huggingface.co/ai4bharat/indictrans2-en-indic-dist-200M, https://huggingface.co/zaidwhys/indictrans2-en-indic-dist-200M-ct2-int8, https://huggingface.co/hari31416/indictrans2-indic-en-dist-200M-ONNX-int8, https://pypi.org/pypi/IndicTransToolkit/json
- NLLB: https://huggingface.co/facebook/nllb-200-distilled-600M
- CTranslate2: https://opennmt.net/CTranslate2/guides/transformers.html, https://opennmt.net/CTranslate2/quantization.html
- Vosk: https://alphacephei.com/vosk/models
- Torch CPU wheels: https://download.pytorch.org/whl/cpu/torch/
- Compose docs: https://docs.docker.com/compose/how-tos/environment-variables/set-environment-variables/, https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/, https://docs.docker.com/reference/compose-file/workload-spec/, https://docs.docker.com/reference/compose-file/container-spec/, https://docs.docker.com/reference/compose-file/build/, https://docs.docker.com/compose/how-tos/profiles/
- Docker build and Desktop: https://docs.docker.com/build/building/multi-platform/, https://docs.docker.com/desktop/settings-and-maintenance/settings/, https://hub.docker.com/_/python
- esbuild: https://esbuild.github.io/getting-started/
