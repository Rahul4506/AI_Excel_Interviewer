# tts_space/app.py
import gradio as gr
from gtts import gTTS
import uuid

def text_to_speech(text):
    filename = f"/tmp/{uuid.uuid4()}.mp3"
    tts = gTTS(text)
    tts.save(filename)
    return filename

gr.Interface(
    fn=text_to_speech,
    inputs=gr.Text(label="Text to Convert"),
    outputs=gr.Audio(type="filepath", label="Generated Audio"),
    title="Simple Text-to-Speech",
).queue().launch()