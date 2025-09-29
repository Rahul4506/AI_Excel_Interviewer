// src/components/Recorder.jsx
import React, { useState, useRef } from 'react';

const Recorder = () => {
    const [isRecording, setIsRecording] = useState(false);
    const [status, setStatus] = useState('Idle');
    const ws = useRef(null);
    const mediaRecorder = useRef(null);
    const audioChunks = useRef([]);

    const startInterview = async () => {
        setStatus('Connecting...');
        ws.current = new WebSocket('ws://localhost:8000/ws'); // Your orchestrator WebSocket URL

        ws.current.onopen = async () => {
            setStatus('Connected. Waiting for AI greeting...');
        };

        ws.current.onmessage = (event) => {
            // This is an audio message from the AI
            setStatus('AI is speaking...');
            const audioBlob = event.data;
            const audioUrl = URL.createObjectURL(audioBlob);
            const audio = new Audio(audioUrl);
            audio.play();
            
            audio.onended = () => {
                // Once AI finishes speaking, start recording user's response
                setStatus('Your turn. Recording...');
                startRecording();
            };
        };

        ws.current.onerror = (error) => {
            console.error('WebSocket Error:', error);
            setStatus('Connection Error.');
        };
        
        ws.current.onclose = () => {
            setStatus('Interview Ended.');
            setIsRecording(false);
            if(mediaRecorder.current && mediaRecorder.current.state === 'recording') {
                mediaRecorder.current.stop();
            }
        };
    };

    const startRecording = async () => {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        mediaRecorder.current = new MediaRecorder(stream);
        
        mediaRecorder.current.ondataavailable = (event) => {
            audioChunks.current.push(event.data);
        };

        mediaRecorder.current.onstop = () => {
            const audioBlob = new Blob(audioChunks.current, { type: 'audio/wav' });
            if (ws.current && ws.current.readyState === WebSocket.OPEN) {
                ws.current.send(audioBlob);
                setStatus('Processing your answer...');
            }
            audioChunks.current = []; // Clear chunks for next recording
        };

        mediaRecorder.current.start();
        setIsRecording(true);
        
        // Stop recording after a period of silence or fixed time.
        // For POC, we'll use a fixed time.
        setTimeout(() => {
            if (mediaRecorder.current.state === 'recording') {
                mediaRecorder.current.stop();
                setIsRecording(false);
                setStatus('Stopped recording. Sending to AI...');
            }
        }, 7000); // Record for 7 seconds
    };

    return (
        <div>
            <button onClick={startInterview} disabled={status !== 'Idle' && status !== 'Interview Ended.'}>
                Start Interview
            </button>
            <p>Status: {status}</p>
        </div>
    );
};

export default Recorder;