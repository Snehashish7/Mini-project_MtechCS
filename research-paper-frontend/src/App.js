import React, { useState, useEffect } from 'react';
import { Upload, FileText, Users, Mail, Loader2, AlertCircle, CheckCircle, Clock, XCircle, LogOut, Eye, Plus, Send, UserCheck } from 'lucide-react';

// API Base URL
const API_URL = 'http://localhost:5000/api';

// Auth Context
const AuthContext = React.createContext(null);

function App() {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (token) {
      fetch(`${API_URL}/auth/me`, {
        headers: { 'Authorization': `Bearer ${token}` }
      })
        .then(res => {
          if (!res.ok) throw new Error('Auth failed');
          return res.json();
        })
        .then(data => {
          console.log('User data:', data);
          if (data && data.id) {
            setUser(data);
          } else {
            throw new Error('Invalid user data');
          }
          setLoading(false);
        })
        .catch((err) => {
          console.error('Auth error:', err);
          localStorage.removeItem('token');
          setToken(null);
          setUser(null);
          setLoading(false);
        });
    } else {
      setLoading(false);
    }
  }, [token]);

  const login = (newToken, userData) => {
    localStorage.setItem('token', newToken);
    setToken(newToken);
    setUser(userData);
  };

  const logout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100">
        <Loader2 className="w-8 h-8 animate-spin text-indigo-600" />
      </div>
    );
  }

  return (
    <AuthContext.Provider value={{ user, token, login, logout }}>
      {!user ? <AuthPage /> : <Dashboard />}
    </AuthContext.Provider>
  );
}

// ==================== AUTH PAGE ====================

function AuthPage() {
  const { login } = React.useContext(AuthContext);
  const [isLogin, setIsLogin] = useState(true);
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    name: '',
    role: 'student'
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    setLoading(true);
    setError('');

    try {
      const endpoint = isLogin ? '/auth/login' : '/auth/register';
      const res = await fetch(`${API_URL}${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.error || 'Authentication failed');
      }

      login(data.access_token, data.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center p-6">
      <div className="bg-white rounded-lg shadow-xl p-8 w-full max-w-md">
        <h1 className="text-3xl font-bold text-center mb-2 text-gray-800">
          PhD Review System
        </h1>
        <p className="text-center text-gray-600 mb-6">
          {isLogin ? 'Sign in to your account' : 'Create a new account'}
        </p>

        <div className="space-y-4">
          {!isLogin && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Name</label>
              <input
                type="text"
                required
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              />
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
            <input
              type="email"
              required
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              value={formData.email}
              onChange={(e) => setFormData({ ...formData, email: e.target.value })}
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Password</label>
            <input
              type="password"
              required
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              value={formData.password}
              onChange={(e) => setFormData({ ...formData, password: e.target.value })}
            />
          </div>

          {!isLogin && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Role</label>
              <select
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500"
                value={formData.role}
                onChange={(e) => setFormData({ ...formData, role: e.target.value })}
              >
                <option value="student">Student</option>
                <option value="committee">PhD Committee</option>
              </select>
            </div>
          )}

          {error && (
            <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-600">
              {error}
            </div>
          )}

          <button
            onClick={handleSubmit}
            disabled={loading}
            className="w-full bg-indigo-600 text-white py-3 rounded-lg font-semibold hover:bg-indigo-700 disabled:bg-gray-300 transition-all"
          >
            {loading ? <Loader2 className="w-5 h-5 animate-spin mx-auto" /> : (isLogin ? 'Sign In' : 'Sign Up')}
          </button>
        </div>

        <p className="mt-4 text-center text-sm text-gray-600">
          {isLogin ? "Don't have an account? " : "Already have an account? "}
          <button
            onClick={() => setIsLogin(!isLogin)}
            className="text-indigo-600 hover:text-indigo-700 font-semibold"
          >
            {isLogin ? 'Sign Up' : 'Sign In'}
          </button>
        </p>
      </div>
    </div>
  );
}

// ==================== DASHBOARD ====================

function Dashboard() {
  const { user, logout } = React.useContext(AuthContext);

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <nav className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-6 py-4 flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-800">PhD Review System</h1>
            <p className="text-sm text-gray-600">
              Welcome, {user?.name || user?.email || 'User'} ({user?.role || 'unknown'})
            </p>
          </div>
          <button
            onClick={logout}
            className="flex items-center px-4 py-2 bg-red-50 text-red-600 rounded-lg hover:bg-red-100 transition-all"
          >
            <LogOut className="w-4 h-4 mr-2" />
            Logout
          </button>
        </div>
      </nav>

      <div className="max-w-7xl mx-auto p-6">
        {user.role === 'student' && <StudentDashboard />}
        {user.role === 'committee' && <CommitteeDashboard />}
      </div>
    </div>
  );
}

// ==================== STUDENT DASHBOARD ====================

function StudentDashboard() {
  const { token } = React.useContext(AuthContext);
  const [papers, setPapers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploadMode, setUploadMode] = useState(false);

  useEffect(() => {
    fetchPapers();
  }, []);

  const fetchPapers = async () => {
    try {
      const res = await fetch(`${API_URL}/student/papers`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await res.json();
      setPapers(data.papers || []);
    } catch (err) {
      console.error(err);
      setPapers([]);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <div className="flex justify-center p-12"><Loader2 className="w-8 h-8 animate-spin text-indigo-600" /></div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-2xl font-bold text-gray-800">My Papers</h2>
        <button
          onClick={() => setUploadMode(!uploadMode)}
          className="flex items-center px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700"
        >
          <Plus className="w-4 h-4 mr-2" />
          Upload New Paper
        </button>
      </div>

      {uploadMode && <PaperUpload onSuccess={() => { setUploadMode(false); fetchPapers(); }} />}

      {papers.length === 0 ? (
        <div className="bg-white rounded-lg shadow p-12 text-center">
          <FileText className="w-16 h-16 text-gray-300 mx-auto mb-4" />
          <p className="text-gray-600">No papers uploaded yet</p>
        </div>
      ) : (
        <div className="space-y-4">
          {papers.map(paper => (
            <PaperCard key={paper.id} paper={paper} />
          ))}
        </div>
      )}
    </div>
  );
}

function PaperUpload({ onSuccess }) {
  const { token } = React.useContext(AuthContext);
  const [file, setFile] = useState(null);
  const [title, setTitle] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleUpload = async () => {
    if (!file || !title) {
      setError('Please provide both title and file');
      return;
    }

    setLoading(true);
    setError('');

    const formData = new FormData();
    formData.append('file', file);
    formData.append('title', title);

    try {
      const res = await fetch(`${API_URL}/papers/upload`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` },
        body: formData
      });

      const data = await res.json();

      if (!res.ok) throw new Error(data.error || 'Upload failed');

      onSuccess();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <h3 className="text-xl font-bold text-gray-800 mb-4">Upload Paper</h3>
      
      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Paper Title</label>
          <input
            type="text"
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Enter thesis title"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">PDF File</label>
          <input
            type="file"
            accept=".pdf,.txt,.docx"
            onChange={(e) => setFile(e.target.files[0])}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg"
          />
        </div>

        {error && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-600">
            {error}
          </div>
        )}

        <button
          onClick={handleUpload}
          disabled={loading}
          className="w-full bg-indigo-600 text-white py-3 rounded-lg font-semibold hover:bg-indigo-700 disabled:bg-gray-300"
        >
          {loading ? <Loader2 className="w-5 h-5 animate-spin mx-auto" /> : 'Upload & Analyze'}
        </button>
      </div>
    </div>
  );
}

function PaperCard({ paper }) {
  const getStatusColor = (status) => {
    switch (status) {
      case 'Submitted': return 'bg-blue-100 text-blue-800';
      case 'Under Review': return 'bg-yellow-100 text-yellow-800';
      case 'Reviews Complete': return 'bg-green-100 text-green-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <div className="flex justify-between items-start mb-3">
        <div>
          <h3 className="text-xl font-semibold text-gray-800">{paper.title}</h3>
          <p className="text-sm text-gray-600 mt-1">{paper.research_field}</p>
        </div>
        <span className={`px-3 py-1 rounded-full text-sm font-medium ${getStatusColor(paper.status)}`}>
          {paper.status}
        </span>
      </div>
      <p className="text-sm text-gray-500">
        Uploaded: {new Date(paper.uploaded_at).toLocaleDateString()}
      </p>
    </div>
  );
}

// ==================== COMMITTEE DASHBOARD ====================

function CommitteeDashboard() {
  const { token } = React.useContext(AuthContext);
  const [papers, setPapers] = useState([]);
  const [selectedPaper, setSelectedPaper] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchPapers();
  }, []);

  const fetchPapers = async () => {
    console.log('Fetching papers with token:', token);
    try {
      const res = await fetch(`${API_URL}/committee/papers`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      console.log('Response status:', res.status);
      const data = await res.json();
      console.log('Response data:', data);
      
      // Handle both success and error cases
      if (data.papers) {
        setPapers(data.papers);
        setError('');
      } else if (data.error) {
        setPapers([]);
        setError(data.error);
      } else {
        setPapers([]);
        setError('Unexpected response format');
      }
    } catch (err) {
      console.error('Fetch error:', err);
      setPapers([]);
      setError('Failed to connect to server');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <div className="flex justify-center p-12"><Loader2 className="w-8 h-8 animate-spin text-indigo-600" /></div>;
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-6">
        <div className="flex items-center">
          <AlertCircle className="w-5 h-5 text-red-600 mr-2" />
          <p className="text-red-600">{error}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-gray-800">All Papers</h2>

      {papers.length === 0 ? (
        <div className="bg-white rounded-lg shadow p-12 text-center">
          <FileText className="w-16 h-16 text-gray-300 mx-auto mb-4" />
          <p className="text-gray-600">No papers submitted yet</p>
        </div>
      ) : (
        <div className="space-y-4">
          {papers.map(paper => (
            <CommitteePaperCard
              key={paper.id}
              paper={paper}
              onSelect={() => setSelectedPaper(paper)}
            />
          ))}
        </div>
      )}

      {selectedPaper && (
        <ExpertSelection
          paper={selectedPaper}
          onClose={() => setSelectedPaper(null)}
          onSuccess={fetchPapers}
        />
      )}
    </div>
  );
}

function CommitteePaperCard({ paper, onSelect }) {
  const getStatusColor = (status) => {
    switch (status) {
      case 'Submitted': return 'bg-blue-100 text-blue-800';
      case 'Under Review': return 'bg-yellow-100 text-yellow-800';
      case 'Reviews Complete': return 'bg-green-100 text-green-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <div className="flex justify-between items-start mb-4">
        <div>
          <h3 className="text-xl font-semibold text-gray-800">{paper.title}</h3>
          <p className="text-sm text-gray-600 mt-1">{paper.research_field}</p>
          <p className="text-sm text-gray-500 mt-1">Student: {paper.student}</p>
        </div>
        <span className={`px-3 py-1 rounded-full text-sm font-medium ${getStatusColor(paper.status)}`}>
          {paper.status}
        </span>
      </div>

      {paper.review_requests && paper.review_requests.length > 0 && (
        <div className="mt-4 space-y-2">
          <h4 className="text-sm font-semibold text-gray-700">Review Requests:</h4>
          {paper.review_requests.map((req, idx) => (
            <div key={idx} className="flex items-center justify-between text-sm bg-gray-50 p-2 rounded">
              <span className="text-gray-700">{req.expert_name}</span>
              <span className={`px-2 py-1 rounded text-xs font-medium ${
                req.status === 'Accepted' ? 'bg-green-100 text-green-800' :
                req.status === 'Rejected' ? 'bg-red-100 text-red-800' :
                req.status === 'Email Sent' ? 'bg-blue-100 text-blue-800' :
                'bg-gray-100 text-gray-800'
              }`}>
                {req.status} {req.email_sent_count > 0 && `(${req.email_sent_count} emails)`}
              </span>
            </div>
          ))}
        </div>
      )}

      {paper.status === 'Submitted' && (
        <button
          onClick={onSelect}
          className="mt-4 w-full bg-indigo-600 text-white py-2 rounded-lg hover:bg-indigo-700 flex items-center justify-center"
        >
          <Users className="w-4 h-4 mr-2" />
          Select Reviewers
        </button>
      )}
    </div>
  );
}

function ExpertSelection({ paper, onClose, onSuccess }) {
  const { token } = React.useContext(AuthContext);
  const [experts, setExperts] = useState([]);
  const [selectedExperts, setSelectedExperts] = useState([]);
  const [newExpert, setNewExpert] = useState({ name: '', email: '' });
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);

  useEffect(() => {
    fetchExperts();
  }, []);

  const fetchExperts = async () => {
    try {
      const res = await fetch(`${API_URL}/papers/${paper.id}/experts`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await res.json();
      setExperts((data.experts || []).filter(e => e.email && e.email !== 'Not found'));
    } catch (err) {
      console.error(err);
      setExperts([]);
    } finally {
      setLoading(false);
    }
  };

  const handleAddExpert = async () => {
    if (!newExpert.name || !newExpert.email) return;

    try {
      const res = await fetch(`${API_URL}/papers/${paper.id}/experts/add`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(newExpert)
      });

      if (res.ok) {
        setNewExpert({ name: '', email: '' });
        fetchExperts();
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleSendRequests = async () => {
    if (selectedExperts.length !== 3) {
      alert('Please select exactly 3 experts');
      return;
    }

    setSending(true);
    try {
      const res = await fetch(`${API_URL}/papers/${paper.id}/send-requests`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ expert_ids: selectedExperts })
      });

      if (res.ok) {
        onSuccess();
        onClose();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setSending(false);
    }
  };

  const toggleExpert = (id) => {
    setSelectedExperts(prev =>
      prev.includes(id) ? prev.filter(e => e !== id) : [...prev, id]
    );
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-6 z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
        <div className="sticky top-0 bg-white border-b p-6">
          <div className="flex justify-between items-center">
            <div>
              <h2 className="text-2xl font-bold text-gray-800">Select Reviewers</h2>
              <p className="text-sm text-gray-600">{paper.title}</p>
            </div>
            <button onClick={onClose} className="text-gray-500 hover:text-gray-700">
              <XCircle className="w-6 h-6" />
            </button>
          </div>
        </div>

        <div className="p-6 space-y-6">
          <div className="bg-indigo-50 p-4 rounded-lg">
            <h3 className="font-semibold text-gray-800 mb-3">Add Custom Expert</h3>
            <div className="flex gap-2">
              <input
                type="text"
                placeholder="Expert Name"
                className="flex-1 px-3 py-2 border rounded-lg"
                value={newExpert.name}
                onChange={(e) => setNewExpert({ ...newExpert, name: e.target.value })}
              />
              <input
                type="email"
                placeholder="Email Address"
                className="flex-1 px-3 py-2 border rounded-lg"
                value={newExpert.email}
                onChange={(e) => setNewExpert({ ...newExpert, email: e.target.value })}
              />
              <button
                onClick={handleAddExpert}
                className="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700"
              >
                <Plus className="w-5 h-5" />
              </button>
            </div>
          </div>

          <div>
            <h3 className="font-semibold text-gray-800 mb-3">
              Available Experts (Select exactly 3)
            </h3>
            {loading ? (
              <div className="flex justify-center p-6">
                <Loader2 className="w-6 h-6 animate-spin text-indigo-600" />
              </div>
            ) : experts.length === 0 ? (
              <p className="text-gray-500 text-center py-6">No experts found. Add custom experts above.</p>
            ) : (
              <div className="space-y-2">
                {experts.map(expert => (
                  <label
                    key={expert.id}
                    className={`flex items-center p-4 border-2 rounded-lg cursor-pointer transition-all ${
                      selectedExperts.includes(expert.id)
                        ? 'border-indigo-600 bg-indigo-50'
                        : 'border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={selectedExperts.includes(expert.id)}
                      onChange={() => toggleExpert(expert.id)}
                      disabled={!selectedExperts.includes(expert.id) && selectedExperts.length >= 3}
                      className="w-5 h-5 text-indigo-600 rounded"
                    />
                    <div className="ml-3 flex-1">
                      <p className="font-medium text-gray-800">{expert.name}</p>
                      <p className="text-sm text-gray-600">{expert.email}</p>
                      {expert.is_manual && (
                        <span className="inline-block mt-1 px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded">
                          Manually Added
                        </span>
                      )}
                    </div>
                  </label>
                ))}
              </div>
            )}
          </div>

          <button
            onClick={handleSendRequests}
            disabled={selectedExperts.length !== 3 || sending}
            className="w-full bg-indigo-600 text-white py-3 rounded-lg font-semibold hover:bg-indigo-700 disabled:bg-gray-300 flex items-center justify-center"
          >
            {sending ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              <>
                <Send className="w-5 h-5 mr-2" />
                Send Review Requests ({selectedExperts.length}/3 selected)
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

export default App;