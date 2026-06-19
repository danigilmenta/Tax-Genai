import React, { useState } from 'react';
import { ToggleLeft, Calculator, TrendingUp, HelpCircle } from 'lucide-react';

export default function TaxComparison({ calculations }) {
  const [selectedRegimeTab, setSelectedRegimeTab] = useState("new"); // "new" or "old"

  if (!calculations || !calculations.old_regime) {
    return (
      <div className="glass-card" style={{ padding: '40px', textAlign: 'center', height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center' }}>
        <Calculator size={48} style={{ color: 'var(--text-muted)', marginBottom: '16px' }} />
        <h3 style={{ fontSize: '1.2rem', marginBottom: '8px' }}>No Calculations Performed</h3>
        <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', maxWidth: '300px' }}>
          Please update your profile details or chat with the assistant to trigger a side-by-side tax comparison!
        </p>
      </div>
    );
  }

  const { old_regime, new_regime, recommended_regime, difference, hra_exemption } = calculations;

  const isNewRecom = recommended_regime.toLowerCase().includes("new");
  const isOldRecom = recommended_regime.toLowerCase().includes("old");

  const activeRegime = selectedRegimeTab === "new" ? new_regime : old_regime;

  return (
    <div className="glass-card" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '20px', overflowY: 'auto', maxHeight: '700px' }}>
      
      {/* Title */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h3 className="panel-section-title" style={{ borderBottom: 'none', paddingBottom: 0, marginBottom: 0 }}>
          <TrendingUp size={18} />
          <span>Tax Slabs & Breakdown Analysis</span>
        </h3>
        <span style={{ fontSize: '0.75rem', background: 'rgba(255,255,255,0.05)', padding: '4px 8px', borderRadius: '4px', border: '1px solid var(--border-light)', color: 'var(--text-secondary)' }}>
          FY 2025-26 (AY 2026-27)
        </span>
      </div>

      {/* Recommended banner */}
      <div className={`difference-banner ${difference > 0 ? "teal" : ""}`}>
        {difference > 0 ? (
          <span>
            🎉 The **{recommended_regime}** is optimal! You save **₹{difference.toLocaleString('en-IN', { maximumFractionDigits: 2 })}** in tax payments.
          </span>
        ) : (
          <span>
            🤝 Both regimes result in the same tax liability of **₹{old_regime.total_tax.toLocaleString('en-IN', { maximumFractionDigits: 2 })}**.
          </span>
        )}
      </div>

      {/* Slabs summary numbers */}
      <div className="regime-card-wrapper">
        <div className={`regime-card ${isOldRecom ? "recommended" : ""}`}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <h4 style={{ margin: 0 }}>Old Tax Regime</h4>
            {isOldRecom && <span style={{ fontSize: '0.64rem', background: 'var(--accent-teal)', color: '#fff', padding: '2px 6px', borderRadius: '4px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.03em' }}>Optimal</span>}
          </div>
          <div className="regime-tax-value">
            ₹{old_regime.total_tax.toLocaleString('en-IN', { maximumFractionDigits: 2 })}
          </div>
          <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
            Taxable Income: ₹{old_regime.taxable_income.toLocaleString('en-IN', { maximumFractionDigits: 0 })}
          </p>
        </div>
        
        <div className={`regime-card ${isNewRecom ? "recommended" : ""}`}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <h4 style={{ margin: 0 }}>New Tax Regime (Default)</h4>
            {isNewRecom && <span style={{ fontSize: '0.64rem', background: 'var(--accent-teal)', color: '#fff', padding: '2px 6px', borderRadius: '4px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.03em' }}>Optimal</span>}
          </div>
          <div className="regime-tax-value">
            ₹{new_regime.total_tax.toLocaleString('en-IN', { maximumFractionDigits: 2 })}
          </div>
          <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
            Taxable Income: ₹{new_regime.taxable_income.toLocaleString('en-IN', { maximumFractionDigits: 0 })}
          </p>
        </div>
      </div>

      {/* Slabs details tab toggle */}
      <div style={{ marginTop: '10px' }}>
        <div className="tab-container">
          <button 
            type="button" 
            className={`tab-btn ${selectedRegimeTab === "new" ? "active" : ""}`}
            onClick={() => setSelectedRegimeTab("new")}
          >
            New Regime Slabs Details
          </button>
          <button 
            type="button" 
            className={`tab-btn ${selectedRegimeTab === "old" ? "active" : ""}`}
            onClick={() => setSelectedRegimeTab("old")}
          >
            Old Regime Slabs Details
          </button>
        </div>

        {/* Info summary */}
        <div style={{ padding: '12px', background: 'rgba(0,0,0,0.15)', borderRadius: '8px', border: '1px solid var(--border-light)', fontSize: '0.82rem', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '6px', marginBottom: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span>Gross Income (CTC + Other):</span>
            <span style={{ color: 'var(--text-primary)', fontWeight: 600 }}>₹{activeRegime.gross_income.toLocaleString('en-IN')}</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span>Standard Deduction:</span>
            <span style={{ color: 'var(--text-primary)' }}>- ₹{activeRegime.standard_deduction.toLocaleString('en-IN')}</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span>Exemptions & Deductions (Chapter VI-A / HRA):</span>
            <span style={{ color: 'var(--text-primary)' }}>- ₹{activeRegime.exemptions_and_deductions.toLocaleString('en-IN')}</span>
          </div>
          {selectedRegimeTab === "old" && hra_exemption > 0 && (
            <div style={{ display: 'flex', justifyContent: 'space-between', paddingLeft: '12px', borderLeft: '2px solid var(--accent-teal)', fontSize: '0.78rem', color: 'var(--accent-teal)' }}>
              <span>Included HRA Exemption (u/s 10(13A)):</span>
              <span>₹{hra_exemption.toLocaleString('en-IN')}</span>
            </div>
          )}
          <div style={{ display: 'flex', justifyContent: 'space-between', borderTop: '1px solid rgba(255,255,255,0.06)', paddingTop: '6px', fontWeight: 600 }}>
            <span>Net Taxable Income:</span>
            <span style={{ color: 'var(--text-primary)' }}>₹{activeRegime.taxable_income.toLocaleString('en-IN')}</span>
          </div>
        </div>

        {/* Slab Slabs breakdown Table */}
        <h4 style={{ fontSize: '0.85rem', color: 'var(--text-primary)', marginBottom: '8px', fontWeight: 600 }}>Slab-by-Slab Calculation Table</h4>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem', textAlign: 'left' }}>
            <thead>
              <tr style={{ background: 'rgba(255,255,255,0.02)', borderBottom: '1px solid var(--border-light)' }}>
                <th style={{ padding: '8px 12px', color: 'var(--text-secondary)' }}>Tax Slab Bracket</th>
                <th style={{ padding: '8px 12px', color: 'var(--text-secondary)' }}>Rate</th>
                <th style={{ padding: '8px 12px', color: 'var(--text-secondary)', textAlign: 'right' }}>Taxable Amount</th>
                <th style={{ padding: '8px 12px', color: 'var(--text-secondary)', textAlign: 'right' }}>Tax Liability</th>
              </tr>
            </thead>
            <tbody>
              {activeRegime.slabs.map((slab, index) => (
                <tr key={index} style={{ borderBottom: '1px solid rgba(255,255,255,0.03)' }}>
                  <td style={{ padding: '8px 12px', fontWeight: 500 }}>{slab.slab}</td>
                  <td style={{ padding: '8px 12px', color: 'var(--text-muted)' }}>{slab.rate}</td>
                  <td style={{ padding: '8px 12px', textAlign: 'right' }}>₹{slab.taxable_amount.toLocaleString('en-IN', { maximumFractionDigits: 0 })}</td>
                  <td style={{ padding: '8px 12px', textAlign: 'right', fontWeight: slab.tax_amount > 0 ? 600 : 400, color: slab.tax_amount > 0 ? 'var(--text-primary)' : 'var(--text-muted)' }}>
                    {slab.tax_amount > 0 ? `₹${slab.tax_amount.toLocaleString('en-IN', { maximumFractionDigits: 0 })}` : "Nil"}
                  </td>
                </tr>
              ))}
              <tr style={{ background: 'rgba(0,0,0,0.1)', fontWeight: 500 }}>
                <td colSpan="2" style={{ padding: '8px 12px' }}>Total Computed Slab Tax</td>
                <td colSpan="2" style={{ padding: '8px 12px', textAlign: 'right' }}>₹{activeRegime.raw_tax.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</td>
              </tr>
              {activeRegime.rebate_87a > 0 && (
                <tr style={{ color: 'var(--accent-teal)' }}>
                  <td colSpan="2" style={{ padding: '8px 12px' }}>Less: Rebate under Section 87A</td>
                  <td colSpan="2" style={{ padding: '8px 12px', textAlign: 'right' }}>- ₹{activeRegime.rebate_87a.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</td>
                </tr>
              )}
              {activeRegime.marginal_relief > 0 && (
                <tr style={{ color: 'var(--warning)' }}>
                  <td colSpan="2" style={{ padding: '8px 12px' }}>Less: Marginal Relief under Sec 87A</td>
                  <td colSpan="2" style={{ padding: '8px 12px', textAlign: 'right' }}>- ₹{activeRegime.marginal_relief.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</td>
                </tr>
              )}
              <tr>
                <td colSpan="2" style={{ padding: '8px 12px', color: 'var(--text-secondary)' }}>Add: Health & Education Cess (4%)</td>
                <td colSpan="2" style={{ padding: '8px 12px', textAlign: 'right', color: 'var(--text-secondary)' }}>₹{activeRegime.cess.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</td>
              </tr>
              <tr style={{ background: 'rgba(99, 102, 241, 0.08)', fontWeight: 700, borderTop: '2px solid var(--primary)', fontSize: '0.88rem' }}>
                <td colSpan="2" style={{ padding: '10px 12px' }}>Net Tax Payable</td>
                <td colSpan="2" style={{ padding: '10px 12px', textAlign: 'right', color: 'var(--primary)' }}>₹{activeRegime.total_tax.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
      
    </div>
  );
}
