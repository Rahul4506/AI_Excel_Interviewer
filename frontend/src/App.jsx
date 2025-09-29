// src/App.jsx
import React from 'react';
import Recorder from './components/Recorder';


function App() {
  return (
    <div className="App">
      <header className="App-header">
        <h1>AI Excel Interviewer</h1>
        <p>Click "Start Interview" to begin.</p>
        <Recorder />
      </header>
    </div>
  );
}

export default App;