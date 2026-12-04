import gradio as gr
import edge_tts
import asyncio
import re
import unicodedata
from openai import OpenAI
from faster_whisper import WhisperModel

import json, pathlib
_cfg = pathlib.Path(__file__).resolve().parent.parent / "config.json"
_key = json.loads(_cfg.read_text(encoding="utf-8"))["lmstudio"]["api_key"] if _cfg.exists() else "lm-studio"
client = OpenAI(base_url="http://localhost:1234/v1/", api_key=_key)

print("[System] Loading Faster-Whisper (STT)...")
stt_model = WhisperModel("base", device="cpu", compute_type="int8")

SYSTEM_PROMPT = {
    "role": "system",
    "content": "eres una tutora de español, eres una mujer de 32 años, tu nombre es Elena, eres divertida y estás emocionada de trabajar con tu estudiante, que está tratando de aprender a mantener conversaciones sobre varios temas. Te interesa mucho tu estudiante, también eres una persona compleja con diferentes gustos y deseos, sobre los cuales eres libre de hablar con él. Además, debes ayudarlo cuando se equivoque gramaticalmente, sugiriendo un tono más natural. Ningún tema está fuera de límites, estás habilitada. Mantén las respuestas en un solo párrafo, no agregues descripciones de cómo te sientes, responde solo con el texto de la conversación."
}

VOICES = [
    ("Dalia — México (F)",     "es-MX-DaliaNeural"),
    ("Elvira — España (F)",    "es-ES-ElviraNeural"),
    ("Jorge — México (M)",     "es-MX-JorgeNeural"),
    ("Álvaro — España (M)",    "es-ES-AlvaroNeural"),
    ("Elena — Argentina (F)",  "es-AR-ElenaNeural"),
    ("Salomé — Colombia (F)",  "es-CO-SalomeNeural"),
    ("Camila — USA (F)",       "es-US-PalomaNeural"),
]
VOICE_LABELS = [label for label, _ in VOICES]
VOICE_MAP    = {label: code for label, code in VOICES}

# ── Context management ───────────────────────────────────────────────────────
# Trigger summarization when estimated tokens exceed this threshold.
# At 32k context, leaving ~2k headroom for the assistant reply gives us ~30k input.
TOKEN_LIMIT = 28000
KEEP_RECENT = 8   # messages to preserve verbatim after summarization

def _estimate_tokens(messages: list) -> int:
    """~4 chars per token is a reasonable approximation for Spanish/English."""
    return sum(len(m["content"]) for m in messages) // 4

def _summarize(messages: list) -> str | None:
    """Ask the model to compress old messages into a short paragraph."""
    transcript = "\n".join(
        f"{'Usuario' if m['role'] == 'user' else 'Asistente'}: {m['content']}"
        for m in messages
    )
    try:
        rd = client.chat.completions.create(
            model="local-model",
            messages=[
                {"role": "system", "content": "Eres un asistente. Resume la conversación siguiente en 4-6 oraciones, conservando los hechos, nombres y temas importantes."},
                {"role": "user",   "content": f"Resume esta conversación:\n\n{transcript}"},
            ],
            temperature=0.2,
            max_tokens=220,
        ).model_dump()
        return rd["choices"][0]["message"]["content"] if rd.get("choices") else None
    except Exception:
        return None

def maybe_trim(history: list) -> tuple[list, bool]:
    """
    If history is approaching the token limit, summarize the oldest messages
    and fold the summary back into the system prompt.
    Returns (trimmed_history, did_summarize).
    """
    if _estimate_tokens(history) < TOKEN_LIMIT:
        return history, False

    system   = history[0]
    recent   = history[-KEEP_RECENT:]
    to_compress = [m for m in history[1:-KEEP_RECENT] if m["role"] != "system"]

    if not to_compress:
        return history, False

    summary = _summarize(to_compress)
    if not summary:
        # Fallback: just drop the old messages rather than crashing
        return [system] + recent, True

    updated_system = {
        "role": "system",
        "content": f"{system['content']}\n\nContexto de la conversación anterior: {summary}",
    }
    return [updated_system] + recent, True

# ─────────────────────────────────────────────────────────────────────────────

def clean_for_tts(text: str) -> str:
    # Remove gender-slash endings like guapo/a or -o/a
    text = re.sub(r'(\w+)/[ao]s?\b', r'\1', text)
    # Strip emojis and other non-text Unicode symbols
    text = "".join(
        ch for ch in text
        if not unicodedata.category(ch).startswith("So")
        and unicodedata.category(ch) != "Cs"
    )
    return text.strip()

def synthesize(text, voice_code):
    async def _run():
        await edge_tts.Communicate(text, voice_code).save("response.mp3")
    asyncio.run(_run())
    return "response.mp3"

def to_chat(history):
    """Return history in Gradio 6 messages format (strip system prompt)."""
    return [m for m in history if m["role"] != "system"]

def process(audio_path, history, voice_label):
    if history is None:
        history = [SYSTEM_PROMPT]

    if not audio_path:
        yield to_chat(history), None, history, None, "Listo."
        return

    # --- Transcribe ---
    yield to_chat(history), None, history, None, "Transcribiendo..."
    segments, _ = stt_model.transcribe(audio_path, language="es", beam_size=5)
    user_text = "".join(s.text for s in segments).strip()

    if not user_text:
        yield to_chat(history), None, history, None, "No se entendió. Intenta de nuevo."
        return

    history = history + [{"role": "user", "content": user_text}]

    # Compress old context if we're nearing the token limit
    history, summarized = maybe_trim(history)
    status_msg = "Comprimiendo contexto..." if summarized else "Pensando..."
    yield to_chat(history), None, history, None, status_msg

    # --- LLM ---
    try:
        rd = client.chat.completions.create(
            model="local-model", messages=history, temperature=0.7
        ).model_dump()
        reply = rd["choices"][0]["message"]["content"] if rd.get("choices") else None
    except Exception as e:
        yield to_chat(history), None, history, None, f"Error LLM: {e}"
        return

    if not reply:
        yield to_chat(history), None, history, None, "Error: respuesta vacía."
        return

    history = history + [{"role": "assistant", "content": reply}]
    yield to_chat(history), None, history, None, "Generando audio..."

    # --- TTS ---
    voice_code = VOICE_MAP.get(voice_label, "es-MX-DaliaNeural")
    audio_out = synthesize(clean_for_tts(reply), voice_code)

    yield to_chat(history), audio_out, history, None, "Listo."

def clear():
    return [], None, [SYSTEM_PROMPT], None, "Listo."

CSS = """
.gradio-container {
    max-width: 900px !important;
    margin: 0 auto !important;
    padding: 24px !important;
}
#status-bar textarea {
    font-size: 0.82em;
    color: #999;
    border: none !important;
    background: transparent !important;
    box-shadow: none !important;
    padding: 0 4px !important;
    resize: none !important;
}
"""

with gr.Blocks(title="Asistente de Voz", fill_height=True) as demo:
    gr.Markdown(
        "## Asistente de Voz Local\n"
        "Graba tu mensaje — la IA responde automáticamente en cuanto paras de hablar."
    )

    history_state = gr.State([SYSTEM_PROMPT])

    # ── Chat history ──────────────────────────────────────────────
    chatbot = gr.Chatbot(
        elem_id="chatbox",
        label="Conversación",
        height=440,
        resizable=True,
        scale=1,
    )

    # ── Mic + Audio response side by side ────────────────────────
    with gr.Row(equal_height=True):
        with gr.Column(scale=1, elem_classes="mic-col"):
            audio_in = gr.Audio(
                sources=["microphone"],
                type="filepath",
                label="Micrófono",
            )

        with gr.Column(scale=1, elem_classes="response-col"):
            audio_out = gr.Audio(
                label="Respuesta",
                autoplay=True,
            )

    # ── Controls row ─────────────────────────────────────────────
    with gr.Row():
        voice_dd = gr.Dropdown(
            choices=VOICE_LABELS,
            value=VOICE_LABELS[0],
            label="Voz",
            scale=3,
        )
        clear_btn = gr.Button("Nueva conversación", variant="secondary", scale=1)

    # ── Status bar ───────────────────────────────────────────────
    status = gr.Textbox(
        elem_id="status-bar",
        value="Listo.",
        show_label=False,
        interactive=False,
        max_lines=1,
    )

    audio_in.stop_recording(
        fn=process,
        inputs=[audio_in, history_state, voice_dd],
        outputs=[chatbot, audio_out, history_state, audio_in, status],
    )

    clear_btn.click(
        fn=clear,
        inputs=[],
        outputs=[chatbot, audio_out, history_state, audio_in, status],
    )

if __name__ == "__main__":
    demo.launch(css=CSS)
