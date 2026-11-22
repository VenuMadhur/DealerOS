import React, { useState } from 'react';
import Header from './components/Header';
import FilterBar from './components/FilterBar';
import SummaryCards from './components/SummaryCards';
import DisagreementTable from './components/DisagreementTable';
import './App.css';

// Initial UI verification data for Stage 11 (will connect live to API in Stage 12)
const INITIAL_DEMO_DATA = {
  org_id: 'ORG-A',
  total_disagreements: 7,
  summary: {
    MISSING_IN_B: 1,
    ORPHAN_IN_B: 1,
    DUPLICATE_IN_B: 1,
    VALUE_MISMATCH: 3,
    LOCATION_MISMATCH: 1,
    DATE_MISMATCH: 0,
    VOIDED_RECORD: 0,
  },
  results: [
    {
      record_id: 'REC-1042',
      reason: 'DUPLICATE_IN_B',
      location: 'LOC-101',
      a_value: '112837.06',
      b_value: '225674.12',
      difference: '112837.06',
      details: 'Multiple System B entries sum to 225674.12, which differs from System A total 112837.06',
      b_entries: ['ENT/2026/4042', 'ENT/2026/4902'],
    },
    {
      record_id: 'REC-1064',
      reason: 'VALUE_MISMATCH',
      location: 'LOC-101',
      a_value: '183244.16',
      b_value: '125400.00',
      difference: '57844.16',
      details: 'Value mismatch: System A total is 183244.16, System B recorded 125400.00',
      b_entries: ['ENT/2026/4064'],
    },
    {
      record_id: 'REC-1027',
      reason: 'VALUE_MISMATCH',
      location: 'LOC-102',
      a_value: '79259.03',
      b_value: '61921.12',
      difference: '17337.91',
      details: 'Value mismatch: System A total is 79259.03, System B recorded 61921.12',
      b_entries: ['ENT/2026/4027'],
    },
    {
      record_id: 'REC-1077',
      reason: 'LOCATION_MISMATCH',
      location: 'LOC-102',
      a_value: '83361.40',
      b_value: '83361.40',
      difference: '0.00',
      details: 'Location mismatch: System A is at LOC-102, System B entry ENT/2026/4077 is at [EXTERNAL_LOCATION]',
      b_entries: ['ENT/2026/4077'],
    },
    {
      record_id: 'REC-1015',
      reason: 'MISSING_IN_B',
      location: 'LOC-103',
      a_value: '41095.33',
      b_value: null,
      difference: null,
      details: 'Record exists in System A but has no matching entries in System B',
      b_entries: [],
    },
    {
      record_id: 'REC-1088',
      reason: 'VALUE_MISMATCH',
      location: 'LOC-103',
      a_value: '138948.30',
      b_value: '108553.36',
      difference: '30394.94',
      details: 'Value mismatch: System A total is 138948.30, System B recorded 108553.36',
      b_entries: ['ENT/2026/4088'],
    },
    {
      record_id: 'REC-1999',
      reason: 'ORPHAN_IN_B',
      location: 'LOC-102',
      a_value: null,
      b_value: '41250.00',
      difference: null,
      details: "System B entry ENT/2026/4901 references record 'REC-1999' which does not exist in System A",
      b_entries: ['ENT/2026/4901'],
    },
  ],
};

function App() {
  const [selectedOrg, setSelectedOrg] = useState('ORG-A');
  const [selectedReason, setSelectedReason] = useState('');
  const [selectedSort, setSelectedSort] = useState('-difference');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleOrgChange = (newOrg) => {
    setSelectedOrg(newOrg);
    setSelectedReason('');
  };

  const handleReasonChange = (newReason) => {
    setSelectedReason(newReason);
  };

  const handleSortChange = (newSort) => {
    setSelectedSort(newSort);
  };

  const handleResetFilters = () => {
    setSelectedReason('');
    setSelectedSort('-difference');
  };

  // Only ORG-A has static demonstration data configured in Stage 11
  const displayResults =
    selectedOrg === 'ORG-A'
      ? selectedReason
        ? INITIAL_DEMO_DATA.results.filter((r) => r.reason === selectedReason)
        : INITIAL_DEMO_DATA.results
      : [];

  return (
    <div className="dashboard-layout">
      <Header selectedOrg={selectedOrg} />

      <main className="dashboard-content">
        {/* Stage 11 Demo Data Indicator */}
        <div className="demo-indicator-banner">
          <span className="demo-indicator-tag">Stage 11 Preview</span>
          <span className="demo-indicator-text">
            {selectedOrg === 'ORG-A'
              ? 'Displaying verified static demonstration data for ORG-A. Live Django REST API integration pending for Stage 12.'
              : 'Stage 11 UI Preview mode. Live multi-tenant API integration will load ORG-B data in Stage 12.'}
          </span>
        </div>

        {error && (
          <div className="error-banner">
            <span className="error-text">Error: {error}</span>
            <button type="button" className="btn-retry" onClick={() => setError(null)}>
              Dismiss
            </button>
          </div>
        )}

        <FilterBar
          selectedOrg={selectedOrg}
          onOrgChange={handleOrgChange}
          selectedReason={selectedReason}
          onReasonChange={handleReasonChange}
          selectedSort={selectedSort}
          onSortChange={handleSortChange}
          onResetFilters={handleResetFilters}
        />

        {selectedOrg === 'ORG-A' ? (
          <>
            <SummaryCards
              totalDisagreements={INITIAL_DEMO_DATA.total_disagreements}
              summary={INITIAL_DEMO_DATA.summary}
              selectedReason={selectedReason}
              onSelectReason={handleReasonChange}
            />

            <DisagreementTable
              results={displayResults}
              loading={loading}
              selectedSort={selectedSort}
              onSortChange={handleSortChange}
              onClearFilter={() => setSelectedReason('')}
            />
          </>
        ) : (
          <div className="preview-placeholder-card">
            <div className="preview-placeholder-icon">ℹ️</div>
            <h3 className="preview-placeholder-title">ORG-B Preview</h3>
            <p className="preview-placeholder-message">
              ORG-B preview data is not configured. Live organization-specific data will be available in Stage 12.
            </p>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
