import React, { useState, useEffect } from 'react';
import axios from 'axios';
import Header from './components/Header';
import FilterBar from './components/FilterBar';
import SummaryCards from './components/SummaryCards';
import DisagreementTable from './components/DisagreementTable';
import { fetchDisagreements } from './services/api';
import './App.css';

function App() {
  // 1. Core dashboard state
  const [selectedOrg, setSelectedOrg] = useState('ORG-A');
  const [selectedReason, setSelectedReason] = useState('');
  const [selectedSort, setSelectedSort] = useState('-difference');

  // 2. Data and async state
  const [data, setData] = useState({
    org_id: 'ORG-A',
    total_disagreements: 0,
    summary: {},
    results: [],
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [retryCount, setRetryCount] = useState(0);

  // 3. User interaction handlers
  const handleOrgChange = (newOrg) => {
    if (newOrg === selectedOrg) return;
    setSelectedOrg(newOrg);
    setSelectedReason(''); // Reset filter when switching tenant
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

  const handleRetry = () => {
    setRetryCount((prev) => prev + 1);
  };

  // 4. Data fetching effect with AbortController for cancellation
  useEffect(() => {
    const controller = new AbortController();

    const loadData = async () => {
      setLoading(true);
      setError(null);

      // Prevent stale records from a previous tenant from lingering while loading new tenant data
      setData((prevData) => {
        if (prevData.org_id !== selectedOrg) {
          return {
            org_id: selectedOrg,
            total_disagreements: 0,
            summary: {},
            results: [],
          };
        }
        return prevData;
      });

      try {
        const responseData = await fetchDisagreements(
          selectedOrg,
          selectedReason,
          selectedSort,
          controller.signal
        );

        // Active request succeeded: update dashboard state
        setData(responseData);
        setLoading(false);
      } catch (err) {
        // If request was aborted by a subsequent filter/org change, ignore completely
        if (
          axios.isCancel(err) ||
          err.name === 'CanceledError' ||
          err.code === 'ERR_CANCELED' ||
          controller.signal.aborted
        ) {
          return;
        }

        // Real network or server error occurred
        const errorMessage =
          err.response?.data?.error ||
          err.message ||
          'Failed to connect to the reconciliation server';
        setError(errorMessage);
        setLoading(false);
      }
    };

    loadData();

    // Cleanup: cancel in-flight request if user changes filters/org before response arrives
    return () => {
      controller.abort();
    };
  }, [selectedOrg, selectedReason, selectedSort, retryCount]);

  return (
    <div className="dashboard-layout">
      <Header selectedOrg={selectedOrg} />

      <main className="dashboard-content">
        {/* Error banner with retry option */}
        {error && (
          <div className="error-banner">
            <div className="error-content">
              <span className="error-icon">⚠️</span>
              <span className="error-text">{error}</span>
            </div>
            <button type="button" className="btn-retry" onClick={handleRetry}>
              Retry Connection
            </button>
          </div>
        )}

        {/* Filter controls: Organization, Disagreement Reason, Sort Field */}
        <FilterBar
          selectedOrg={selectedOrg}
          onOrgChange={handleOrgChange}
          selectedReason={selectedReason}
          onReasonChange={handleReasonChange}
          selectedSort={selectedSort}
          onSortChange={handleSortChange}
          onResetFilters={handleResetFilters}
        />

        {/* High-level summary cards (counts preserved across reason filtering) */}
        <SummaryCards
          totalDisagreements={data.total_disagreements}
          summary={data.summary}
          selectedReason={selectedReason}
          onSelectReason={handleReasonChange}
        />

        {/* Detailed reconciliation records table with server-side sorting */}
        <DisagreementTable
          results={data.results}
          loading={loading}
          selectedSort={selectedSort}
          onSortChange={handleSortChange}
          onClearFilter={() => handleReasonChange('')}
        />
      </main>
    </div>
  );
}

export default App;
