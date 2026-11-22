import React from 'react';

function Header({ selectedOrg }) {
  return (
    <header className="app-header">
      <div className="header-brand">
        <div className="brand-logo">DOS</div>
        <div className="brand-info">
          <h1>DealerOS</h1>
          <p className="subtitle">Cross-System Financial Reconciliation & Audit Platform</p>
        </div>
      </div>
      <div className="tenant-badge">
        <span className="tenant-label">Active Organization:</span>
        <span className="tenant-value">{selectedOrg}</span>
      </div>
    </header>
  );
}

export default Header;
