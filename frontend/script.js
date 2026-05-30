/**
 * AI Chatbot — Frontend Application
 * Handles auth, chat streaming, PDF/image/voice features, and UI.
 */

'use strict';

// ── Config ────────────────────────────────────────────────────────────────────
const API_BASE = window.location.origin.includes('localhost') ||
                 window.location.origin.includes('127.0.0.1')
  ? `${window.location.protocol}//${window.location.hostname}:8000/api`
  : '/api';

// ── State ─────────────────────────────────────────────────────────────────────
const state = {
  token: localStorage.getItem('token') || null,
  username: localStorage.getItem('username') || '',
  userId: localStorage.getItem('userId') || null,
  currentChatId: null,
  isStreaming: false,
  currentPdfId: null,
  mediaRecorder: null,
  audioChunks: [],
  isRecording: false,
};

// ── DOM References ────────────────────────────────────────────────────────────
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const authScreen = $('#auth-screen');
const app = $('#app');
const loginForm = $('#login-form');
const registerForm = $('#register-form');
const authError = $('#auth-error');
const messagesEl = $('#messages');
const welcomeScreen = $('#welcome-screen');
const messageInput = $('#message-input');
const sendBtn = $('#send-btn');
const chatHistory = $('#chat-history');
const usernameDisplay = $('#username-display');
const userAvatar = $('#user-avatar');
const aiMode = $('#ai-mode');
const pdfPanel = $('#pdf-panel');
const loadingOverlay = $('#loading-overlay');
const loadingText = $('#loading-text');
const sidebar = $('#sidebar');
const sidebarBackdrop = $('#sidebar-backdrop');

// ── Utility Functions ─────────────────────────────────────────────────────────

function showToast(message, type = 'info') {
  const container = $('#toast-container');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 4000);
}

function showLoading(text = 'Processing...') {
  loadingText.textContent = text;
  loadingOverlay.classList.remove('hidden');
}

function hideLoading() {
  loadingOverlay.classList.add('hidden');
}

function showAuthError(msg) {
  authError.textContent = msg;
  authError.classList.remove('hidden');
}

function hideAuthError() {
  authError.classList.add('hidden');
}

async function apiFetch(endpoint, options = {}) {
  const headers = { ...(options.headers || {}) };

  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  if (state.token) {
    headers['Authorization'] = `Bearer ${state.token}`;
  }

  const response = await fetch(`${API_BASE}${endpoint}`, { ...options, headers });

  if (response.status === 401) {
    logout();
    throw new Error('Session expired. Please log in again.');
  }

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: 'Request failed' }));
    const detail = err.detail;
    const message = Array.isArray(detail)
      ? detail.map((d) => d.msg).join(', ')
      : detail || `Error ${response.status}`;
    throw new Error(message);
  }

  return response;
}

function scrollToBottom() {
  const container = $('#chat-container');
  container.scrollTop = container.scrollHeight;
}

function autoResizeTextarea(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 200) + 'px';
}

// ── Auth ──────────────────────────────────────────────────────────────────────

function showApp() {
  authScreen.classList.add('hidden');
  app.classList.remove('hidden');
  usernameDisplay.textContent = state.username;
  userAvatar.textContent = state.username.charAt(0).toUpperCase();
  loadChatHistory();
}

function logout() {
  state.token = null;
  state.username = '';
  state.userId = null;
  state.currentChatId = null;
  localStorage.removeItem('token');
  localStorage.removeItem('username');
  localStorage.removeItem('userId');
  app.classList.add('hidden');
  authScreen.classList.remove('hidden');
}

async function handleLogin(e) {
  e.preventDefault();
  hideAuthError();
  const username = $('#login-username').value.trim();
  const password = $('#login-password').value;

  try {
    const res = await apiFetch('/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    const data = await res.json();
    state.token = data.access_token;
    state.username = data.username;
    state.userId = data.user_id;
    localStorage.setItem('token', data.access_token);
    localStorage.setItem('username', data.username);
    localStorage.setItem('userId', data.user_id);
    showApp();
  } catch (err) {
    showAuthError(err.message);
  }
}

async function handleRegister(e) {
  e.preventDefault();
  hideAuthError();
  const username = $('#reg-username').value.trim();
  const email = $('#reg-email').value.trim();
  const password = $('#reg-password').value;

  try {
    const res = await apiFetch('/register', {
      method: 'POST',
      body: JSON.stringify({ username, email, password }),
    });
    const data = await res.json();
    state.token = data.access_token;
    state.username = data.username;
    state.userId = data.user_id;
    localStorage.setItem('token', data.access_token);
    localStorage.setItem('username', data.username);
    localStorage.setItem('userId', data.user_id);
    showApp();
  } catch (err) {
    showAuthError(err.message);
  }
}

// Auth tabs
$$('.auth-tab').forEach((tab) => {
  tab.addEventListener('click', () => {
    $$('.auth-tab').forEach((t) => t.classList.remove('active'));
    tab.classList.add('active');
    const target = tab.dataset.tab;
    loginForm.classList.toggle('hidden', target !== 'login');
    registerForm.classList.toggle('hidden', target !== 'register');
    hideAuthError();
  });
});

// ── Chat History ──────────────────────────────────────────────────────────────

async function loadChatHistory() {
  try {
    const res = await apiFetch('/chat/sessions');
    const chats = await res.json();
    chatHistory.innerHTML = '';

    chats.forEach((chat) => {
      const li = document.createElement('li');
      li.className = 'chat-history-item' + (chat.id === state.currentChatId ? ' active' : '');
      li.dataset.chatId = chat.id;
      li.innerHTML = `
        <span class="chat-title">${escapeHtml(chat.title)}</span>
        <button class="delete-chat" title="Delete chat" data-id="${chat.id}">✕</button>
      `;
      li.addEventListener('click', (e) => {
        if (e.target.classList.contains('delete-chat')) return;
        loadChat(chat.id);
      });
      li.querySelector('.delete-chat').addEventListener('click', (e) => {
        e.stopPropagation();
        deleteChat(chat.id);
      });
      chatHistory.appendChild(li);
    });
  } catch (err) {
    console.error('Failed to load chat history:', err);
  }
}

async function loadChat(chatId) {
  try {
    const res = await apiFetch(`/chat/sessions/${chatId}`);
    const chat = await res.json();
    state.currentChatId = chat.id;
    aiMode.value = chat.mode;

    messagesEl.innerHTML = '';
    welcomeScreen.classList.add('hidden');
    messagesEl.classList.remove('hidden');

    chat.messages.forEach((msg) => appendMessage(msg.role, msg.content, false));

    $$('.chat-history-item').forEach((item) => {
      item.classList.toggle('active', parseInt(item.dataset.chatId) === chatId);
    });

    scrollToBottom();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function deleteChat(chatId) {
  if (!confirm('Delete this chat?')) return;
  try {
    await apiFetch(`/chat/sessions/${chatId}`, { method: 'DELETE' });
    if (state.currentChatId === chatId) newChat();
    loadChatHistory();
    showToast('Chat deleted', 'success');
  } catch (err) {
    showToast(err.message, 'error');
  }
}

function newChat() {
  state.currentChatId = null;
  messagesEl.innerHTML = '';
  messagesEl.classList.add('hidden');
  welcomeScreen.classList.remove('hidden');
  pdfPanel.classList.add('hidden');
  state.currentPdfId = null;
  $$('.chat-history-item').forEach((item) => item.classList.remove('active'));
}

// ── Messages ──────────────────────────────────────────────────────────────────

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

function appendMessage(role, content, animate = true) {
  welcomeScreen.classList.add('hidden');
  messagesEl.classList.remove('hidden');

  const msgEl = document.createElement('div');
  msgEl.className = `message ${role}`;

  const avatarLabel = role === 'user' ? state.username.charAt(0).toUpperCase() : 'AI';
  const avatarClass = role === 'user' ? '' : '';

  msgEl.innerHTML = `
    <div class="message-avatar">${avatarLabel}</div>
    <div class="message-body">
      <div class="message-content">${escapeHtml(content)}</div>
      <div class="message-actions">
        <button class="msg-action-btn copy-btn" title="Copy">
          <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
            <rect x="4" y="4" width="7" height="7" rx="1" stroke="currentColor" stroke-width="1.2"/>
            <path d="M2 8V2a1 1 0 011-1h6" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
          </svg>
          Copy
        </button>
        ${role === 'assistant' ? `
        <button class="msg-action-btn speak-btn" title="Read aloud">
          <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
            <path d="M6 1L3 4H1v4h2l3 3V1zM9 3a4 4 0 010 6" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
          </svg>
          Speak
        </button>` : ''}
      </div>
    </div>
  `;

  msgEl.querySelector('.copy-btn').addEventListener('click', () => {
    navigator.clipboard.writeText(content).then(() => showToast('Copied!', 'success'));
  });

  const speakBtn = msgEl.querySelector('.speak-btn');
  if (speakBtn) {
    speakBtn.addEventListener('click', () => speakText(content));
  }

  messagesEl.appendChild(msgEl);
  scrollToBottom();
  return msgEl;
}

function appendTypingIndicator() {
  const el = document.createElement('div');
  el.className = 'message assistant';
  el.id = 'typing-indicator';
  el.innerHTML = `
    <div class="message-avatar">AI</div>
    <div class="message-body">
      <div class="message-content">
        <div class="typing-indicator">
          <span></span><span></span><span></span>
        </div>
      </div>
    </div>
  `;
  messagesEl.appendChild(el);
  scrollToBottom();
  return el;
}

function removeTypingIndicator() {
  const el = $('#typing-indicator');
  if (el) el.remove();
}

// ── Chat Streaming ────────────────────────────────────────────────────────────

async function sendMessage(text) {
  if (!text.trim() || state.isStreaming) return;

  const message = text.trim();
  messageInput.value = '';
  autoResizeTextarea(messageInput);
  sendBtn.disabled = true;

  appendMessage('user', message);
  state.isStreaming = true;

  const typingEl = appendTypingIndicator();

  try {
    const response = await fetch(`${API_BASE}/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${state.token}`,
      },
      body: JSON.stringify({
        message,
        chat_id: state.currentChatId,
        mode: aiMode.value,
      }),
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || 'Chat request failed');
    }

    removeTypingIndicator();

    // Create streaming message bubble
    const msgEl = document.createElement('div');
    msgEl.className = 'message assistant';
    msgEl.innerHTML = `
      <div class="message-avatar">AI</div>
      <div class="message-body">
        <div class="message-content streaming-cursor"></div>
        <div class="message-actions">
          <button class="msg-action-btn copy-btn" title="Copy">
            <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
              <rect x="4" y="4" width="7" height="7" rx="1" stroke="currentColor" stroke-width="1.2"/>
              <path d="M2 8V2a1 1 0 011-1h6" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
            </svg>
            Copy
          </button>
          <button class="msg-action-btn speak-btn" title="Read aloud">
            <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
              <path d="M6 1L3 4H1v4h2l3 3V1zM9 3a4 4 0 010 6" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
            </svg>
            Speak
          </button>
        </div>
      </div>
    `;
    messagesEl.appendChild(msgEl);
    welcomeScreen.classList.add('hidden');
    messagesEl.classList.remove('hidden');

    const contentEl = msgEl.querySelector('.message-content');
    let fullText = '';

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value, { stream: true });
      const lines = chunk.split('\n');

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        try {
          const data = JSON.parse(line.slice(6));
          if (data.error) throw new Error(data.error);
          if (data.token) {
            fullText += data.token;
            contentEl.textContent = fullText;
            scrollToBottom();
          }
          if (data.chat_id && !state.currentChatId) {
            state.currentChatId = data.chat_id;
            loadChatHistory();
          }
          if (data.done) {
            contentEl.classList.remove('streaming-cursor');
          }
        } catch (parseErr) {
          if (parseErr.message !== 'Unexpected end of JSON input') {
            // ignore incomplete chunks
          }
        }
      }
    }

    contentEl.classList.remove('streaming-cursor');

    msgEl.querySelector('.copy-btn').addEventListener('click', () => {
      navigator.clipboard.writeText(fullText).then(() => showToast('Copied!', 'success'));
    });
    msgEl.querySelector('.speak-btn').addEventListener('click', () => speakText(fullText));

    loadChatHistory();
  } catch (err) {
    removeTypingIndicator();
    showToast(err.message, 'error');
  } finally {
    state.isStreaming = false;
    sendBtn.disabled = !messageInput.value.trim();
  }
}

// ── PDF Upload & Q&A ──────────────────────────────────────────────────────────

async function handlePdfUpload(file) {
  if (!file) return;
  showLoading('Processing PDF...');

  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await apiFetch('/upload-pdf', { method: 'POST', body: formData });
    const data = await res.json();

    state.currentPdfId = data.pdf_id;
    $('#pdf-filename').textContent = data.filename;
    $('#pdf-summary').textContent = data.summary;
    pdfPanel.classList.remove('hidden');

    appendMessage('assistant', `📄 **PDF Uploaded: ${data.filename}**\n\nSummary:\n${data.summary}`);
    showToast(`PDF processed (${data.chunk_count} chunks)`, 'success');
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    hideLoading();
  }
}

async function askPdfQuestion() {
  const question = $('#pdf-question').value.trim();
  if (!question || !state.currentPdfId) return;

  appendMessage('user', `📄 ${question}`);
  showLoading('Searching PDF...');

  try {
    const res = await apiFetch('/ask-pdf', {
      method: 'POST',
      body: JSON.stringify({ question, pdf_id: state.currentPdfId }),
    });
    const data = await res.json();
    appendMessage('assistant', data.answer);
    $('#pdf-question').value = '';
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    hideLoading();
  }
}

// ── Image Upload ──────────────────────────────────────────────────────────────

async function handleImageUpload(file) {
  if (!file) return;
  showLoading('Analyzing image...');

  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await apiFetch('/upload-image', { method: 'POST', body: formData });
    const data = await res.json();

    const ocrSection = data.ocr_text && data.ocr_text !== 'No text detected via OCR.'
      ? `\n\n**OCR Text:**\n${data.ocr_text}`
      : '';

    appendMessage('assistant', `🖼️ **Image Analysis: ${data.filename}**\n\n${data.description}${ocrSection}`);
    showToast('Image analyzed successfully', 'success');
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    hideLoading();
  }
}

// ── Voice Input / Output ──────────────────────────────────────────────────────

async function toggleRecording() {
  const micBtn = $('#mic-btn');

  if (state.isRecording) {
    stopRecording();
    return;
  }

  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    state.audioChunks = [];
    state.mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });

    state.mediaRecorder.ondataavailable = (e) => {
      if (e.data.size > 0) state.audioChunks.push(e.data);
    };

    state.mediaRecorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      const audioBlob = new Blob(state.audioChunks, { type: 'audio/webm' });
      await sendVoiceMessage(audioBlob);
    };

    state.mediaRecorder.start();
    state.isRecording = true;
    micBtn.classList.add('recording');
    showToast('Recording... click mic to stop', 'info');
  } catch (err) {
    showToast('Microphone access denied', 'error');
  }
}

function stopRecording() {
  if (state.mediaRecorder && state.isRecording) {
    state.mediaRecorder.stop();
    state.isRecording = false;
    $('#mic-btn').classList.remove('recording');
  }
}

async function sendVoiceMessage(audioBlob) {
  showLoading('Processing voice...');

  const formData = new FormData();
  formData.append('file', audioBlob, 'recording.webm');
  formData.append('mode', aiMode.value);
  formData.append('speak', 'true');

  try {
    const res = await apiFetch('/voice', { method: 'POST', body: formData });
    const data = await res.json();

    appendMessage('user', `🎤 ${data.transcript}`);
    appendMessage('assistant', data.response);

    if (data.audio_base64) {
      playBase64Audio(data.audio_base64);
    }
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    hideLoading();
  }
}

function playBase64Audio(base64) {
  const audio = new Audio(`data:audio/mp3;base64,${base64}`);
  audio.play().catch(() => showToast('Could not play audio', 'error'));
}

function speakText(text) {
  if ('speechSynthesis' in window) {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text.slice(0, 500));
    utterance.rate = 0.95;
    window.speechSynthesis.speak(utterance);
  } else {
    showToast('Text-to-speech not supported', 'error');
  }
}

// ── Clear Chat ────────────────────────────────────────────────────────────────

async function clearChat() {
  if (!state.currentChatId) {
    messagesEl.innerHTML = '';
    welcomeScreen.classList.remove('hidden');
    messagesEl.classList.add('hidden');
    return;
  }

  if (!confirm('Clear all messages in this chat?')) return;

  try {
    await apiFetch(`/chat/sessions/${state.currentChatId}/clear`, { method: 'POST' });
    messagesEl.innerHTML = '';
    welcomeScreen.classList.remove('hidden');
    messagesEl.classList.add('hidden');
    showToast('Chat cleared', 'success');
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// ── Event Listeners ───────────────────────────────────────────────────────────

loginForm.addEventListener('submit', handleLogin);
registerForm.addEventListener('submit', handleRegister);
$('#logout-btn').addEventListener('click', logout);
$('#new-chat-btn').addEventListener('click', newChat);
$('#clear-chat-btn').addEventListener('click', clearChat);

sendBtn.addEventListener('click', () => sendMessage(messageInput.value));
messageInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage(messageInput.value);
  }
});
messageInput.addEventListener('input', () => {
  autoResizeTextarea(messageInput);
  sendBtn.disabled = !messageInput.value.trim() || state.isStreaming;
});

$('#pdf-upload').addEventListener('change', (e) => {
  handlePdfUpload(e.target.files[0]);
  e.target.value = '';
});
$('#image-upload').addEventListener('change', (e) => {
  handleImageUpload(e.target.files[0]);
  e.target.value = '';
});

$('#mic-btn').addEventListener('click', toggleRecording);
$('#pdf-ask-btn').addEventListener('click', askPdfQuestion);
$('#pdf-question').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') askPdfQuestion();
});
$('#pdf-close-btn').addEventListener('click', () => {
  pdfPanel.classList.add('hidden');
  state.currentPdfId = null;
});

$$('.quick-action').forEach((btn) => {
  btn.addEventListener('click', () => sendMessage(btn.dataset.prompt));
});

// Sidebar toggle (mobile)
const toggleSidebar = () => {
  sidebar.classList.toggle('open');
  sidebarBackdrop.classList.toggle('visible');
};

const closeSidebar = () => {
  sidebar.classList.remove('open');
  sidebarBackdrop.classList.remove('visible');
};

$('#mobile-menu-btn').addEventListener('click', toggleSidebar);
$('#sidebar-toggle').addEventListener('click', toggleSidebar);
sidebarBackdrop.addEventListener('click', closeSidebar);
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && sidebar.classList.contains('open')) {
    closeSidebar();
  }
});

// ── Init ──────────────────────────────────────────────────────────────────────

if (state.token) {
  showApp();
} else {
  authScreen.classList.remove('hidden');
  app.classList.add('hidden');
}
