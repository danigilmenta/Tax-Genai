import React, { useState, useEffect } from 'react';
import { UserCheck, ShieldCheck, HelpCircle } from 'lucide-react';
import { api } from '../utils/api';
import { formatIndianCurrency, formatIndianWords } from '../utils/formatters';

export default function ProfileSummary({ profile, onProfileUpdated, onCalculationUpdated }) {
  const [formData, setFormData] = useState({
    assessment_year: "AY 2026-27",
    age_group: "under_60",
    gross_salary: 0,
    hra_received: 0,
    rent_paid: 0,
    metro_city: false,
    other_income: 0,
    sec_80c: 0,
    sec_80d: 0,
    sec_80ccd_1b: 0,
    sec_80ccd_2: 0,
    sec_24b: 0,
    other_deductions: 0
  });

  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  // Synchronize internal form state with parent profile prop updates
  useEffect(() => {
    if (profile) {
      setFormData({
        assessment_year: profile.assessment_year || "AY 2026-27",
        age_group: profile.age_group || "under_60",
        gross_salary: profile.gross_salary || 0,
        hra_received: profile.hra_received || 0,
        rent_paid: profile.rent_paid || 0,
        metro_city: !!profile.metro_city,
        other_income: profile.other_income || 0,
        sec_80c: profile.sec_80c || 0,
        sec_80d: profile.sec_80d || 0,
        sec_80ccd_1b: profile.sec_80ccd_1b || 0,
        sec_80ccd_2: profile.sec_80ccd_2 || 0,
        sec_24b: profile.sec_24b || 0,
        other_deductions: profile.other_deductions || 0
      });
    }
  }, [profile]);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : (type === 'number' ? Number(value) : value)
    }));
  };

  const renderInputHelper = (value) => {
    if (!value || isNaN(value) || Number(value) === 0) return null;
    const formatted = formatIndianCurrency(value);
    const words = formatIndianWords(value);
    return (
      <span style={{ fontSize: '0.74rem', color: 'var(--accent-teal)', marginTop: '4px', display: 'block', fontWeight: 500 }}>
        {formatted} {words ? `(${words})` : ''}
      </span>
    );
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setMsg("");
    try {
      // 1. Save profile
      const updatedProfile = await api.updateProfile(formData);
      onProfileUpdated(updatedProfile);
      
      // 2. Perform recalculation immediately
      const calcs = await api.calculateTax();
      onCalculationUpdated(calcs);
      
      setMsg("✅ Profile updated & tax calculated!");
      setTimeout(() => setMsg(""), 3000);
    } catch (err) {
      console.error(err);
      setMsg("❌ Failed to save changes: " + err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="glass-card profile-panel">
      <div>
        <h3 className="panel-section-title">
          <UserCheck size={18} />
          <span>Taxpayer Financial Profile</span>
        </h3>
        <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginBottom: '14px' }}>
          Adjust incomes and deductions manually below. Savings calculations update in real-time.
        </p>
      </div>

      <form onSubmit={handleSave} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {/* Basic Config */}
        <div className="profile-form-grid">
          <div className="profile-form-group">
            <label className="profile-label">Assessment Year</label>
            <select name="assessment_year" value={formData.assessment_year} onChange={handleChange} className="input-field" style={{ padding: '8px 12px' }}>
              <option value="AY 2026-27">AY 2026-27 (FY 2025-26)</option>
            </select>
          </div>
          
          <div className="profile-form-group">
            <label className="profile-label">Age Bracket</label>
            <select name="age_group" value={formData.age_group} onChange={handleChange} className="input-field" style={{ padding: '8px 12px' }}>
              <option value="under_60">Under 60 Years</option>
              <option value="senior">Senior (60 - 80 Yrs)</option>
              <option value="super_senior">Super Senior (80+ Yrs)</option>
            </select>
          </div>
        </div>

        {/* Incomes */}
        <div>
          <h4 style={{ fontSize: '0.9rem', color: 'var(--accent-teal)', marginBottom: '10px' }}>💰 Annual Income Details</h4>
          <div className="profile-form-grid">
            <div className="profile-form-group">
              <label className="profile-label">Gross Salary (CTC)</label>
              <input type="number" name="gross_salary" value={formData.gross_salary} onChange={handleChange} className="input-field" style={{ padding: '8px 12px' }} min="0" />
              {renderInputHelper(formData.gross_salary)}
            </div>
            
            <div className="profile-form-group">
              <label className="profile-label">Other Source Income</label>
              <input type="number" name="other_income" value={formData.other_income} onChange={handleChange} className="input-field" style={{ padding: '8px 12px' }} min="0" />
              {renderInputHelper(formData.other_income)}
            </div>
          </div>
        </div>

        {/* HRA & Accomodation */}
        <div>
          <h4 style={{ fontSize: '0.9rem', color: 'var(--accent-teal)', marginBottom: '10px' }}>🏠 Housing & HRA details</h4>
          <div className="profile-form-grid">
            <div className="profile-form-group">
              <label className="profile-label">Annual HRA Received</label>
              <input type="number" name="hra_received" value={formData.hra_received} onChange={handleChange} className="input-field" style={{ padding: '8px 12px' }} min="0" />
              {renderInputHelper(formData.hra_received)}
            </div>
            
            <div className="profile-form-group">
              <label className="profile-label">Annual Rent Paid</label>
              <input type="number" name="rent_paid" value={formData.rent_paid} onChange={handleChange} className="input-field" style={{ padding: '8px 12px' }} min="0" />
              {renderInputHelper(formData.rent_paid)}
            </div>
            
            <div className="profile-form-group full" style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '6px 0' }}>
              <span className="profile-label" style={{ cursor: 'pointer' }}>
                Reside in Metro City? 
                <span className="limit" style={{ marginLeft: '6px' }}>(Delhi, Mumbai, Kolkata, Chennai)</span>
              </span>
              <input type="checkbox" name="metro_city" checked={formData.metro_city} onChange={handleChange} style={{ width: '18px', height: '18px', cursor: 'pointer', accentColor: 'var(--primary)' }} />
            </div>
          </div>
        </div>

        {/* Deductions (Old regime details) */}
        <div>
          <h4 style={{ fontSize: '0.9rem', color: 'var(--accent-teal)', marginBottom: '10px' }}>🛡️ Deductions (Old Regime)</h4>
          <div className="profile-form-grid" style={{ rowGap: '12px' }}>
            <div className="profile-form-group">
              <label className="profile-label">
                Section 80C 
                <span className="limit">Max 1.5L</span>
              </label>
              <input type="number" name="sec_80c" value={formData.sec_80c} onChange={handleChange} className="input-field" style={{ padding: '8px 12px' }} min="0" />
              {renderInputHelper(formData.sec_80c)}
            </div>
            
            <div className="profile-form-group">
              <label className="profile-label">
                Section 80D 
                <span className="limit">Max 75k</span>
              </label>
              <input type="number" name="sec_80d" value={formData.sec_80d} onChange={handleChange} className="input-field" style={{ padding: '8px 12px' }} min="0" />
              {renderInputHelper(formData.sec_80d)}
            </div>
            
            <div className="profile-form-group">
              <label className="profile-label">
                Section 80CCD(1B) 
                <span className="limit">Max 50k</span>
              </label>
              <input type="number" name="sec_80ccd_1b" value={formData.sec_80ccd_1b} onChange={handleChange} className="input-field" style={{ padding: '8px 12px' }} min="0" />
              {renderInputHelper(formData.sec_80ccd_1b)}
            </div>
            
            <div className="profile-form-group">
              <label className="profile-label">
                Section 80CCD(2) 
                <span className="limit">NPS Employer</span>
              </label>
              <input type="number" name="sec_80ccd_2" value={formData.sec_80ccd_2} onChange={handleChange} className="input-field" style={{ padding: '8px 12px' }} min="0" />
              {renderInputHelper(formData.sec_80ccd_2)}
            </div>
            
            <div className="profile-form-group">
              <label className="profile-label">
                Section 24(b) 
                <span className="limit">Max 2L</span>
              </label>
              <input type="number" name="sec_24b" value={formData.sec_24b} onChange={handleChange} className="input-field" style={{ padding: '8px 12px' }} min="0" />
              {renderInputHelper(formData.sec_24b)}
            </div>
            
            <div className="profile-form-group">
              <label className="profile-label">Other Deductions</label>
              <input type="number" name="other_deductions" value={formData.other_deductions} onChange={handleChange} className="input-field" style={{ padding: '8px 12px' }} min="0" />
              {renderInputHelper(formData.other_deductions)}
            </div>
          </div>
        </div>

        {/* Action Button */}
        <div style={{ marginTop: '10px' }}>
          <button type="submit" className="btn-primary" style={{ width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px' }} disabled={saving}>
            {saving ? "Calculating..." : "Save & Calculate"}
          </button>
          
          {msg && (
            <div style={{ textAlign: 'center', marginTop: '10px', fontSize: '0.88rem', fontWeight: 500, color: msg.startsWith('✅') ? 'var(--accent-teal)' : 'var(--danger)' }}>
              {msg}
            </div>
          )}
        </div>
      </form>
    </div>
  );
}
