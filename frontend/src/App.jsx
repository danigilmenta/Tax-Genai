import React, { useState, useEffect } from 'react';
import { Sparkles, Loader2, Lock, Mail, User } from 'lucide-react';
import { api } from './utils/api';
import ChatInterface from './components/ChatInterface';
import ProfileSummary from './components/ProfileSummary';
import TaxComparison from './components/TaxComparison';

export default function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState(null);
  const [profile, setProfile] = useState(null);
  const [calculations, setCalculations] = useState(null);
  const [activeSessionId, setActiveSessionId] = useState("default");
  
  // Auth screen forms
  const [authMode, setAuthMode] = useState("login"); // "login" or "register"
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [authError, setAuthError] = useState("");
  const [loading, setLoading] = useState(false);
  const [initializing, setInitializing] = useState(true);

  // Check login state on mount
  useEffect(() => {
    checkAuth();
  }, []);

  const checkAuth = async () => {
    const token = localStorage.getItem("tax_token");
    if (!token) {
      setInitializing(false);
      return;
    }
    try {
      const userData = await api.getMe();
      setUser(userData);
      setIsAuthenticated(true);
      await loadDashboardData();
    } catch (err) {
      console.warn("Auth check failed, logging out", err);
      api.logout();
    } finally {
      setInitializing(false);
    }
  };

  const loadDashboardData = async () => {
    try {
      // Load or create default session
      await api.createSession("default");
      setActiveSessionId("default");

      // Load Profile
      const prof = await api.getProfile();
      setProfile(prof);

      // Load calculations if gross salary is already filled
      if (prof && prof.gross_salary > 0) {
        const calcs = await api.calculateTax();
        setCalculations(calcs);
      }
    } catch (err) {
      console.error("Error loading dashboard details", err);
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    setAuthError("");
    try {
      await api.login(email, password);
      const userData = await api.getMe();
      setUser(userData);
      setIsAuthenticated(true);
      setEmail("");
      setPassword("");
      await loadDashboardData();
    } catch (err) {
      setAuthError(err.message || "Invalid credentials. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setLoading(true);
    setAuthError("");
    try {
      await api.register(email, password, fullName);
      // Automatically log in
      await api.login(email, password);
      const userData = await api.getMe();
      setUser(userData);
      setIsAuthenticated(true);
      setEmail("");
      setPassword("");
      setFullName("");
      await loadDashboardData();
    } catch (err) {
      setAuthError(err.message || "Registration failed. Try using another email.");
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    api.logout();
    setIsAuthenticated(false);
    setUser(null);
    setProfile(null);
    setCalculations(null);
  };

  if (initializing) {
    return (
      <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '16px' }}>
        <Loader2 size={36} className="animate-spin" style={{ color: 'var(--primary)' }} />
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Initializing AI Tax Planning System...</p>
      </div>
    );
  }

  // --- RENDERING AUTHENTICATION FLOWS ---
  if (!isAuthenticated) {
    return (
      <div className="container" style={{ justifyContent: 'center', alignItems: 'center' }}>
        <div className="glass-card auth-wrapper">
          <div className="auth-header">
            <div style={{ fontSize: '2.5rem', marginBottom: '8px' }}>🪙</div>
            <h2>AI Tax Advisor</h2>
            <p>Compare tax regimes and maximize savings in India</p>
          </div>

          {authError && (
            <div style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid var(--danger)', color: 'var(--danger)', padding: '12px', borderRadius: '8px', marginBottom: '16px', fontSize: '0.88rem', textAlign: 'center' }}>
              {authError}
            </div>
          )}

          {authMode === "login" ? (
            <form onSubmit={handleLogin} className="auth-form">
              <div className="profile-form-group">
                <label className="profile-label">Email Address</label>
                <div style={{ position: 'relative' }}>
                  <Mail size={16} style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                  <input 
                    type="email" 
                    className="input-field" 
                    placeholder="name@example.com" 
                    value={email} 
                    onChange={e => setEmail(e.target.value)} 
                    required 
                    style={{ paddingLeft: '40px' }}
                  />
                </div>
              </div>
              
              <div className="profile-form-group">
                <label className="profile-label">Password</label>
                <div style={{ position: 'relative' }}>
                  <Lock size={16} style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                  <input 
                    type="password" 
                    className="input-field" 
                    placeholder="••••••••" 
                    value={password} 
                    onChange={e => setPassword(e.target.value)} 
                    required 
                    style={{ paddingLeft: '40px' }}
                  />
                </div>
              </div>

              <button type="submit" className="btn-primary" disabled={loading} style={{ marginTop: '8px' }}>
                {loading ? <Loader2 size={16} className="animate-spin" style={{ margin: 'auto' }} /> : "Sign In"}
              </button>
            </form>
          ) : (
            <form onSubmit={handleRegister} className="auth-form">
              <div className="profile-form-group">
                <label className="profile-label">Full Name</label>
                <div style={{ position: 'relative' }}>
                  <User size={16} style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                  <input 
                    type="text" 
                    className="input-field" 
                    placeholder="Rahul Sharma" 
                    value={fullName} 
                    onChange={e => setFullName(e.target.value)} 
                    required 
                    style={{ paddingLeft: '40px' }}
                  />
                </div>
              </div>

              <div className="profile-form-group">
                <label className="profile-label">Email Address</label>
                <div style={{ position: 'relative' }}>
                  <Mail size={16} style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                  <input 
                    type="email" 
                    className="input-field" 
                    placeholder="rahul@example.com" 
                    value={email} 
                    onChange={e => setEmail(e.target.value)} 
                    required 
                    style={{ paddingLeft: '40px' }}
                  />
                </div>
              </div>
              
              <div className="profile-form-group">
                <label className="profile-label">Password</label>
                <div style={{ position: 'relative' }}>
                  <Lock size={16} style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                  <input 
                    type="password" 
                    className="input-field" 
                    placeholder="Minimum 6 characters" 
                    value={password} 
                    onChange={e => setPassword(e.target.value)} 
                    required 
                    style={{ paddingLeft: '40px' }}
                  />
                </div>
              </div>

              <button type="submit" className="btn-primary" disabled={loading} style={{ marginTop: '8px' }}>
                {loading ? <Loader2 size={16} className="animate-spin" style={{ margin: 'auto' }} /> : "Create Account"}
              </button>
            </form>
          )}

          <div className="auth-footer">
            {authMode === "login" ? (
              <span>
                New to the platform?{" "}
                <span className="auth-link" onClick={() => { setAuthMode("register"); setAuthError(""); }}>
                  Create an account
                </span>
              </span>
            ) : (
              <span>
                Already have an account?{" "}
                <span className="auth-link" onClick={() => { setAuthMode("login"); setAuthError(""); }}>
                  Sign in
                </span>
              </span>
            )}
          </div>
        </div>
      </div>
    );
  }

  // --- RENDERING APPLICATION DASHBOARD ---
  return (
    <div className="container">
      {/* Navbar Banner */}
      <header className="glass-card app-header">
        <div className="app-title-group">
          <span className="app-logo">🪙</span>
          <div>
            <h1>AI Tax Planning Advisor</h1>
            <p style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>Indian Income Tax Slabs FY 2025-26 Comparison Engine</p>
          </div>
        </div>
        
        <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
          <span style={{ fontSize: '0.8rem', color: 'var(--accent-teal)', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ width: '8px', height: '8px', background: 'var(--accent-teal)', borderRadius: '50%' }}></span>
            Secured Database Session
          </span>
        </div>
      </header>

      {/* Main Grid: Profile, Chat, Slabs */}
      <div className="dashboard-layout">
        {/* Left column: Profile inputs */}
        <ProfileSummary 
          profile={profile} 
          onProfileUpdated={setProfile}
          onCalculationUpdated={setCalculations}
        />

        {/* Center column: Chat threads */}
        <ChatInterface 
          activeSessionId={activeSessionId}
          onProfileUpdated={setProfile}
          onCalculationUpdated={setCalculations}
          user={user}
          onLogout={handleLogout}
        />

        {/* Right column: live mathematical analysis */}
        <TaxComparison 
          calculations={calculations}
        />
      </div>
    </div>
  );
}
