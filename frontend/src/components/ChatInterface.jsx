import React, { useState, useRef, useEffect } from 'react';
import { Send, Paperclip, Loader2, Sparkles, LogOut } from 'lucide-react';
import { api } from '../utils/api';

export default function ChatInterface({ activeSessionId, onProfileUpdated, onCalculationUpdated, user, onLogout }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);

  // Load session messages when active session changes
  useEffect(() => {
    if (activeSessionId) {
      loadMessages();
    }
  }, [activeSessionId]);

  // Scroll to bottom
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const loadMessages = async () => {
    try {
      const session = await api.getSession(activeSessionId);
      setMessages(session.messages || []);
    } catch (err) {
      console.error("Failed to load messages", err);
    }
  };

  const handleSend = async (e) => {
    if (e) e.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage = input;
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMessage, id: Date.now() }]);
    setLoading(true);

    try {
      const response = await api.sendMessage(activeSessionId, userMessage);
      
      // Load entire updated history to make sure state is synchronized
      if (response.user_profile && Object.keys(response.user_profile).length > 0) {
        onProfileUpdated(response.user_profile);
      }
      if (response.tax_calculations && Object.keys(response.tax_calculations).length > 0) {
        onCalculationUpdated(response.tax_calculations);
      }
      
      await loadMessages();
    } catch (err) {
      console.error(err);
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: `❌ **Error:** ${err.message || 'Unable to connect to the advisor graph. Make sure the backend is active.'}` 
      }]);
    } finally {
      setLoading(false);
    }
  };

  const handleFileUploadClick = () => {
    fileInputRef.current?.click();
  };

  const handleFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (file.type !== 'application/pdf') {
      alert("Please upload a PDF document (Form 16 or Salary Slip).");
      return;
    }

    setUploading(true);
    setMessages(prev => [...prev, { 
      role: 'system', 
      content: `⚡ Uploading and processing PDF: "${file.name}"...` 
    }]);

    try {
      const response = await api.uploadDocument(activeSessionId, file);
      
      // Profile and computations would have changed
      if (response.parsed_fields) {
        // Fetch fresh profile details
        const freshProfile = await api.getProfile();
        onProfileUpdated(freshProfile);
        
        // Fetch fresh calculations
        try {
          const freshCalcs = await api.calculateTax();
          onCalculationUpdated(freshCalcs);
        } catch (ex) {
          console.warn("Calculations could not run immediately after upload:", ex);
        }
      }
      
      await loadMessages();
    } catch (err) {
      console.error(err);
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: `❌ **Upload failed:** ${err.message || 'Error processing PDF file.'}` 
      }]);
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  // Helper functions for custom markdown parsing
  const renderTable = (headers, rows) => {
    let html = '<table class="markdown-table"><thead><tr>';
    headers.forEach(h => {
      html += `<th>${h}</th>`;
    });
    html += '</tr></thead><tbody>';
    rows.forEach(r => {
      html += '<tr>';
      r.forEach(cell => {
        html += `<td>${cell}</td>`;
      });
      html += '</tr>';
    });
    html += '</tbody></table>';
    return html;
  };

  const closeContainers = (result, inTable, tableHeaders, tableRows, inList) => {
    if (inTable && tableHeaders.length > 0) {
      result.push(renderTable(tableHeaders, tableRows));
    }
    if (inList) {
      result.push('</ul>');
    }
  };

  const escapeHtml = (unsafe) => {
    if (!unsafe) return "";
    return unsafe
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  };

  const renderMarkdown = (text) => {
    if (!text) return { __html: "" };
    
    // Escape raw input to prevent XSS injection
    const escapedText = escapeHtml(text);
    
    // Replace links
    let html = escapedText.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" class="chat-link" rel="noopener noreferrer">$1</a>');
    
    // Replace bold and italics
    html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    html = html.replace(/\*([^*]+)\*/g, '<em>$1</em>');
    
    const lines = html.split('\n');
    let result = [];
    let inTable = false;
    let tableHeaders = [];
    let tableRows = [];
    let inList = false;
    
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();
      
      // Headers
      if (line.startsWith('###')) {
        closeContainers(result, inTable, tableHeaders, tableRows, inList);
        inTable = false; inList = false; tableHeaders = []; tableRows = [];
        result.push(`<h3 style="color:#14b8a6; margin: 12px 0 6px 0; font-family:var(--font-title); font-size:1.1rem;">${line.replace('###', '').trim()}</h3>`);
        continue;
      }
      if (line.startsWith('##')) {
        closeContainers(result, inTable, tableHeaders, tableRows, inList);
        inTable = false; inList = false; tableHeaders = []; tableRows = [];
        result.push(`<h2 style="color:#f8fafc; margin: 16px 0 8px 0; font-family:var(--font-title); font-size:1.3rem; border-bottom: 1px solid var(--border-light); padding-bottom:4px;">${line.replace('##', '').trim()}</h2>`);
        continue;
      }
      
      // Tables
      if (line.startsWith('|')) {
        if (inList) {
          result.push('</ul>');
          inList = false;
        }
        
        if (line.includes(':---') || line.includes('---:')) {
          continue;
        }
        
        const cols = line.split('|').map(c => c.trim()).filter((c, idx, arr) => idx > 0 && idx < arr.length - 1);
        
        if (!inTable) {
          inTable = true;
          tableHeaders = cols;
          tableRows = [];
        } else {
          tableRows.push(cols);
        }
        continue;
      }
      
      // Lists
      if (line.startsWith('- ') || line.startsWith('* ')) {
        closeContainers(result, inTable, tableHeaders, tableRows, false);
        inTable = false; tableHeaders = []; tableRows = [];
        if (!inList) {
          inList = true;
          result.push('<ul style="margin: 8px 0; padding-left: 20px; color:var(--text-secondary);">');
        }
        result.push(`<li style="margin-bottom:4px;">${line.substring(2)}</li>`);
        continue;
      }
      
      // Empty lines
      if (line === '') {
        closeContainers(result, inTable, tableHeaders, tableRows, inList);
        inTable = false; inList = false; tableHeaders = []; tableRows = [];
        continue;
      }
      
      // Paragraph
      closeContainers(result, inTable, tableHeaders, tableRows, inList);
      inTable = false; inList = false; tableHeaders = []; tableRows = [];
      result.push(`<p style="margin-bottom:8px; line-height:1.5; color:inherit;">${line}</p>`);
    }
    
    closeContainers(result, inTable, tableHeaders, tableRows, inList);
    return { __html: result.join('') };
  };

  return (
    <div className="glass-card chat-container">
      {/* Header */}
      <div className="chat-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Sparkles size={18} style={{ color: 'var(--primary)' }} />
          <div>
            <h3 style={{ fontSize: '1.05rem', fontWeight: 600 }}>AI Tax Planning Assistant</h3>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Powered by Multi-Agent Graph & RAG</span>
          </div>
        </div>
        
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{user?.email}</span>
          <button className="upload-btn" title="Logout" onClick={onLogout} style={{ width: '36px', height: '36px' }}>
            <LogOut size={16} />
          </button>
        </div>
      </div>

      {/* Messages list */}
      <div className="chat-messages">
        {messages.length === 0 ? (
          <div style={{ textAlign: 'center', margin: 'auto', maxWidth: '380px', padding: '20px' }}>
            <div style={{ fontSize: '2.5rem', marginBottom: '16px' }}>🇮🇳</div>
            <h3 style={{ fontSize: '1.2rem', marginBottom: '8px', color: 'var(--text-primary)' }}>Welcome to your Tax Advisor</h3>
            <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', lineHeight: '1.5' }}>
              I can help you compute and compare taxes under the **Old & New regimes (FY 2025-26)**, extract details from files, and recommend optimal saving strategies.
            </p>
            <div style={{ marginTop: '20px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <button className="btn-secondary" onClick={() => setInput("Calculate my tax")} style={{ fontSize: '0.85rem', padding: '8px 12px' }}>
                📊 Calculate My Tax
              </button>
              <button className="btn-secondary" onClick={() => setInput("What deductions can I claim to save tax?")} style={{ fontSize: '0.85rem', padding: '8px 12px' }}>
                💡 Find Tax-Saving Tips
              </button>
            </div>
          </div>
        ) : (
          messages.map((msg, idx) => (
            <div key={msg.id || idx} className={`message-row ${msg.role === 'user' ? 'user' : 'assistant'}`}>
              <div className="message-wrapper">
                <div className="message-sender">
                  {msg.role === 'user' ? '👤 You' : '🤖 AI Tax Advisor'}
                </div>
                <div className="message-bubble">
                  <div dangerouslySetInnerHTML={renderMarkdown(msg.content)} />
                </div>
              </div>
            </div>
          ))
        )}
        
        {loading && (
          <div className="message-row assistant">
            <div className="message-bubble" style={{ display: 'flex', alignItems: 'center', gap: '10px', color: 'var(--text-secondary)' }}>
              <Loader2 size={16} className="animate-spin" />
              <span>AI Agent Graph is reasoning...</span>
            </div>
          </div>
        )}
      </div>

      {/* Input controls */}
      <form onSubmit={handleSend} className="chat-input-area">
        <input 
          type="file" 
          ref={fileInputRef} 
          style={{ display: 'none' }} 
          accept=".pdf" 
          onChange={handleFileChange}
        />
        <button 
          type="button" 
          className="upload-btn" 
          title="Upload Form 16 / Salary Slip (PDF)"
          onClick={handleFileUploadClick}
          disabled={uploading || loading}
        >
          {uploading ? <Loader2 size={18} className="animate-spin" /> : <Paperclip size={18} />}
        </button>
        
        <input 
          type="text" 
          className="input-field" 
          placeholder="Ask about sections, type salary data, or type 'calculate tax'..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={loading}
          style={{ flex: 1 }}
        />
        
        <button type="submit" className="btn-primary" style={{ padding: '11px', borderRadius: '50%', width: '42px', height: '42px', display: 'flex', alignItems: 'center', justifyContent: 'center' }} disabled={loading}>
          <Send size={16} />
        </button>
      </form>
    </div>
  );
}
