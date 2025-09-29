
# app/hf_clients.py
import os
import requests
import uuid
from dotenv import load_dotenv
from gradio_client import Client, file as gradio_file
from groq import AsyncGroq

load_dotenv()

# --- ASR, TTS and Groq clients ---
asr_space_url = os.getenv("ASR_SPACE_URL")
asr_client = Client(asr_space_url) if asr_space_url else None
tts_space_url = os.getenv("TTS_SPACE_URL")
tts_client = Client(tts_space_url) if tts_space_url else None
groq_client = AsyncGroq()


def generate_audio(text):
    """Generates audio using the TTS Space. Tries gradio_client predict first, then REST fallback.

    Returns a local filesystem path to the generated audio file, or None on failure.
    """
    tts_url = os.getenv("TTS_SPACE_URL")
    if not tts_url:
        print("TTS_SPACE_URL not configured. Set TTS_SPACE_URL in environment.")
        return None

    # 1) Try gradio_client predict (preferred)
    if tts_client:
        try:
            print("Generating audio via gradio_client predict...")
            result = tts_client.predict(text, api_name="/predict")
            if isinstance(result, (list, tuple)):
                result = result[0]
            if isinstance(result, str):
                return result
            if isinstance(result, dict):
                local_path = result.get("path") or result.get("name")
                return local_path
            return str(result) if result else None
        except Exception as e:
            print(f"gradio_client predict failed: {e}")

    # 2) Fallback to REST predict endpoint (Gradio 4 style)
    try:
        print("Generating audio via REST /api/predict/...")
        predict_url = f"{tts_url}/api/predict/"
        payload = {"data": [text]}
        resp = requests.post(predict_url, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        relative_path = data.get("data", [{}])[0].get("name") or data.get("data", [{}])[0].get("path")
        if not relative_path:
            raise KeyError("No file path in predict response")
        download_url = f"{tts_url}/file={relative_path}"
        audio_response = requests.get(download_url, timeout=60)
        audio_response.raise_for_status()
        local_filename = f"/tmp/{uuid.uuid4()}.mp3"
        with open(local_filename, "wb") as f:
            f.write(audio_response.content)
        return local_filename
    except Exception as e:
        print(f"REST predict flow failed: {e}")
        return None


# --- The other functions remain the same ---
def transcribe_audio(audio_filepath):
    """Transcribes audio using the ASR space."""
    print("Transcribing audio...")
    if not asr_space_url:
        print("ASR_SPACE_URL not configured. Set ASR_SPACE_URL in environment.")
        return None

    # 1) Try gradio_client predict first
    if asr_client:
        try:
            result = asr_client.predict(gradio_file(audio_filepath), api_name="/predict")
            # Expect string transcript
            if isinstance(result, (list, tuple)):
                result = result[0]
            return str(result) if result is not None else None
        except Exception as e:
            print(f"ASR gradio_client predict failed: {e}")

    # 2) Fallback to submit with fn_index=0
    if asr_client:
        try:
            job = asr_client.submit(gradio_file(audio_filepath), fn_index=0)
            result = job.result(timeout=60)
            if isinstance(result, (list, tuple)):
                result = result[0]
            return str(result) if result is not None else None
        except Exception as e:
            print(f"ASR submit fallback failed: {e}")

    # 3) Final fallback to REST /api/predict/
    try:
        predict_url = f"{asr_space_url}/api/predict/"
        payload = {"data": [audio_filepath]}
        resp = requests.post(predict_url, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        # Expect transcript in data[0]
        transcript = None
        if isinstance(data, dict) and isinstance(data.get("data"), list) and data["data"]:
            transcript = data["data"][0]
        return transcript
    except Exception as e:
        print(f"ASR REST predict failed: {e}")
        return None

async def get_llm_response(history):
    """Gets a response from the Groq API (asynchronously)."""
    print("Getting LLM response from Groq...")
    try:
        chat_completion = await groq_client.chat.completions.create(
            messages=history,
            model="gemma2-9b-it",
            temperature=0.7,
            max_tokens=150,
        )
        response = chat_completion.choices[0].message.content
        print(f"Groq Response: {response}")
        return response
    except Exception as e:
        print(f"Groq API request failed: {e}")
        return "Sorry, I'm having an issue with my AI brain at the moment."