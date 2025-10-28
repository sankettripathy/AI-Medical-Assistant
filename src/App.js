import React, { useState, useEffect } from 'react';
import axios from 'axios';
import DocumentUpload from './components/DocumentUpload';
import ChatInterface from './components/ChatInterface';
import ReportGenerator from './components/ReportGenerator';
import './App.css';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

function App() {
  const [sessionId, setSessionId] = useState(null);
  const [uploadedDocs, setUploadedDocs] = useState([]);
  const [activeTab, setActiveTab] = useState('upload');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // Create a session when component mounts
    createSession();
  }, []);

  const createSession = async () => {
    try {
      setLoading(true);
      const response = await axios.post(`${API_BASE_URL}/session/create`);
      setSessionId(response.data.session_id);
      console.log('Session created:', response.data.session_id);
    } catch (error) {
      console.error('Error creating session:', error);
      alert('Failed to create session. Please refresh the page.');
    } finally {
      setLoading(false);
    }
  };

  const handleDocumentsUploaded = (docs) => {
    setUploadedDocs([...uploadedDocs, ...docs]);
    setActiveTab('chat');
  };

  return (
    <div className="App">
      <header className="app-header">
        <div className="header-content">
          <h1>🏥 Medical AI Assistant</h1>
          <p className="subtitle">Intelligent Medical Document Analysis & Report Generation</p>
          {sessionId && (
            <div className="session-info">
              <span className="session-badge">Session: {sessionId.substring(0, 8)}...</span>
              <span className="doc-count">{uploadedDocs.length} documents uploaded</span>
            </div>
          )}
        </div>
      </header>

      <div className="main-container">
        <div className="tab-navigation">
          <button
            className={`tab-button ${activeTab === 'upload' ? 'active' : ''}`}
            onClick={() => setActiveTab('upload')}
          >
            📁 Upload Documents
          </button>
          <button
            className={`tab-button ${activeTab === 'chat' ? 'active' : ''}`}
            onClick={() => setActiveTab('chat')}
            disabled={!sessionId || uploadedDocs.length === 0}
          >
            💬 Chat Assistant
          </button>
          <button
            className={`tab-button ${activeTab === 'report' ? 'active' : ''}`}
            onClick={() => setActiveTab('report')}
            disabled={!sessionId || uploadedDocs.length === 0}
          >
            📄 Generate Report
          </button>
        </div>

        <div className="content-area">
          {loading && (
            <div className="loading-overlay">
              <div className="spinner"></div>
              <p>Loading...</p>
            </div>
          )}

          {activeTab === 'upload' && sessionId && (
            <DocumentUpload
              sessionId={sessionId}
              onDocumentsUploaded={handleDocumentsUploaded}
              apiBaseUrl={API_BASE_URL}
            />
          )}

          {activeTab === 'chat' && sessionId && (
            <ChatInterface
              sessionId={sessionId}
              apiBaseUrl={API_BASE_URL}
            />
          )}

          {activeTab === 'report' && sessionId && (
            <ReportGenerator
              sessionId={sessionId}
              uploadedDocs={uploadedDocs}
              apiBaseUrl={API_BASE_URL}
            />
          )}
        </div>
      </div>

      <footer className="app-footer">
        <p>Medical AI Assistant v1.0 | Developed by @Sanket Tripathy</p>
      </footer>
    </div>
  );
}

export default App;