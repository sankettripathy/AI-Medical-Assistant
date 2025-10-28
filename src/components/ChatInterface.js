import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import './ChatInterface.css';

function ChatInterface({ sessionId, apiBaseUrl }) {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    
    loadHistory();
  }, [sessionId]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const loadHistory = async () => {
    try {
      const response = await axios.get(`${apiBaseUrl}/session/${sessionId}/history`);
      if (response.data.history && response.data.history.length > 0) {
        setMessages(response.data.history);
      } else {
        
        setMessages([{
          role: 'assistant',
          content: 'Hello! I\'m your Healthcare AI Assistant. I can help you analyze the medical documents you\'ve uploaded. Feel free to ask me questions about the content, request specific information, or ask for clarifications.',
          timestamp: new Date().toISOString()
        }]);
      }
    } catch (error) {
      console.error('Error loading history:', error);
    }
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    
    if (!inputMessage.trim()) return;

    const userMessage = {
      role: 'user',
      content: inputMessage,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsTyping(true);

    try {
      const response = await axios.post(`${apiBaseUrl}/chat`, {
        session_id: sessionId,
        message: inputMessage
      });

      const assistantMessage = {
        role: 'assistant',
        content: response.data.answer,
        sources: response.data.sources,
        agent_used: response.data.agent_used,
        timestamp: new Date().toISOString()
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Error sending message:', error);
      const errorMessage = {
        role: 'assistant',
        content: 'I apologize, but I encountered an error processing your request. Please try again.',
        timestamp: new Date().toISOString(),
        isError: true
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsTyping(false);
    }
  };

  const formatTimestamp = (timestamp) => {
    const date = new Date(timestamp);
    return date.toLocaleTimeString('en-US', { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  const suggestedQuestions = [
    "What are the key findings in the documents?",
    "Summarize the patient information",
    "What medications are mentioned?",
    "Are there any test results?",
    "What diagnoses are documented?"
  ];

  const handleSuggestedQuestion = (question) => {
    setInputMessage(question);
  };

  return (
    <div className="chat-interface">
      <div className="chat-header">
        <h2>💬 Chat with Your Documents</h2>
        <p>Ask questions about your uploaded medical documents</p>
      </div>

      <div className="messages-container">
        {messages.length === 1 && messages[0].role === 'assistant' && (
          <div className="suggested-questions">
            <p className="suggestions-title">Try asking:</p>
            {suggestedQuestions.map((question, index) => (
              <button
                key={index}
                className="suggestion-chip"
                onClick={() => handleSuggestedQuestion(question)}
              >
                {question}
              </button>
            ))}
          </div>
        )}

        {messages.map((message, index) => (
          <div
            key={index}
            className={`message ${message.role} ${message.isError ? 'error' : ''}`}
          >
            <div className="message-avatar">
              {message.role === 'user' ? '👤' : '🤖'}
            </div>
            <div className="message-content">
              <div className="message-text">{message.content}</div>
              
              {message.sources && message.sources.length > 0 && (
                <div className="message-sources">
                  <p className="sources-title">📚 Sources:</p>
                  {message.sources.map((source, idx) => (
                    <div key={idx} className="source-item">
                      <span className="source-filename">{source.filename}</span>
                      {source.page !== 'N/A' && (
                        <span className="source-page">Page {source.page}</span>
                      )}
                      <span className="source-relevance">
                        {Math.round(source.relevance_score * 100)}% relevant
                      </span>
                    </div>
                  ))}
                </div>
              )}
              
              <div className="message-footer">
                <span className="message-time">{formatTimestamp(message.timestamp)}</span>
                {message.agent_used && (
                  <span className="agent-badge">{message.agent_used}</span>
                )}
              </div>
            </div>
          </div>
        ))}

        {isTyping && (
          <div className="message assistant typing">
            <div className="message-avatar">🤖</div>
            <div className="message-content">
              <div className="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <form className="input-container" onSubmit={handleSendMessage}>
        <input
          type="text"
          value={inputMessage}
          onChange={(e) => setInputMessage(e.target.value)}
          placeholder="Ask a question about your documents..."
          disabled={isTyping}
          className="message-input"
        />
        <button
          type="submit"
          disabled={isTyping || !inputMessage.trim()}
          className="send-button"
        >
          {isTyping ? '⏳' : '📤'}
        </button>
      </form>
    </div>
  );
}

export default ChatInterface;