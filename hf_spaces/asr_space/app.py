# asr_space/app.py
import gradio as gr
from faster_whisper import WhisperModel

# Use a small, fast model for real-time performance
model = WhisperModel("tiny.en", device="cpu", compute_type="int8")

def transcribe(audio_file):
    segments, _ = model.transcribe(audio_file, beam_size=5)
    return " ".join([segment.text for segment in segments])

gr.Interface(
    fn=transcribe,
    inputs=gr.Audio(type="filepath", label="Speak Here"),
    outputs=gr.Text(label="Transcript"),
    title="Real-time ASR with Faster-Whisper",
).queue().launch(show_error=True)