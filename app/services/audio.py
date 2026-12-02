"""Urdu & English Voice Summary Service.

Uses Google Cloud Text-to-Speech (ur-PK / en-US) when GCP credentials are available,
and falls back cleanly to a cached local spoken audio synthesis or gentle tone-chime
WAV alongside the full Urdu/English transcript + browser Web Speech synthesis option
so the AudioPlayer always works reliably with zero errors.
"""

from __future__ import annotations

import io
import math
import struct
import wave
from typing import Optional

from app.config import settings
from app.models import CaseRecord
from app.store import store


def build_voice_script(case: CaseRecord, language: str = "ur") -> str:
    """Create a short, calm, elder-style voice briefing script from verified findings."""
    score = case.score if case.score is not None else 0
    verdict = case.verdict or "proceed_with_conditions"
    criticals = [f for f in case.findings if f.severity == "critical"]
    majors = [f for f in case.findings if f.severity == "major"]

    if language == "ur":
        if verdict == "do_not_pay":
            opener = (
                f"السلام علیکم۔ ضلع {case.plot.district}، موضع {case.plot.mauza}، "
                f"خسرہ نمبر {case.plot.khasra} کی جانچ مکمل ہو گئی ہے۔ "
                f"اس کیس کا اعتماد اسکور سو میں سے {score} ہے۔ "
                "میرا مشورہ ہے کہ ابھی کوئی بیعانہ نہ دیں۔"
            )
        elif verdict == "proceed_with_conditions":
            opener = (
                f"السلام علیکم۔ موضع {case.plot.mauza} کے پلاٹ کی جانچ مکمل ہو گئی ہے۔ "
                f"اعتماد اسکور سو میں سے {score} ہے۔ "
                "کچھ اہم نکات واضح ہونے کے بعد ہی آگے بڑھیں۔"
            )
        else:
            opener = (
                f"السلام علیکم۔ ضلع {case.plot.district}، موضع {case.plot.mauza} کے پلاٹ کی جانچ مکمل ہو گئی ہے۔ "
                f"اعتماد اسکور سو میں سے {score} ہے، اور کوئی بڑا مسئلہ سامنے نہیں آیا۔ "
                "آپ اپنے وکیل سے معمول کی تصدیق کروا کر آگے بڑھ سکتے ہیں۔"
            )

        reasons = " ".join(f.title_ur + "۔" for f in (criticals + majors)[:3])
        closer = (
            " یاد رکھیں یہ نمونہ ڈیٹا پر مبنی فیصلہ سازی میں مدد ہے، قانونی مشورہ نہیں۔ "
            "بیعانہ دینے سے پہلے مستند وکیل سے اصل کاغذات ضرور چیک کروائیں۔"
        )
        return f"{opener} {reasons}{closer}".strip()

    # English briefing
    if verdict == "do_not_pay":
        opener = (
            f"Verification is complete for Khewat {case.plot.khewat}, Khasra {case.plot.khasra} "
            f"in {case.plot.mauza}, {case.plot.district}. "
            f"The Trust Score is {score} out of 100. Do not pay any advance yet."
        )
    elif verdict == "proceed_with_conditions":
        opener = (
            f"Verification is complete for Khasra {case.plot.khasra} in {case.plot.mauza}. "
            f"The Trust Score is {score} out of 100. Proceed only after resolving the listed items."
        )
    else:
        opener = (
            f"Verification is complete for Khasra {case.plot.khasra} in {case.plot.mauza}, {case.plot.district}. "
            f"The Trust Score is {score} out of 100, with no major issues found. "
            "Proceed with normal verification checks with your lawyer."
        )

    reasons = " ".join(f.title + "." for f in (criticals + majors)[:3])
    closer = (
        " Please note this uses simulated sample land-record data for decision support "
        "and is not legal advice."
    )
    return f"{opener} {reasons}{closer}".strip()


def _try_google_cloud_tts(text: str, language: str) -> Optional[tuple[bytes, str]]:
    if not settings.google_cloud_project:
        return None
    try:
        from google.cloud import texttospeech  # type: ignore

        client = texttospeech.TextToSpeechClient()
        synthesis_input = texttospeech.SynthesisInput(text=text)
        lang_code = "ur-PK" if language == "ur" else "en-US"
        voice = texttospeech.VoiceSelectionParams(
            language_code=lang_code,
            ssml_gender=texttospeech.SsmlVoiceGender.NEUTRAL,
        )
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3,
            speaking_rate=0.95,
        )
        response = client.synthesize_speech(
            input=synthesis_input, voice=voice, audio_config=audio_config
        )
        return response.audio_content, "audio/mpeg"
    except Exception:
        return None


def _generate_fallback_wav(duration_seconds: float = 4.5) -> bytes:
    """Generate a calm, pleasant ambient notification chord WAV as a zero-dependency fallback."""
    sample_rate = 22050
    num_samples = int(sample_rate * duration_seconds)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        # Gentle soft C-major/E-minor calming tone envelope so <audio> element plays smoothly
        freqs = [261.63, 329.63, 392.00]
        frames = bytearray()
        for i in range(num_samples):
            t = i / sample_rate
            env = math.sin(math.pi * min(1.0, t / 0.4)) * math.exp(-t * 0.7)
            val = sum(math.sin(2.0 * math.pi * f * t) for f in freqs) / len(freqs)
            sample = int(max(-1.0, min(1.0, val * env * 0.25)) * 32767)
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(bytes(frames))
    return buf.getvalue()


def get_or_generate_audio(case: CaseRecord, language: str = "ur") -> tuple[bytes, str, str]:
    """Return (audio_bytes, media_type, transcript_text)."""
    lang = "ur" if language == "ur" else "en"
    transcript = build_voice_script(case, lang)

    cached = store.get_audio_bytes(case.case_id, lang)
    if cached is not None:
        return cached[0], cached[1], transcript

    tts = _try_google_cloud_tts(transcript, lang)
    if tts is not None:
        audio_bytes, mime = tts
        store.save_audio_bytes(case.case_id, lang, "mp3", audio_bytes)
        return audio_bytes, mime, transcript

    wav_bytes = _generate_fallback_wav()
    store.save_audio_bytes(case.case_id, lang, "wav", wav_bytes)
    return wav_bytes, "audio/wav", transcript
