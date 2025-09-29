# app/routes.py
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.hf_clients import transcribe_audio, get_llm_response, generate_audio
from app.prompts import conversation_history
import uuid

router = APIRouter()

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    
    # 0. Pre-interview: Audio playback test
    test_audio_text = "This is a quick audio check. If you can hear this clearly, please say: 'I can hear you'."
    test_audio_path = generate_audio(test_audio_text)
    if test_audio_path:
        try:
            with open(test_audio_path, "rb") as f:
                await websocket.send_bytes(f.read())
        except WebSocketDisconnect:
            return

    # Wait up to 10 seconds for a short user audio reply and transcribe
    try:
        audio_data = await asyncio.wait_for(websocket.receive_bytes(), timeout=10)
        temp_audio_file = f"/tmp/{uuid.uuid4()}.wav"
        with open(temp_audio_file, "wb") as f:
            f.write(audio_data)
        pretest_transcript = transcribe_audio(temp_audio_file) or ""
    except asyncio.TimeoutError:
        pretest_transcript = ""

    # Respond based on pretest transcript and prompt microphone test
    if "hear" in pretest_transcript.lower():
        confirm_text = "Great! Audio output works. Now a quick microphone test: please say your name."
    else:
        confirm_text = "I did not catch your response. Let's still proceed with a quick microphone test: please say your name."
    confirm_audio_path = generate_audio(confirm_text)
    if confirm_audio_path:
        try:
            with open(confirm_audio_path, "rb") as f:
                await websocket.send_bytes(f.read())
        except WebSocketDisconnect:
            return

    # Capture microphone test name with timeout
    try:
        audio_data = await asyncio.wait_for(websocket.receive_bytes(), timeout=10)
        temp_audio_file = f"/tmp/{uuid.uuid4()}.wav"
        with open(temp_audio_file, "wb") as f:
            f.write(audio_data)
        mic_name_transcript = transcribe_audio(temp_audio_file) or ""
    except asyncio.TimeoutError:
        mic_name_transcript = ""

    # Acknowledge microphone capture
    if mic_name_transcript:
        ack_text = f"Thanks. I heard: {mic_name_transcript}. We'll begin."
    else:
        ack_text = "Thanks. I couldn't capture your name, but we'll begin."
    ack_audio_path = generate_audio(ack_text)
    if ack_audio_path:
        try:
            with open(ack_audio_path, "rb") as f:
                await websocket.send_bytes(f.read())
        except WebSocketDisconnect:
            return

    # 1. Send initial greeting from AI
    print("Starting interview...")
    initial_greeting = "Hello! Welcome to your interview for the Excel Specialist position. Let's start with a simple question to warm up. Can you explain what a VLOOKUP function is used for?"
    
    # Add initial messages to history
    conversation_history.append({"role": "assistant", "content": initial_greeting})
    
    # Generate and send the first audio message
    audio_path = generate_audio(initial_greeting)
    if audio_path:
        try:
            with open(audio_path, "rb") as f:
                await websocket.send_bytes(f.read())
        except WebSocketDisconnect:
            return

    # 2. Main loop to listen to user and respond
    try:
        while True:
            # Receive audio data from the client
            audio_data = await websocket.receive_bytes()
            
            # Save audio to a temporary file
            temp_audio_file = f"/tmp/{uuid.uuid4()}.wav"
            with open(temp_audio_file, "wb") as f:
                f.write(audio_data)

            # Transcribe the user's response
            user_transcript = transcribe_audio(temp_audio_file)
            if not user_transcript:
                continue
            
            conversation_history.append({"role": "user", "content": user_transcript})

            # Get the AI's next question/response asynchronously
            ai_response_text = await get_llm_response(conversation_history)
            
            conversation_history.append({"role": "assistant", "content": ai_response_text})

            # Generate audio for the AI's response
            ai_audio_path = generate_audio(ai_response_text)

            # Send the generated audio back to the client
            if ai_audio_path:
                try:
                    with open(ai_audio_path, "rb") as f:
                        await websocket.send_bytes(f.read())
                except WebSocketDisconnect:
                    return

    except WebSocketDisconnect:
        print("Client disconnected.")
    except Exception as e:
        print(f"An error occurred: {e}")