import React, { useState, useEffect, useRef } from 'react';
import {
  BookOpen,
  FileText,
  Bot,
  Compass,
  UploadCloud,
  FolderPlus,
  Trash2,
  Search,
  Sparkles,
  ChevronRight,
  ChevronDown,
  Settings,
  ArrowLeft,
  Send,
  X,
  User,
  LogOut,
  Lock,
  Mail,
  GraduationCap,
  ShieldCheck,
  CheckCircle2,
  AlertCircle,
  Award,
  Target,
  Flame,
  BookMarked,
  FileQuestion,
  TrendingUp,
  Bookmark,
  Cpu,
  Zap,
  List,
  Layers,
  CheckSquare
} from 'lucide-react';

import FlashcardsDeck from './components/FlashcardsDeck';
import MockExamSimulator from './components/MockExamSimulator';
import DailyPlanner from './components/DailyPlanner';
import {
  EXAM_OPTIONS,
  DEFAULT_SELECTED_EXAMS,
  GEMINI_API_KEY_STORAGE_KEY,
  API_KEY_MODE_STORAGE_KEY,
  getStoredGeminiApiKey,
  getStoredApiKeyMode,
  getGeminiApiHeaders,
  getStoredSelectedExams,
  normalizeExamSelection,
  saveSelectedExamsToStorage
} from './apiHeaders';

export default function App() {
  // Authentication State
  const [token, setToken] = useState(() => localStorage.getItem('gov_exam_auth_token') || '');
  const [user, setUser] = useState(null);
  const [authView, setAuthView] = useState('login'); // 'login' or 'signup'
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState('');

  // Sign In / Sign Up Form State
  const [loginEmail, setLoginEmail] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  const [signupName, setSignupName] = useState('');
  const [signupEmail, setSignupEmail] = useState('');
  const [signupPassword, setSignupPassword] = useState('');
  const [signupSelectedExams, setSignupSelectedExams] = useState(() => getStoredSelectedExams());

  // Main App Navigation State
  const [activeTab, setActiveTab] = useState('strategy'); // 'strategy', 'library', 'chat'
  const [settingsStatus, setSettingsStatus] = useState({ gemini_api_configured: false, chat_model: 'gemini-2.5-flash' });

  // Strategy State
  const [selectedExams, setSelectedExams] = useState(() => getStoredSelectedExams());
  const [targetExam, setTargetExam] = useState(() => getStoredSelectedExams().join(', '));
  const [dailyHours, setDailyHours] = useState(5);
  const [prepLevel, setPrepLevel] = useState('Intermediate');
  const [strategyResult, setStrategyResult] = useState(null);
  const [strategyLoading, setStrategyLoading] = useState(false);
  const [pastStrategies, setPastStrategies] = useState([]);

  // Documents State
  const [documents, setDocuments] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [searchDocQuery, setSearchDocQuery] = useState('');
  const [docsLoading, setDocsLoading] = useState(false);

  // Split-Screen PDF Workspace State
  const [activeWorkspaceDoc, setActiveWorkspaceDoc] = useState(null);

  // Upload Modal State
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [uploadCategory, setUploadCategory] = useState('High-Yield Notes');
  const [customCategory, setCustomCategory] = useState('');
  const [uploading, setUploading] = useState(false);
  const [uploadFile, setUploadFile] = useState(null);

  // Workspace Importer Modal State
  const [showWorkspaceModal, setShowWorkspaceModal] = useState(false);
  const [availableWorkspacePdfs, setAvailableWorkspacePdfs] = useState([]);
  const [importingPath, setImportingPath] = useState(null);

  // Settings Modal State
  const [showSettingsModal, setShowSettingsModal] = useState(false);
  const [newApiKey, setNewApiKey] = useState('');
  const [apiKeyMode, setApiKeyMode] = useState(() => getStoredApiKeyMode());
  const [geminiApiKey, setGeminiApiKey] = useState(() => getStoredGeminiApiKey());
  const [savingKey, setSavingKey] = useState(false);
  const [keySaveMsg, setKeySaveMsg] = useState(null);

  // Chat State
  const [chatMessages, setChatMessages] = useState([]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const [chatMode, setChatMode] = useState('document'); // 'document' or 'general'
  const chatScrollRef = useRef(null);

  // Model & Token Optimization State
  const [availableModels, setAvailableModels] = useState([]);
  const [selectedModel, setSelectedModel] = useState(() => localStorage.getItem('gov_exam_selected_model') || 'gemini-2.5-flash');
  const [showModelDropdown, setShowModelDropdown] = useState(false);
  const [showTocDrawer, setShowTocDrawer] = useState(false);

  const authHeaders = () => {
    return {
      ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      ...getGeminiApiHeaders()
    };
  };

  useEffect(() => {
    fetchModels();
  }, []);

  useEffect(() => {
    if (showSettingsModal) {
      setNewApiKey(apiKeyMode === 'byok' ? geminiApiKey : '');
      setKeySaveMsg(null);
    }
  }, [showSettingsModal]);

  useEffect(() => {
    if (token) {
      fetchUserProfile();
      fetchSettings();
    }
  }, [token]);

  useEffect(() => {
    if (user && token) {
      fetchDocuments();
      fetchPastStrategies();
    }
  }, [user, token]);

  useEffect(() => {
    if (user && token && activeTab === 'chat' && !activeWorkspaceDoc) {
      fetchChatHistory(null);
    }
  }, [user, token, activeTab, activeWorkspaceDoc]);

  useEffect(() => {
    if (chatScrollRef.current) {
      chatScrollRef.current.scrollTop = chatScrollRef.current.scrollHeight;
    }
  }, [chatMessages, chatLoading]);

  // ==========================================
  // AUTHENTICATION HANDLERS
  // ==========================================

  const applyUserExams = (userData) => {
    if (!userData) return;
    let exams = [];
    if (Array.isArray(userData.target_exams) && userData.target_exams.length > 0) {
      exams = normalizeExamSelection(userData.target_exams);
    } else if (userData.target_exam) {
      exams = normalizeExamSelection(String(userData.target_exam).split(','));
    }
    if (exams.length === 0) exams = [...DEFAULT_SELECTED_EXAMS];
    setSelectedExams(exams);
    setTargetExam(exams.join(', '));
    saveSelectedExamsToStorage(exams);
  };

  const persistSelectedExams = async (nextExams) => {
    const cleaned = normalizeExamSelection(nextExams);
    const finalExams = cleaned.length ? cleaned : [...DEFAULT_SELECTED_EXAMS];
    setSelectedExams(finalExams);
    setTargetExam(finalExams.join(', '));
    saveSelectedExamsToStorage(finalExams);
    setUser((prev) => prev ? {
      ...prev,
      target_exam: finalExams.join(', '),
      target_exams: finalExams
    } : prev);
    if (token) {
      try {
        await fetch('/api/user', {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json', ...authHeaders() },
          body: JSON.stringify({
            target_exams: finalExams,
            target_exam: finalExams.join(', ')
          })
        });
      } catch (e) {
        console.error(e);
      }
    }
  };

  const handleToggleExam = (exam) => {
    if (selectedExams.includes(exam)) {
      if (selectedExams.length <= 1) return;
      persistSelectedExams(selectedExams.filter((item) => item !== exam));
    } else {
      persistSelectedExams([...selectedExams, exam]);
    }
  };

  const handleToggleSignupExam = (exam) => {
    setSignupSelectedExams((prev) => {
      if (prev.includes(exam)) {
        if (prev.length <= 1) return prev;
        return prev.filter((item) => item !== exam);
      }
      return [...prev, exam];
    });
  };

  const handleApiKeyModeChange = (mode) => {
    setApiKeyMode(mode);
    try {
      localStorage.setItem(API_KEY_MODE_STORAGE_KEY, mode);
    } catch (e) {}
    if (mode === 'byok') {
      setNewApiKey(geminiApiKey || getStoredGeminiApiKey());
    } else {
      setNewApiKey('');
    }
    setKeySaveMsg(null);
  };

  const fetchUserProfile = async () => {
    try {
      const res = await fetch('/api/auth/me', { headers: authHeaders() });
      if (res.ok) {
        const data = await res.json();
        setUser(data.user);
        if (data.user.target_exam || data.user.target_exams) applyUserExams(data.user);
        if (data.user.preferred_model) {
          setSelectedModel(data.user.preferred_model);
          localStorage.setItem('gov_exam_selected_model', data.user.preferred_model);
        }
      } else {
        handleLogout();
      }
    } catch (e) {
      console.error(e);
      handleLogout();
    }
  };

  const handleLogin = async (e) => {
    if (e) e.preventDefault();
    setAuthLoading(true);
    setAuthError('');

    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: loginEmail, password: loginPassword })
      });
      const data = await res.json();
      if (res.ok) {
        localStorage.setItem('gov_exam_auth_token', data.token);
        setToken(data.token);
        setUser(data.user);
        if (data.user.target_exam || data.user.target_exams) applyUserExams(data.user);
        if (data.user.preferred_model) {
          setSelectedModel(data.user.preferred_model);
          localStorage.setItem('gov_exam_selected_model', data.user.preferred_model);
        }
      } else {
        setAuthError(data.detail || 'Sign in failed. Please check your email & password.');
      }
    } catch (err) {
      setAuthError('Connection error to examination portal.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleSignup = async (e) => {
    e.preventDefault();
    setAuthLoading(true);
    setAuthError('');

    try {
      const res = await fetch('/api/auth/signup', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: signupName,
          email: signupEmail,
          password: signupPassword,
          target_exam: signupSelectedExams[0] || DEFAULT_SELECTED_EXAMS[0],
          target_exams: signupSelectedExams
        })
      });
      const data = await res.json();
      if (res.ok) {
        localStorage.setItem('gov_exam_auth_token', data.token);
        setToken(data.token);
        setUser(data.user);
        applyUserExams(data.user);
      } else {
        setAuthError(data.detail || 'Registration could not be completed.');
      }
    } catch (err) {
      setAuthError('Connection error to examination portal.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = async () => {
    try {
      await fetch('/api/auth/logout', { method: 'POST', headers: authHeaders() });
    } catch (e) {}
    localStorage.removeItem('gov_exam_auth_token');
    setToken('');
    setUser(null);
    setDocuments([]);
    setPastStrategies([]);
    setStrategyResult(null);
    setActiveWorkspaceDoc(null);
  };

  const handleDemoLogin = () => {
    setLoginEmail('rahul.aspirant@examportal.in');
    setLoginPassword('DemoPassword123');
    setTimeout(() => {
      fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: 'rahul.aspirant@examportal.in', password: 'DemoPassword123' })
      })
      .then(res => res.json())
      .then(data => {
        if (data.token) {
          localStorage.setItem('gov_exam_auth_token', data.token);
          setToken(data.token);
          setUser(data.user);
          if (data.user?.target_exam || data.user?.target_exams) applyUserExams(data.user);
        }
      });
    }, 100);
  };

  // ==========================================
  // DATA FETCHING & API HANDLERS
  // ==========================================

  const fetchModels = async () => {
    try {
      const res = await fetch('/api/models');
      if (res.ok) {
        const data = await res.json();
        setAvailableModels(data.models || []);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleSelectModel = async (modelId) => {
    setSelectedModel(modelId);
    localStorage.setItem('gov_exam_selected_model', modelId);
    if (token) {
      try {
        await fetch('/api/user', {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json', ...authHeaders() },
          body: JSON.stringify({ preferred_model: modelId })
        });
      } catch (e) {
        console.error(e);
      }
    }
  };

  const fetchSettings = async () => {
    try {
      const res = await fetch('/api/settings/status', { headers: { ...getGeminiApiHeaders() } });
      if (res.ok) {
        const data = await res.json();
        setSettingsStatus(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchDocuments = async () => {
    setDocsLoading(true);
    try {
      const res = await fetch('/api/documents', { headers: authHeaders() });
      if (res.ok) {
        const data = await res.json();
        setDocuments(data.documents || []);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setDocsLoading(false);
    }
  };

  const fetchPastStrategies = async () => {
    try {
      const res = await fetch('/api/strategy/history', { headers: authHeaders() });
      if (res.ok) {
        const data = await res.json();
        setPastStrategies(data || []);
        if (data.length > 0 && !strategyResult) {
          setStrategyResult(data[0].strategy_markdown);
        }
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchWorkspacePdfs = async () => {
    try {
      const res = await fetch('/api/documents/workspace-available', { headers: authHeaders() });
      if (res.ok) {
        const data = await res.json();
        setAvailableWorkspacePdfs(data.available || []);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleGenerateStrategy = async () => {
    setStrategyLoading(true);
    try {
      const res = await fetch('/api/strategy/generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...authHeaders()
        },
        body: JSON.stringify({
          exam_name: targetExam,
          daily_hours: parseFloat(dailyHours),
          prep_level: prepLevel,
          model: selectedModel
        })
      });
      if (res.ok) {
        const data = await res.json();
        setStrategyResult(data.strategy_markdown);
        fetchPastStrategies();
      }
    } catch (e) {
      console.error(e);
    } finally {
      setStrategyLoading(false);
    }
  };

  const handleUploadSubmit = async (e) => {
    e.preventDefault();
    if (!uploadFile) return;

    setUploading(true);
    const cat = uploadCategory === 'Custom' ? customCategory : uploadCategory;
    const formData = new FormData();
    formData.append('file', uploadFile);
    formData.append('category', cat || 'High-Yield Notes');

    try {
      const res = await fetch('/api/documents/upload', {
        method: 'POST',
        headers: authHeaders(),
        body: formData
      });
      if (res.ok) {
        setShowUploadModal(false);
        setUploadFile(null);
        setCustomCategory('');
        fetchDocuments();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setUploading(false);
    }
  };

  const handleImportWorkspace = async (fullPath, suggestedCategory) => {
    setImportingPath(fullPath);
    const formData = new FormData();
    formData.append('full_path', fullPath);
    formData.append('category', suggestedCategory);

    try {
      const res = await fetch('/api/documents/import-workspace', {
        method: 'POST',
        headers: authHeaders(),
        body: formData
      });
      if (res.ok) {
        fetchDocuments();
        fetchWorkspacePdfs();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setImportingPath(null);
    }
  };

  const handleDeleteDocument = async (docId, filename) => {
    if (!window.confirm(`Remove '${filename}' from your Study Vault? This will delete the book and all its saved notes.`)) {
      return;
    }
    try {
      const res = await fetch(`/api/documents/${docId}`, {
        method: 'DELETE',
        headers: authHeaders()
      });
      if (res.ok) {
        if (activeWorkspaceDoc?.id === docId) {
          setActiveWorkspaceDoc(null);
        }
        fetchDocuments();
      }
    } catch (e) {
      console.error(e);
    }
  };

  // Chat History Fetcher & Resumer
  const fetchChatHistory = async (docId = null) => {
    try {
      const url = docId ? `/api/chat/history?document_id=${encodeURIComponent(docId)}` : '/api/chat/history';
      const res = await fetch(url, { headers: authHeaders() });
      if (res.ok) {
        const data = await res.json();
        if (data.messages && data.messages.length > 0) {
          setChatMessages(data.messages);
          return;
        }
      }
    } catch (e) {
      console.error(e);
    }
    // Default starter greeting if no prior conversation exists
    if (docId) {
      setChatMessages([
        {
          role: 'assistant',
          content: 'Hello! I am your AI Study Mentor for this book. Ask me any conceptual doubt, formula explanation, or exam-style question.',
          sources: []
        }
      ]);
    } else {
      setChatMessages([]);
    }
  };

  const handleClearChatHistory = async () => {
    if (!window.confirm('Clear conversation history?')) return;
    try {
      const docId = activeWorkspaceDoc?.id || null;
      const url = docId ? `/api/chat/history?document_id=${encodeURIComponent(docId)}` : '/api/chat/history';
      await fetch(url, { method: 'DELETE', headers: authHeaders() });
      fetchChatHistory(docId);
    } catch (e) {
      console.error(e);
    }
  };

  const handleOpenWorkspace = (doc) => {
    setActiveWorkspaceDoc(doc);
    setChatMode('document');
    fetchChatHistory(doc.id);
  };

  const handleSendMessage = async (customPrompt = null) => {
    const textToSend = customPrompt || chatInput;
    if (!textToSend.trim() || chatLoading) return;

    const userMsg = { role: 'user', content: textToSend };
    setChatMessages((prev) => [...prev, userMsg]);
    setChatInput('');
    setChatLoading(true);

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...authHeaders()
        },
        body: JSON.stringify({
          mode: chatMode,
          document_id: activeWorkspaceDoc?.id || null,
          category: selectedCategory === 'all' ? null : selectedCategory,
          query: textToSend,
          model: selectedModel
        })
      });

      if (res.ok) {
        const data = await res.json();
        setChatMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            content: data.answer,
            sources: data.sources || [],
            model: data.model,
            token_usage: data.token_usage
          }
        ]);
      }
    } catch (e) {
      setChatMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: 'Unable to reach your Faculty Mentor. Please verify server connection.',
          sources: []
        }
      ]);
    } finally {
      setChatLoading(false);
    }
  };

  const handleSaveApiKey = async (e) => {
    e.preventDefault();
    setKeySaveMsg(null);
    const trimmedKey = newApiKey.trim();

    if (apiKeyMode === 'byok') {
      if (!trimmedKey) {
        setKeySaveMsg({ type: 'error', text: 'Enter your Gemini API key to use BYOK mode.' });
        return;
      }
      setSavingKey(true);
      try {
        localStorage.setItem(GEMINI_API_KEY_STORAGE_KEY, trimmedKey);
        localStorage.setItem(API_KEY_MODE_STORAGE_KEY, 'byok');
        setGeminiApiKey(trimmedKey);
        setKeySaveMsg({ type: 'success', text: 'Personal Gemini API key saved locally. AI requests will use your key.' });
        await fetchSettings();
      } catch (err) {
        setKeySaveMsg({ type: 'error', text: 'Could not save key in browser storage.' });
      } finally {
        setSavingKey(false);
      }
      return;
    }

    setSavingKey(true);
    try {
      localStorage.setItem(API_KEY_MODE_STORAGE_KEY, 'cloud');
      if (!trimmedKey) {
        setKeySaveMsg({ type: 'success', text: 'Using Google Cloud AI (Default) server key.' });
        await fetchSettings();
        return;
      }
      const res = await fetch('/api/settings/api-key', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...authHeaders()
        },
        body: JSON.stringify({ api_key: trimmedKey })
      });
      const data = await res.json();
      if (res.ok) {
        setKeySaveMsg({ type: 'success', text: 'Server Gemini key updated! Google Cloud AI is active.' });
        await fetchSettings();
      } else {
        setKeySaveMsg({ type: 'error', text: data.detail || 'Could not validate key.' });
      }
    } catch (err) {
      setKeySaveMsg({ type: 'error', text: 'Connection error.' });
    } finally {
      setSavingKey(false);
    }
  };

  // User-Friendly Scholarly Category Labels
  const categories = ['all', 'Study Material', 'Question Bank', 'Previous Year Paper', 'Syllabus & Pattern'];
  const filteredDocs = documents.filter((d) => {
    const matchCat = selectedCategory === 'all' || d.category === selectedCategory;
    const matchSearch = !searchDocQuery || d.original_filename.toLowerCase().includes(searchDocQuery.toLowerCase());
    return matchCat && matchSearch;
  });
  const personalKeyActive = apiKeyMode === 'byok' && Boolean(geminiApiKey.trim());
  const aiConfigured = settingsStatus.gemini_api_configured || personalKeyActive;

  // ==========================================
  // 1. SCHOLARLY AUTHENTICATION PORTAL
  // ==========================================
  if (!token || !user) {
    return (
      <div className="min-h-screen bg-slate-950 flex flex-col justify-center items-center px-4 sm:px-6 lg:px-8 font-sans">
        <div className="max-w-md w-full space-y-6 bg-slate-900/95 p-8 rounded-3xl border border-slate-800 shadow-2xl backdrop-blur-md">
          {/* Portal Brand Header */}
          <div className="text-center">
            <div className="mx-auto w-12 h-12 bg-amber-500/10 border border-amber-500/30 rounded-2xl flex items-center justify-center text-amber-400 shadow-md mb-3">
              <GraduationCap className="w-7 h-7" />
            </div>
            <h2 className="text-xl font-bold text-slate-100 tracking-tight">Govt Exam Study Portal</h2>
            <p className="mt-1 text-xs text-amber-400 font-medium tracking-wide uppercase">
              Target All India Rank (AIR) • 24/7 Faculty Mentorship
            </p>
            <p className="mt-1 text-xs text-slate-400">
              Personalized Topper's Study Routines & Smart Digital Book Vault
            </p>
          </div>

          {/* Tab Selector */}
          <div className="grid grid-cols-2 p-1 bg-slate-950/80 rounded-xl border border-slate-800 text-xs font-semibold">
            <button
              onClick={() => { setAuthView('login'); setAuthError(''); }}
              className={`py-2 rounded-lg transition ${authView === 'login' ? 'bg-amber-500 text-slate-950 shadow-sm' : 'text-slate-400 hover:text-slate-200'}`}
            >
              Aspirant Sign In
            </button>
            <button
              onClick={() => { setAuthView('signup'); setAuthError(''); }}
              className={`py-2 rounded-lg transition ${authView === 'signup' ? 'bg-amber-500 text-slate-950 shadow-sm' : 'text-slate-400 hover:text-slate-200'}`}
            >
              Start Free Preparation
            </button>
          </div>

          {/* Error Message */}
          {authError && (
            <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center space-x-2">
              <AlertCircle className="w-4 h-4 shrink-0 text-rose-400" />
              <span>{authError}</span>
            </div>
          )}

          {/* SIGN IN FORM */}
          {authView === 'login' ? (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Registered Email</label>
                <div className="relative">
                  <Mail className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
                  <input
                    type="email"
                    required
                    value={loginEmail}
                    onChange={(e) => setLoginEmail(e.target.value)}
                    placeholder="aspirant@examportal.in"
                    className="w-full pl-9 pr-3.5 py-2.5 bg-slate-950/80 border border-slate-700/80 rounded-xl text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Password</label>
                <div className="relative">
                  <Lock className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
                  <input
                    type="password"
                    required
                    value={loginPassword}
                    onChange={(e) => setLoginPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full pl-9 pr-3.5 py-2.5 bg-slate-950/80 border border-slate-700/80 rounded-xl text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={authLoading}
                className="w-full py-2.5 px-4 bg-amber-500 text-slate-950 rounded-xl text-xs font-bold hover:bg-amber-400 disabled:opacity-50 shadow-md transition"
              >
                {authLoading ? 'Verifying Credentials...' : 'Enter Study Desk'}
              </button>

              <div className="pt-2 text-center">
                <button
                  type="button"
                  onClick={handleDemoLogin}
                  className="text-xs text-amber-400/90 hover:text-amber-300 font-medium underline"
                >
                  ⚡ Quick Demo Login (Aspirant Rahul • SEBI Grade A)
                </button>
              </div>
            </form>
          ) : (
            /* CREATE ACCOUNT FORM */
            <form onSubmit={handleSignup} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Aspirant Name</label>
                <div className="relative">
                  <User className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
                  <input
                    type="text"
                    required
                    value={signupName}
                    onChange={(e) => setSignupName(e.target.value)}
                    placeholder="e.g. Vikram Sharma"
                    className="w-full pl-9 pr-3.5 py-2.5 bg-slate-950/80 border border-slate-700/80 rounded-xl text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Email Address</label>
                <div className="relative">
                  <Mail className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
                  <input
                    type="email"
                    required
                    value={signupEmail}
                    onChange={(e) => setSignupEmail(e.target.value)}
                    placeholder="vikram@portal.in"
                    className="w-full pl-9 pr-3.5 py-2.5 bg-slate-950/80 border border-slate-700/80 rounded-xl text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5 flex items-center space-x-1">
                  <Target className="w-3.5 h-3.5 text-amber-400" />
                  <span>Target Examinations (Select one or more)</span>
                </label>
                <div className="flex flex-wrap gap-1.5 max-h-36 overflow-y-auto p-1">
                  {EXAM_OPTIONS.map((exam) => {
                    const active = signupSelectedExams.includes(exam);
                    return (
                      <button
                        key={exam}
                        type="button"
                        onClick={() => handleToggleSignupExam(exam)}
                        className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border transition ${
                          active
                            ? 'bg-amber-500 text-slate-950 border-amber-400'
                            : 'bg-slate-950/70 text-slate-300 border-slate-700 hover:border-amber-500/50'
                        }`}
                      >
                        {active ? '✓ ' : ''}{exam}
                      </button>
                    );
                  })}
                </div>
                <p className="mt-1 text-[10px] text-slate-500">
                  Selected: {signupSelectedExams.join(' • ')}
                </p>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Password</label>
                <div className="relative">
                  <Lock className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={signupPassword}
                    onChange={(e) => setSignupPassword(e.target.value)}
                    placeholder="Create a secure password"
                    className="w-full pl-9 pr-3.5 py-2.5 bg-slate-950/80 border border-slate-700/80 rounded-xl text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={authLoading}
                className="w-full py-2.5 px-4 bg-amber-500 text-slate-950 rounded-xl text-xs font-bold hover:bg-amber-400 disabled:opacity-50 shadow-md transition"
              >
                {authLoading ? 'Setting up Your Desk...' : 'Create Aspirant Profile & Start'}
              </button>
            </form>
          )}

          <div className="pt-2 text-center text-[11px] text-slate-500">
            🎓 Dedicated to ambitious aspirants aiming for final merit selection.
          </div>
        </div>
      </div>
    );
  }

  // ==========================================
  // 2. MAIN SCHOLARLY DESK (AUTHENTICATED)
  // ==========================================
  return (
    <div className="flex h-screen bg-[#fcfbf9] font-sans text-slate-900 overflow-hidden">
      {/* SIDEBAR NAVIGATION */}
      <aside className="w-64 bg-slate-950 text-slate-200 flex flex-col justify-between shrink-0 shadow-2xl border-r border-slate-800">
        <div>
          {/* Logo & Header */}
          <div className="p-5 border-b border-slate-800/80 flex items-center space-x-3">
            <div className="p-2 bg-amber-500/10 border border-amber-500/30 rounded-xl text-amber-400">
              <GraduationCap className="w-5 h-5" />
            </div>
            <div>
              <h1 className="font-bold text-slate-100 tracking-wide text-sm">Govt Exam Study Portal</h1>
              <p className="text-[11px] text-amber-400/90 font-medium">Topper's Study Platform</p>
            </div>
          </div>

          {/* User Target Card with Logout */}
          <div className="p-4 mx-3 my-3 bg-slate-900/90 rounded-2xl border border-slate-800 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-[10px] uppercase tracking-wider text-amber-400 font-semibold flex items-center space-x-1">
                  <Flame className="w-3 h-3 text-amber-400" />
                  <span>Aspiring Officer</span>
                </span>
                <button
                  onClick={handleLogout}
                  className="text-slate-400 hover:text-rose-400 p-1 transition"
                  title="Sign Out"
                >
                  <LogOut className="w-3.5 h-3.5" />
                </button>
              </div>
              <div className="font-semibold text-slate-100 text-sm mt-1 truncate">{user.name}</div>
              <div className="text-[11px] text-slate-400 truncate">{user.email}</div>
              <div className="mt-2.5 inline-flex items-center space-x-1 px-2.5 py-1 rounded-lg text-[10px] font-semibold bg-amber-400/10 text-amber-300 border border-amber-400/20 max-w-full">
                <Target className="w-3 h-3 shrink-0" />
                <span className="truncate">
                  {selectedExams.length > 1
                    ? `${selectedExams.length} Exams: ${selectedExams.join(' • ')}`
                    : (selectedExams[0] || user.target_exam)}
                </span>
              </div>
            </div>
          </div>

          {/* Nav Links */}
          <nav className="p-3 space-y-1">
            <button
              onClick={() => { setActiveTab('strategy'); setActiveWorkspaceDoc(null); }}
              className={`w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-xs font-semibold transition-all ${
                activeTab === 'strategy' && !activeWorkspaceDoc
                  ? 'bg-amber-500 text-slate-950 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
              }`}
            >
              <Award className="w-4 h-4" />
              <span>Topper's Strategy Blueprint</span>
            </button>

            <button
              onClick={() => { setActiveTab('library'); setActiveWorkspaceDoc(null); }}
              className={`w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-xs font-semibold transition-all ${
                activeTab === 'library' && !activeWorkspaceDoc
                  ? 'bg-amber-500 text-slate-950 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
              }`}
            >
              <BookOpen className="w-4 h-4" />
              <span>Study Vault & Solved PYQs</span>
              <span className="ml-auto text-xs px-2 py-0.5 rounded-full bg-slate-800 text-amber-400 font-mono">
                {documents.length}
              </span>
            </button>

            <button
              onClick={() => { setActiveTab('flashcards'); setActiveWorkspaceDoc(null); }}
              className={`w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-xs font-semibold transition-all ${
                activeTab === 'flashcards' && !activeWorkspaceDoc
                  ? 'bg-amber-500 text-slate-950 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
              }`}
            >
              <Layers className="w-4 h-4" />
              <span>Active Recall Flashcards</span>
            </button>

            <button
              onClick={() => { setActiveTab('quiz'); setActiveWorkspaceDoc(null); }}
              className={`w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-xs font-semibold transition-all ${
                activeTab === 'quiz' && !activeWorkspaceDoc
                  ? 'bg-amber-500 text-slate-950 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
              }`}
            >
              <FileQuestion className="w-4 h-4" />
              <span>Mock Exam & CBT Simulator</span>
            </button>

            <button
              onClick={() => { setActiveTab('planner'); setActiveWorkspaceDoc(null); }}
              className={`w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-xs font-semibold transition-all ${
                activeTab === 'planner' && !activeWorkspaceDoc
                  ? 'bg-amber-500 text-slate-950 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
              }`}
            >
              <CheckSquare className="w-4 h-4" />
              <span>Daily Study Planner</span>
            </button>

            <button
              onClick={() => { setActiveTab('chat'); setActiveWorkspaceDoc(null); setChatMode('general'); fetchChatHistory(null); }}
              className={`w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-xs font-semibold transition-all ${
                activeTab === 'chat' && !activeWorkspaceDoc
                  ? 'bg-amber-500 text-slate-950 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
              }`}
            >
              <Bot className="w-4 h-4" />
              <span>24/7 Faculty Mentor</span>
            </button>
          </nav>
        </div>

        {/* System & Gemini Key Indicator */}
        <div className="p-4 border-t border-slate-800/80 text-xs">
          <div className="flex items-center justify-between text-slate-400">
            <span className="flex items-center space-x-1.5">
              <span className={`w-2 h-2 rounded-full ${aiConfigured ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'}`} />
              <span className="text-[11px] font-medium text-slate-300">
                {personalKeyActive ? 'My Gemini Key (BYOK)' : 'AI Faculty Engine'}
              </span>
            </span>
            <button
              onClick={() => setShowSettingsModal(true)}
              className="font-mono text-[11px] text-amber-400 hover:text-amber-300 underline"
            >
              Settings
            </button>
          </div>
          <div className="mt-1 text-[11px] text-slate-500">
            {personalKeyActive ? 'Personal Gemini API Key Active' : 'Personalized Aspirant Vault Active'}
          </div>
        </div>
      </aside>

      {/* MAIN CONTENT AREA */}
      <main className="flex-1 flex flex-col overflow-hidden bg-[#fcfbf9]">
        {/* TOP BAR */}
        <header className="h-14 bg-white border-b border-amber-900/10 px-6 flex items-center justify-between shrink-0 shadow-xs">
          <div className="flex items-center space-x-3">
            {activeWorkspaceDoc ? (
              <button
                onClick={() => setActiveWorkspaceDoc(null)}
                className="flex items-center space-x-1.5 text-xs font-semibold text-slate-700 hover:text-amber-600 transition"
              >
                <ArrowLeft className="w-4 h-4" />
                <span>Return to Study Vault</span>
              </button>
            ) : (
              <div className="flex items-center space-x-2 text-sm font-bold text-slate-800">
                {activeTab === 'strategy' && <span>🎯 Strategic All India Rank (AIR) Preparation Blueprint</span>}
                {activeTab === 'library' && <span>📚 My Digital Study Vault ({documents.length} Books & Solved Papers)</span>}
                {activeTab === 'flashcards' && <span>🗂️ Active Recall Flashcards & Leitner Spaced Repetition</span>}
                {activeTab === 'quiz' && <span>📝 Timed CBT Mock Examination & Previous Year Questions</span>}
                {activeTab === 'planner' && <span>🎯 Daily Revision Planner, Habit Streak & Focus Desk</span>}
                {activeTab === 'chat' && <span>🎓 Personal Examination Faculty Mentor & Doubt Solver</span>}
              </div>
            )}
          </div>

          <div className="flex items-center space-x-3">
            {/* AI Model Selector Dropdown */}
            <div className="relative">
              <button
                onClick={() => setShowModelDropdown(!showModelDropdown)}
                className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border border-amber-300 text-xs font-semibold text-slate-800 bg-amber-50/70 hover:bg-amber-100/70 transition shadow-2xs"
                title="Select AI Model"
              >
                <Cpu className="w-3.5 h-3.5 text-amber-600" />
                <span className="font-bold">
                  {availableModels.find(m => m.id === selectedModel)?.name || 'Gemini 2.5 Flash'}
                </span>
                <span className="text-[10px] px-1.5 py-0.2 rounded bg-white/90 text-amber-900 border border-amber-200 font-semibold">
                  {availableModels.find(m => m.id === selectedModel)?.badge || 'Fast'}
                </span>
                <ChevronDown className="w-3 h-3 text-slate-500" />
              </button>

              {showModelDropdown && (
                <div className="absolute right-0 mt-2 w-80 bg-white border border-slate-200 rounded-2xl shadow-2xl z-50 p-2 space-y-1">
                  <div className="px-3 py-1.5 text-[11px] font-bold text-slate-500 uppercase tracking-wider flex items-center justify-between border-b border-slate-100">
                    <span>Active AI Engine</span>
                    <span className="text-[10px] text-amber-600 font-semibold">Token-Optimized</span>
                  </div>
                  <div className="max-h-72 overflow-y-auto space-y-1 pt-1">
                    {availableModels.map((m) => (
                      <button
                        key={m.id}
                        onClick={() => {
                          handleSelectModel(m.id);
                          setShowModelDropdown(false);
                        }}
                        className={`w-full text-left p-2.5 rounded-xl transition flex flex-col ${
                          selectedModel === m.id
                            ? 'bg-amber-500/10 border border-amber-500/40 text-amber-950 font-medium'
                            : 'hover:bg-slate-50 text-slate-700'
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-bold text-slate-900">{m.name}</span>
                          <span className={`text-[10px] px-2 py-0.5 rounded-full font-semibold ${
                            m.id === 'offline-curriculum'
                              ? 'bg-emerald-100 text-emerald-800'
                              : 'bg-amber-100 text-amber-900'
                          }`}>
                            {m.badge}
                          </span>
                        </div>
                        <span className="text-[11px] text-slate-500 mt-0.5 leading-snug">{m.description}</span>
                        <div className="mt-1.5 flex items-center space-x-2 text-[10px]">
                          <span className="text-amber-700 font-semibold">⚡ {m.token_efficiency}</span>
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <button
              onClick={() => setShowSettingsModal(true)}
              className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border border-slate-200 text-xs font-medium text-slate-700 bg-white hover:bg-slate-50 transition"
              title="Mentor Settings"
            >
              <Settings className="w-3.5 h-3.5 text-slate-600" />
              <span>Mentor Settings</span>
            </button>

            {activeTab === 'library' && !activeWorkspaceDoc && (
              <>
                <button
                  onClick={() => { setShowWorkspaceModal(true); fetchWorkspacePdfs(); }}
                  className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border border-amber-200 text-xs font-semibold text-amber-900 bg-amber-50/60 hover:bg-amber-100/60 transition"
                >
                  <FolderPlus className="w-3.5 h-3.5 text-amber-600" />
                  <span>Curated Question Banks & Notes</span>
                </button>
                <button
                  onClick={() => setShowUploadModal(true)}
                  className="inline-flex items-center space-x-1.5 px-3.5 py-1.5 rounded-lg bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 shadow-xs transition"
                >
                  <UploadCloud className="w-3.5 h-3.5" />
                  <span>Add Book to Vault</span>
                </button>
              </>
            )}

            <button
              onClick={handleLogout}
              className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg border border-rose-200 text-rose-600 text-xs font-medium hover:bg-rose-50 transition"
              title="Sign Out"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span>Sign Out</span>
            </button>
          </div>
        </header>

        {/* WORKSPACE VIEW (SPLIT SCREEN IF DOCUMENT OPENED) */}
        {activeWorkspaceDoc ? (
          <div className="flex-1 flex overflow-hidden">
            {/* Left: Native PDF Viewer */}
            <div className="w-1/2 h-full border-r border-slate-200 bg-slate-100 flex flex-col">
              <div className="h-10 bg-white border-b border-slate-200 px-4 flex items-center justify-between text-xs font-semibold text-slate-700 shrink-0">
                <span className="truncate max-w-[50%] flex items-center space-x-1.5">
                  <BookMarked className="w-3.5 h-3.5 text-amber-600 shrink-0" />
                  <span className="truncate">{activeWorkspaceDoc.original_filename}</span>
                </span>
                <div className="flex items-center space-x-2">
                  {activeWorkspaceDoc.toc && activeWorkspaceDoc.toc.length > 0 && (
                    <button
                      onClick={() => setShowTocDrawer(!showTocDrawer)}
                      className="text-[10px] px-2 py-0.5 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold flex items-center space-x-1 border border-slate-200"
                      title="View PyMuPDF Table of Contents"
                    >
                      <List className="w-3 h-3 text-amber-600" />
                      <span>{activeWorkspaceDoc.toc.length} Chapters</span>
                    </button>
                  )}
                  <span className="text-amber-800 bg-amber-50 border border-amber-200 px-2 py-0.5 rounded text-[10px] font-semibold">
                    {activeWorkspaceDoc.category}
                  </span>
                </div>
              </div>
              {showTocDrawer && activeWorkspaceDoc.toc && activeWorkspaceDoc.toc.length > 0 && (
                <div className="bg-amber-50/90 border-b border-amber-200 p-2.5 max-h-40 overflow-y-auto text-xs space-y-1">
                  <div className="font-bold text-[10px] uppercase tracking-wider text-amber-900 mb-1 flex items-center justify-between">
                    <span>PyMuPDF Detected Chapters & Sections:</span>
                    <button onClick={() => setShowTocDrawer(false)} className="text-slate-400 hover:text-slate-600">
                      <X className="w-3 h-3" />
                    </button>
                  </div>
                  {activeWorkspaceDoc.toc.map((t, idx) => (
                    <div
                      key={idx}
                      onClick={() => handleSendMessage(`Explain key exam concepts and formulas from Chapter: ${t.title}`)}
                      className="cursor-pointer hover:bg-amber-100/70 p-1 rounded flex items-center justify-between text-[11px] text-slate-800 transition"
                      title="Click to ask about this chapter"
                    >
                      <span className="truncate pr-2">• {t.title}</span>
                      <span className="text-[10px] text-amber-800 font-mono shrink-0">Page {t.page}</span>
                    </div>
                  ))}
                </div>
              )}
              <div className="flex-1 w-full h-full relative">
                <iframe
                  src={`/api/documents/${activeWorkspaceDoc.id}/raw?token=${encodeURIComponent(token)}`}
                  className="w-full h-full border-none"
                  title="Reading Desk"
                />
              </div>
            </div>

            {/* Right: Quick Summary + Dedicated RAG Chat */}
            <div className="w-1/2 h-full flex flex-col bg-white">
              {/* Quick Summary Header */}
              <div className="p-4 border-b border-amber-900/10 bg-amber-50/40 shrink-0">
                <div className="flex items-center space-x-2 text-xs font-bold text-amber-900 uppercase tracking-wider mb-1">
                  <Sparkles className="w-3.5 h-3.5 text-amber-600" />
                  <span>High-Yield Chapter Digest & Core Takeaways</span>
                </div>
                <div className="text-xs text-slate-700 leading-relaxed whitespace-pre-line bg-white p-3.5 rounded-xl border border-amber-900/10 shadow-xs max-h-36 overflow-y-auto">
                  {activeWorkspaceDoc.summary || 'Analyzing chapter contents...'}
                </div>
              </div>

              {/* Workspace Chat Header & Reset */}
              <div className="px-4 py-2 border-b border-amber-900/10 bg-white flex items-center justify-between text-xs shrink-0">
                <div className="flex items-center space-x-1.5 text-slate-700 font-semibold">
                  <Bot className="w-3.5 h-3.5 text-amber-600" />
                  <span>Chapter Q&A • Chat History Auto-Saved</span>
                </div>
                {chatMessages.length > 1 && (
                  <button
                    onClick={handleClearChatHistory}
                    className="text-[11px] text-slate-400 hover:text-rose-600 flex items-center space-x-1 transition"
                    title="Clear Discussion History"
                  >
                    <Trash2 className="w-3 h-3" />
                    <span>Reset Chat</span>
                  </button>
                )}
              </div>

              {/* RAG Chat Messages */}
              <div ref={chatScrollRef} className="flex-1 p-4 overflow-y-auto space-y-3 bg-[#fcfbf9]/60">
                {chatMessages.map((msg, i) => (
                  <div
                    key={i}
                    className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
                  >
                    <div
                      className={`max-w-[85%] rounded-2xl px-4 py-3 text-xs leading-relaxed ${
                        msg.role === 'user'
                          ? 'bg-slate-900 text-white rounded-br-none shadow-xs'
                          : 'bg-white text-slate-800 border border-amber-900/10 rounded-bl-none shadow-xs'
                      }`}
                    >
                      <div className="whitespace-pre-line">{msg.content}</div>
                      {msg.sources && msg.sources.length > 0 && (
                        <div className="mt-2.5 pt-2 border-t border-slate-100 flex flex-wrap gap-1.5">
                          <span className="text-[10px] text-amber-700 font-bold">Verified References:</span>
                          {msg.sources.map((s, idx) => (
                            <span
                              key={idx}
                              className="text-[10px] px-2 py-0.5 rounded-md bg-amber-50 text-amber-900 border border-amber-200 font-semibold"
                            >
                              Page {s.page}
                            </span>
                          ))}
                        </div>
                      )}
                      {msg.role === 'assistant' && (
                        <div className="mt-2 pt-1.5 border-t border-slate-100 flex items-center justify-between text-[10px] text-slate-400">
                          <span className="font-semibold text-amber-700">
                            {msg.model || 'Gemini 2.5 Flash'}
                          </span>
                          {msg.token_usage?.total_tokens > 0 ? (
                            <span className="inline-flex items-center space-x-1 text-slate-600 bg-slate-50 px-1.5 py-0.5 rounded border border-slate-200">
                              <span>⚡</span>
                              <span>{msg.token_usage.total_tokens} tokens</span>
                            </span>
                          ) : msg.token_usage?.saved ? (
                            <span className="inline-flex items-center space-x-1 text-emerald-700 bg-emerald-50 px-1.5 py-0.5 rounded border border-emerald-200">
                              <span>⚡ 0 cloud tokens (Offline)</span>
                            </span>
                          ) : null}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                {chatLoading && (
                  <div className="flex items-center space-x-2 text-xs text-amber-800 p-2">
                    <span className="animate-spin w-3.5 h-3.5 border-2 border-amber-600 border-t-transparent rounded-full" />
                    <span>Faculty Mentor is examining the reference book...</span>
                  </div>
                )}
              </div>

              {/* Starter Chips */}
              <div className="px-4 py-2 bg-white border-t border-slate-100 flex items-center space-x-2 overflow-x-auto text-xs shrink-0">
                <button
                  onClick={() => handleSendMessage('Explain the top 3 core high-yield concepts in this book')}
                  className="px-3 py-1 rounded-full bg-amber-50 hover:bg-amber-100 text-amber-900 text-[11px] font-semibold border border-amber-200 whitespace-nowrap transition"
                >
                  ⭐ Top 3 Core Concepts
                </button>
                <button
                  onClick={() => handleSendMessage('What are typical tricky exam questions and MCQs asked from this material?')}
                  className="px-3 py-1 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-800 text-[11px] font-medium whitespace-nowrap transition"
                >
                  🎯 Exam Traps & Tricky MCQs
                </button>
                <button
                  onClick={() => handleSendMessage('Provide a concise rapid revision formula and definition sheet based on this material')}
                  className="px-3 py-1 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-800 text-[11px] font-medium whitespace-nowrap transition"
                >
                  ⚡ Rapid Revision Cheat Sheet
                </button>
              </div>

              {/* Chat Input Bar */}
              <div className="p-3 bg-white border-t border-slate-200 shrink-0">
                <form
                  onSubmit={(e) => { e.preventDefault(); handleSendMessage(); }}
                  className="flex items-center space-x-2"
                >
                  <input
                    type="text"
                    value={chatInput}
                    onChange={(e) => setChatInput(e.target.value)}
                    placeholder="Ask your Mentor anything from this reference book..."
                    className="flex-1 px-4 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs focus:outline-none focus:ring-1 focus:ring-amber-500 focus:bg-white transition"
                  />
                  <button
                    type="submit"
                    disabled={chatLoading || !chatInput.trim()}
                    className="p-2 bg-slate-900 text-white rounded-xl hover:bg-slate-800 disabled:opacity-50 transition"
                  >
                    <Send className="w-4 h-4" />
                  </button>
                </form>
              </div>
            </div>
          </div>
        ) : (
          /* REGULAR TABS (STRATEGY, LIBRARY, GENERAL CHAT) */
          <div className="flex-1 overflow-y-auto p-8">
            {/* 1. TOUGHEST TOPPER'S STRATEGY VIEW */}
            {activeTab === 'strategy' && (
              <div className="max-w-5xl mx-auto space-y-6">
                {/* Motivation Banner */}
                <div className="p-4 bg-gradient-to-r from-amber-500/10 via-amber-500/5 to-transparent border-l-4 border-amber-500 rounded-r-2xl">
                  <div className="text-xs font-bold text-amber-900 uppercase tracking-wide flex items-center space-x-1.5">
                    <Flame className="w-4 h-4 text-amber-600" />
                    <span>Aspirant's Daily Creed</span>
                  </div>
                  <p className="mt-1 text-xs text-slate-700 italic">
                    "Success in competitive examinations is not about studying 15 hours one day; it is about studying 5 disciplined hours every single day without fail."
                  </p>
                </div>

                {/* Strategy Generator Card */}
                <div className="bg-white rounded-2xl border border-amber-900/10 p-6 shadow-xs">
                  <h2 className="text-base font-bold text-slate-900 mb-1 flex items-center space-x-2">
                    <Award className="w-5 h-5 text-amber-500" />
                    <span>Topper's Strategic Roadmap & Daily Routine Generator</span>
                  </h2>
                  <p className="text-xs text-slate-500 mb-5">
                    Calibrated for competitive exams to ensure syllabus coverage, active question bank drilling, and timely revision cycles.
                  </p>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                    <div>
                      <label className="block text-xs font-semibold text-slate-700 mb-1.5 flex items-center space-x-1">
                        <Target className="w-3.5 h-3.5 text-amber-600" />
                        <span>Target Examinations (Multi-Select)</span>
                      </label>
                      <div className="flex flex-wrap gap-1.5 max-h-28 overflow-y-auto p-1 border border-slate-200 rounded-xl bg-slate-50/60">
                        {EXAM_OPTIONS.map((exam) => {
                          const active = selectedExams.includes(exam);
                          return (
                            <button
                              key={exam}
                              type="button"
                              onClick={() => handleToggleExam(exam)}
                              className={`px-2.5 py-1 rounded-full text-[10px] font-semibold border transition ${
                                active
                                  ? 'bg-slate-900 text-white border-slate-900'
                                  : 'bg-white text-slate-600 border-slate-200 hover:border-amber-400'
                              }`}
                            >
                              {active ? '✓ ' : ''}{exam}
                            </button>
                          );
                        })}
                      </div>
                      <input
                        type="text"
                        value={targetExam}
                        onChange={(e) => setTargetExam(e.target.value)}
                        placeholder="e.g. SEBI Grade A, UPSC CSE, SBI SCO, SSC CGL"
                        className="mt-2 w-full px-3.5 py-2 border border-slate-300 rounded-xl text-xs focus:ring-1 focus:ring-amber-500 focus:outline-none"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                        Daily Study Hours Commitment: <span className="font-bold text-amber-600">{dailyHours} Hours/Day</span>
                      </label>
                      <input
                        type="range"
                        min="2"
                        max="10"
                        step="0.5"
                        value={dailyHours}
                        onChange={(e) => setDailyHours(e.target.value)}
                        className="w-full mt-2 accent-amber-500"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-700 mb-1.5">Current Stage of Preparation</label>
                      <select
                        value={prepLevel}
                        onChange={(e) => setPrepLevel(e.target.value)}
                        className="w-full px-3.5 py-2.5 border border-slate-300 rounded-xl text-xs focus:ring-1 focus:ring-amber-500 focus:outline-none bg-white font-medium"
                      >
                        <option value="Beginner">Beginner (Starting syllabus from Day 1)</option>
                        <option value="Intermediate">Intermediate (Theory studied, focusing on MCQs & Revision)</option>
                        <option value="Advanced">Advanced (Final revision, high-volume mocks & rank push)</option>
                      </select>
                    </div>
                  </div>

                  <div className="mt-6 flex justify-end">
                    <button
                      onClick={handleGenerateStrategy}
                      disabled={strategyLoading}
                      className="inline-flex items-center space-x-2 px-6 py-2.5 rounded-xl bg-slate-900 text-white text-xs font-bold hover:bg-slate-800 disabled:opacity-50 shadow-md transition"
                    >
                      {strategyLoading ? (
                        <>
                          <span className="animate-spin w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full" />
                          <span>Synthesizing Strategy Blueprint...</span>
                        </>
                      ) : (
                        <>
                          <Sparkles className="w-4 h-4 text-amber-400" />
                          <span>Generate AIR Strategy Blueprint</span>
                        </>
                      )}
                    </button>
                  </div>
                </div>

                {/* Strategy Result Display */}
                {strategyResult && (
                  <div className="bg-white rounded-2xl border border-amber-900/10 p-8 shadow-xs">
                    <div className="prose prose-slate max-w-none text-xs leading-relaxed whitespace-pre-line text-slate-800 font-sans">
                      {strategyResult}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* 2. RESOURCE LIBRARY (STUDY VAULT) */}
            {activeTab === 'library' && (
              <div className="max-w-6xl mx-auto space-y-6">
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div className="flex items-center space-x-2 overflow-x-auto">
                    {categories.map((cat) => (
                      <button
                        key={cat}
                        onClick={() => setSelectedCategory(cat)}
                        className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold transition ${
                          selectedCategory === cat
                            ? 'bg-slate-900 text-white shadow-xs'
                            : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
                        }`}
                      >
                        {cat === 'all' ? 'All My Study Vault' : cat}
                      </button>
                    ))}
                  </div>

                  <div className="relative w-full md:w-64">
                    <Search className="w-3.5 h-3.5 absolute left-3 top-3 text-slate-400" />
                    <input
                      type="text"
                      value={searchDocQuery}
                      onChange={(e) => setSearchDocQuery(e.target.value)}
                      placeholder="Search books, notes, PYQs..."
                      className="w-full pl-9 pr-3.5 py-1.5 bg-white border border-slate-200 rounded-xl text-xs focus:ring-1 focus:ring-amber-500 focus:outline-none"
                    />
                  </div>
                </div>

                {docsLoading ? (
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                    {[1, 2, 3].map((n) => (
                      <div key={n} className="h-48 bg-slate-200 animate-pulse rounded-2xl" />
                    ))}
                  </div>
                ) : filteredDocs.length === 0 ? (
                  <div className="text-center py-16 bg-white rounded-2xl border border-amber-900/10 p-8 shadow-xs">
                    <BookOpen className="w-10 h-10 text-amber-500/60 mx-auto mb-3" />
                    <h3 className="text-sm font-bold text-slate-800">Your Study Vault is currently empty</h3>
                    <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
                      Add reference books, notes, or import curated question banks above to start interactive reading and doubt solving.
                    </p>
                  </div>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                    {filteredDocs.map((doc) => (
                      <div
                        key={doc.id}
                        className="bg-white rounded-2xl border border-amber-900/10 p-5 shadow-xs flex flex-col justify-between hover:shadow-md hover:border-amber-500/40 transition"
                      >
                        <div>
                          <div className="flex items-start justify-between">
                            <span className="inline-flex px-2.5 py-0.5 rounded-md text-[10px] font-bold bg-amber-50 text-amber-900 border border-amber-200">
                              {doc.category}
                            </span>
                            <button
                              onClick={() => handleDeleteDocument(doc.id, doc.original_filename)}
                              className="text-slate-400 hover:text-rose-600 transition p-1"
                              title="Remove from My Vault"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>

                          <h4 className="font-bold text-slate-900 text-sm mt-3 line-clamp-2" title={doc.original_filename}>
                            {doc.original_filename}
                          </h4>

                          <p className="text-xs text-slate-500 mt-2 line-clamp-3 leading-relaxed">
                            {doc.summary ? doc.summary.replace(/[*#]/g, '') : 'Ready on your reading desk for instant concept lookup.'}
                          </p>
                        </div>

                        <div className="mt-5 pt-3 border-t border-slate-100 flex flex-col space-y-2">
                          <div className="flex items-center justify-between text-[11px] text-slate-500 font-mono">
                            <span>{doc.page_count} Pages • {(doc.file_size / 1024).toFixed(0)} KB</span>
                            {doc.chunk_count > 0 && (
                              <span className="text-amber-700 font-semibold bg-amber-50 px-1.5 py-0.5 rounded border border-amber-200">
                                {doc.chunk_count} Chunks
                              </span>
                            )}
                          </div>
                          {doc.toc && doc.toc.length > 0 && (
                            <div className="text-[10px] text-slate-600 truncate flex items-center space-x-1">
                              <List className="w-3 h-3 text-amber-600 shrink-0" />
                              <span className="truncate">{doc.toc.length} Chapters indexed via PyMuPDF</span>
                            </div>
                          )}
                          <div className="flex items-center justify-between pt-1">
                            <span className="text-[10px] text-emerald-700 font-semibold flex items-center space-x-1">
                              <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                              <span>ChromaDB Vectorized</span>
                            </span>
                            <button
                              onClick={() => handleOpenWorkspace(doc)}
                              className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 transition shadow-xs"
                            >
                              <span>Open Reading Desk</span>
                              <ChevronRight className="w-3 h-3" />
                            </button>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* 3. ACTIVE RECALL FLASHCARDS (LEITNER SPACED REPETITION) */}
            {activeTab === 'flashcards' && (
              <FlashcardsDeck documents={documents} token={token} />
            )}

            {/* 4. CBT MOCK EXAM SIMULATOR & PYQ ASSESSMENT */}
            {activeTab === 'quiz' && (
              <MockExamSimulator documents={documents} token={token} targetExam={targetExam} />
            )}

            {/* 5. DAILY STUDY PLANNER & DISCIPLINE TRACKER */}
            {activeTab === 'planner' && (
              <DailyPlanner token={token} targetExam={targetExam} />
            )}

            {/* 6. 24/7 FACULTY MENTOR */}
            {activeTab === 'chat' && (
              <div className="max-w-4xl mx-auto h-[calc(100vh-140px)] flex flex-col bg-white rounded-2xl border border-amber-900/10 shadow-xs overflow-hidden">
                <div className="p-4 border-b border-amber-900/10 bg-amber-50/30 flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <Bot className="w-5 h-5 text-amber-600" />
                    <div>
                      <div className="text-xs font-bold text-slate-900">Senior Faculty Exam Mentor</div>
                      <div className="text-[10px] text-slate-500">Ask any conceptual doubt, subject weightage question, or revision tip</div>
                    </div>
                  </div>
                  <div className="flex items-center space-x-2">
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 font-mono flex items-center space-x-1 border border-slate-200">
                      <Cpu className="w-3 h-3 text-amber-600" />
                      <span>{availableModels.find(m => m.id === selectedModel)?.name || 'Gemini 2.5 Flash'}</span>
                    </span>
                    <span className="text-[11px] font-semibold text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full border border-emerald-200">
                      Faculty Online
                    </span>
                    {chatMessages.length > 0 && (
                      <button
                        onClick={handleClearChatHistory}
                        className="text-[11px] text-slate-400 hover:text-rose-600 flex items-center space-x-1 transition px-2 py-1 rounded-lg border border-slate-200 hover:border-rose-200"
                        title="Clear Discussion History"
                      >
                        <Trash2 className="w-3 h-3" />
                        <span>Reset Chat</span>
                      </button>
                    )}
                  </div>
                </div>

                <div ref={chatScrollRef} className="flex-1 p-5 overflow-y-auto space-y-4 bg-[#fcfbf9]/40">
                  {chatMessages.length === 0 ? (
                    <div className="text-center py-16 text-slate-400 space-y-2">
                      <GraduationCap className="w-10 h-10 mx-auto text-amber-500/50" />
                      <p className="text-xs text-slate-700 font-bold">Have a doubt in your syllabus or preparation strategy?</p>
                      <p className="text-xs text-slate-500 max-w-sm mx-auto">
                        Ask your Faculty Mentor about high-weightage topics, time management, or tricky exam concepts.
                      </p>
                    </div>
                  ) : (
                    chatMessages.map((msg, i) => (
                      <div
                        key={i}
                        className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
                      >
                        <div
                          className={`max-w-[80%] rounded-2xl px-4 py-3 text-xs leading-relaxed ${
                            msg.role === 'user'
                              ? 'bg-slate-900 text-white rounded-br-none shadow-xs'
                              : 'bg-white text-slate-800 border border-amber-900/10 rounded-bl-none shadow-xs'
                          }`}
                        >
                          <div className="whitespace-pre-line">{msg.content}</div>
                          {msg.role === 'assistant' && (
                            <div className="mt-2 pt-1.5 border-t border-slate-100 flex items-center justify-between text-[10px] text-slate-400">
                              <span className="font-semibold text-amber-700">
                                {msg.model || 'Gemini 2.5 Flash'}
                              </span>
                              {msg.token_usage?.total_tokens > 0 ? (
                                <span className="inline-flex items-center space-x-1 text-slate-600 bg-slate-50 px-1.5 py-0.5 rounded border border-slate-200">
                                  <span>⚡</span>
                                  <span>{msg.token_usage.total_tokens} tokens</span>
                                </span>
                              ) : msg.token_usage?.saved ? (
                                <span className="inline-flex items-center space-x-1 text-emerald-700 bg-emerald-50 px-1.5 py-0.5 rounded border border-emerald-200">
                                  <span>⚡ 0 cloud tokens (Offline)</span>
                                </span>
                              ) : null}
                            </div>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                  {chatLoading && (
                    <div className="flex items-center space-x-2 text-xs text-amber-800 p-2">
                      <span className="animate-spin w-3.5 h-3.5 border-2 border-amber-600 border-t-transparent rounded-full" />
                      <span>Faculty Mentor is formulating the answer...</span>
                    </div>
                  )}
                </div>

                <div className="p-4 bg-white border-t border-slate-200">
                  <form
                    onSubmit={(e) => { e.preventDefault(); handleSendMessage(); }}
                    className="flex items-center space-x-2"
                  >
                    <input
                      type="text"
                      value={chatInput}
                      onChange={(e) => setChatInput(e.target.value)}
                      placeholder="Ask your Mentor about exam patterns, subject doubts, or daily schedules..."
                      className="flex-1 px-4 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs focus:ring-1 focus:ring-amber-500 focus:bg-white focus:outline-none transition"
                    />
                    <button
                      type="submit"
                      disabled={chatLoading || !chatInput.trim()}
                      className="px-5 py-2.5 bg-slate-900 text-white rounded-xl text-xs font-bold hover:bg-slate-800 disabled:opacity-50 transition shadow-xs"
                    >
                      <Send className="w-4 h-4" />
                    </button>
                  </form>
                </div>
              </div>
            )}
          </div>
        )}
      </main>

      {/* UPLOAD MODAL */}
      {showUploadModal && (
        <div className="fixed inset-0 bg-slate-950/60 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-3xl border border-slate-200 p-6 max-w-md w-full shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h3 className="text-sm font-bold text-slate-900">Add Book or Notes to Study Vault</h3>
              <button onClick={() => setShowUploadModal(false)} className="text-slate-400 hover:text-slate-600">
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleUploadSubmit} className="mt-4 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Select PDF File</label>
                <input
                  type="file"
                  accept="application/pdf"
                  required
                  onChange={(e) => setUploadFile(e.target.files[0])}
                  className="w-full text-xs text-slate-500 file:mr-3 file:py-2 file:px-3 file:rounded-xl file:border-0 file:text-xs file:font-bold file:bg-amber-50 file:text-amber-900 hover:file:bg-amber-100"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Material Category</label>
                <select
                  value={uploadCategory}
                  onChange={(e) => setUploadCategory(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-xl text-xs bg-white font-medium"
                >
                  <option value="Study Material">Study Material & Theory Notes</option>
                  <option value="Question Bank">Question Bank & Sectional MCQs</option>
                  <option value="Previous Year Paper">Previous Year Solved Papers (PYQs)</option>
                  <option value="Syllabus & Pattern">Official Syllabus & Guidelines</option>
                  <option value="Custom">Custom Category...</option>
                </select>
              </div>

              {uploadCategory === 'Custom' && (
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Custom Category Name</label>
                  <input
                    type="text"
                    required
                    value={customCategory}
                    onChange={(e) => setCustomCategory(e.target.value)}
                    placeholder="e.g. Current Affairs, Interview Notes"
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl text-xs"
                  />
                </div>
              )}

              <div className="pt-2 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setShowUploadModal(false)}
                  className="px-3.5 py-2 border border-slate-200 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={uploading || !uploadFile}
                  className="px-5 py-2 bg-slate-900 text-white rounded-xl text-xs font-bold hover:bg-slate-800 disabled:opacity-50"
                >
                  {uploading ? 'Analyzing & Indexing...' : 'Add to My Vault'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* CURATED STUDY MATERIAL SCANNER MODAL */}
      {showWorkspaceModal && (
        <div className="fixed inset-0 bg-slate-950/60 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-3xl border border-slate-200 p-6 max-w-2xl w-full shadow-2xl flex flex-col max-h-[80vh]">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div>
                <h3 className="text-sm font-bold text-slate-900">Curated Study Materials & Question Banks ({availableWorkspacePdfs.length})</h3>
                <p className="text-xs text-slate-500">Add standard university lecture notes and question banks to your personal vault with 1 click.</p>
              </div>
              <button onClick={() => setShowWorkspaceModal(false)} className="text-slate-400 hover:text-slate-600">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="mt-4 flex-1 overflow-y-auto space-y-2 pr-1">
              {availableWorkspacePdfs.map((pdf, idx) => (
                <div
                  key={idx}
                  className="p-3 bg-slate-50 rounded-2xl border border-slate-200 flex items-center justify-between hover:bg-amber-50/40 hover:border-amber-200 transition"
                >
                  <div className="min-w-0 pr-3">
                    <div className="font-bold text-xs text-slate-800 truncate" title={pdf.filename}>
                      {pdf.filename}
                    </div>
                    <div className="text-[11px] text-slate-500 mt-0.5 truncate">
                      {pdf.suggested_category} • {pdf.size_kb} KB
                    </div>
                  </div>
                  <button
                    onClick={() => handleImportWorkspace(pdf.full_path, pdf.suggested_category)}
                    disabled={importingPath === pdf.full_path}
                    className="shrink-0 px-3.5 py-1.5 bg-slate-900 text-white rounded-xl text-xs font-bold hover:bg-slate-800 disabled:opacity-50 transition"
                  >
                    {importingPath === pdf.full_path ? 'Adding...' : 'Add to Vault'}
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* SETTINGS / API KEY MODAL */}
      {showSettingsModal && (
        <div className="fixed inset-0 bg-slate-950/60 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-3xl border border-slate-200 p-6 max-w-md w-full shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div className="flex items-center space-x-2">
                <Settings className="w-4 h-4 text-amber-600" />
                <h3 className="text-sm font-bold text-slate-900">AI Faculty Mentor Settings</h3>
              </div>
              <button onClick={() => setShowSettingsModal(false)} className="text-slate-400 hover:text-slate-600">
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleSaveApiKey} className="mt-4 space-y-4 max-h-[75vh] overflow-y-auto pr-1">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Preferred AI Model & Reasoning Engine</label>
                <select
                  value={selectedModel}
                  onChange={(e) => handleSelectModel(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-xl text-xs bg-white font-medium focus:ring-1 focus:ring-amber-500 focus:outline-none"
                >
                  {availableModels.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.name} ({m.badge}) - {m.token_efficiency}
                    </option>
                  ))}
                </select>
                <p className="mt-1 text-[11px] text-slate-500">
                  Switching models dynamically tunes token budget and explanation granularity.
                </p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Target Examinations (Multi-Select)</label>
                <div className="flex flex-wrap gap-1.5 max-h-28 overflow-y-auto p-1 border border-slate-200 rounded-xl bg-slate-50/60">
                  {EXAM_OPTIONS.map((exam) => {
                    const active = selectedExams.includes(exam);
                    return (
                      <button
                        key={exam}
                        type="button"
                        onClick={() => handleToggleExam(exam)}
                        className={`px-2.5 py-1 rounded-full text-[10px] font-semibold border transition ${
                          active
                            ? 'bg-slate-900 text-white border-slate-900'
                            : 'bg-white text-slate-600 border-slate-200 hover:border-amber-400'
                        }`}
                      >
                        {active ? '✓ ' : ''}{exam}
                      </button>
                    );
                  })}
                </div>
                <p className="mt-1 text-[11px] text-slate-500">
                  {selectedExams.length} selected: {selectedExams.join(', ')}
                </p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">AI Provider & Gemini API Key</label>
                <div className="grid grid-cols-2 gap-2 p-1 bg-slate-100 rounded-xl border border-slate-200">
                  <button
                    type="button"
                    onClick={() => handleApiKeyModeChange('cloud')}
                    className={`px-2 py-2 rounded-lg text-[11px] font-bold transition ${
                      apiKeyMode === 'cloud'
                        ? 'bg-white text-slate-900 shadow-xs border border-slate-200'
                        : 'text-slate-500 hover:text-slate-700'
                    }`}
                  >
                    Google Cloud AI (Default)
                  </button>
                  <button
                    type="button"
                    onClick={() => handleApiKeyModeChange('byok')}
                    className={`px-2 py-2 rounded-lg text-[11px] font-bold transition ${
                      apiKeyMode === 'byok'
                        ? 'bg-amber-500 text-slate-950 shadow-xs border border-amber-400'
                        : 'text-slate-500 hover:text-slate-700'
                    }`}
                  >
                    My Gemini API Key
                  </button>
                </div>
                <p className="mt-1.5 text-[11px] text-slate-500">
                  {apiKeyMode === 'byok'
                    ? 'Bring Your Own Key (BYOK): your key is stored only in this browser localStorage and sent as the X-Gemini-Api-Key header on AI requests.'
                    : 'Uses the server/Google Cloud AI key (GEMINI_API_KEY). No personal key is sent from this browser.'}
                </p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  {apiKeyMode === 'byok' ? 'Your Gemini API Key (Stored Locally)' : 'Server Gemini API Key (Optional Override)'}
                </label>
                <input
                  type="password"
                  value={newApiKey}
                  onChange={(e) => setNewApiKey(e.target.value)}
                  placeholder={apiKeyMode === 'byok' ? 'Paste your Gemini API key (BYOK)...' : 'Paste server Gemini API key (optional)...'}
                  className="w-full px-3 py-2 border border-slate-300 rounded-xl text-xs font-mono focus:ring-1 focus:ring-amber-500 focus:outline-none"
                />
                <p className="mt-1 text-[11px] text-slate-500">
                  Get a free key at{' '}
                  <a
                    href="https://aistudio.google.com/apikey"
                    target="_blank"
                    rel="noreferrer"
                    className="text-amber-600 underline font-semibold"
                  >
                    Google AI Studio
                  </a>. In BYOK mode your key stays in localStorage; absent a key, the server falls back to Google Cloud AI.
                </p>
              </div>

              <div className="p-3 bg-slate-50 rounded-2xl border border-slate-200 text-xs text-slate-600 space-y-1">
                <div className="font-semibold text-slate-800">Faculty Engine Status:</div>
                <div className="flex items-center space-x-2">
                  <span className={`w-2 h-2 rounded-full ${aiConfigured ? 'bg-emerald-500' : 'bg-amber-500'}`} />
                  <span>
                    {personalKeyActive
                      ? 'Personal Gemini API Key Active (BYOK)'
                      : aiConfigured
                        ? 'Google Cloud AI Faculty Active'
                        : 'Offline Curriculum Knowledge Base Active'}
                  </span>
                </div>
                {personalKeyActive && (
                  <div className="text-[11px] font-mono text-slate-500">
                    Stored locally: {geminiApiKey.slice(0, 6)}...{geminiApiKey.slice(-4)}
                  </div>
                )}
                {!personalKeyActive && settingsStatus.masked_key && (
                  <div className="text-[11px] font-mono text-slate-500">Key: {settingsStatus.masked_key}</div>
                )}
                {!personalKeyActive && settingsStatus.server_key_configured && (
                  <div className="text-[11px] text-emerald-700">Server/Google Cloud AI key configured</div>
                )}
              </div>

              {keySaveMsg && (
                <div className={`p-3 rounded-xl text-xs ${keySaveMsg.type === 'success' ? 'bg-emerald-50 text-emerald-800 border border-emerald-200' : 'bg-rose-50 text-rose-800 border border-rose-200'}`}>
                  {keySaveMsg.text}
                </div>
              )}

              <div className="pt-2 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setShowSettingsModal(false)}
                  className="px-3.5 py-2 border border-slate-200 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingKey || (apiKeyMode === 'byok' && !newApiKey.trim())}
                  className="px-5 py-2 bg-slate-900 text-white rounded-xl text-xs font-bold hover:bg-slate-800 disabled:opacity-50"
                >
                  {savingKey ? 'Saving...' : apiKeyMode === 'byok' ? 'Save My Key (BYOK)' : 'Save & Activate'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
