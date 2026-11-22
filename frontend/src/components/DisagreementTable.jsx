import React from 'react';

// Format currency using Indian locale (INR)
const formatCurrency = (val) => {
  if (val === null || val === undefined || val === '') {
    return 'N/A';
  }
  const num = Number(val);
  if (isNaN(num)) {
    return 'N/A';
  }
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: 2,
  }).format(num);
};

// Map reason to CSS badge class
const getBadgeClass = (reason) => {
  switch (reason) {
    case 'VALUE_MISMATCH':
      return 'badge-value';
    case 'DUPLICATE_IN_B':
      return 'badge-duplicate';
    case 'MISSING_IN_B':
      return 'badge-missing';
    case 'ORPHAN_IN_B':
      return 'badge-orphan';
    case 'LOCATION_MISMATCH':
      return 'badge-location';
    case 'DATE_MISMATCH':
      return 'badge-date';
    case 'VOIDED_RECORD':
      return 'badge-voided';
    default:
      return 'badge-default';
  }
};

const formatReasonLabel = (reason) => {
  return reason.replace(/_/g, ' ');
};

function DisagreementTable({ results = [], loading = false, onClearFilter }) {
  if (loading) {
    return (
      <div className="table-card">
        <div className="loading-state">
          <div className="spinner"></div>
          <p>Reconciling transactional data from System A & System B...</p>
        </div>
      </div>
    );
  }

  if (results.length === 0) {
    return (
      <div className="table-card">
        <div className="empty-state">
          <div className="empty-icon">✓</div>
          <h3>No Disagreements Found</h3>
          <p>There are no reconciliation disagreements matching your active filters.</p>
          {onClearFilter && (
            <button type="button" className="btn-clear" onClick={onClearFilter}>
              Show All Records
            </button>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="table-card">
      <div className="table-header-info">
        <span className="results-count">
          Showing <strong>{results.length}</strong> discrepancy record{results.length !== 1 ? 's' : ''}
        </span>
      </div>
      <div className="table-responsive">
        <table className="disagreements-table">
          <thead>
            <tr>
              <th>Reason</th>
              <th>Record ID</th>
              <th>Location</th>
              <th className="text-right">System A Value</th>
              <th className="text-right">System B Value</th>
              <th className="text-right">Difference</th>
              <th>Audit Details</th>
            </tr>
          </thead>
          <tbody>
            {results.map((item, index) => {
              const diffText = formatCurrency(item.difference);
              const isSignificantDiff = item.difference !== null && Number(item.difference) > 0;

              return (
                <tr key={`${item.record_id}-${item.reason}-${index}`}>
                  <td>
                    <span className={`badge ${getBadgeClass(item.reason)}`}>
                      {formatReasonLabel(item.reason)}
                    </span>
                  </td>
                  <td className="font-mono record-id-cell">{item.record_id}</td>
                  <td className="font-mono">
                    <span className="location-pill">{item.location}</span>
                  </td>
                  <td className="text-right font-mono value-cell">
                    {formatCurrency(item.a_value)}
                  </td>
                  <td className="text-right font-mono value-cell">
                    {formatCurrency(item.b_value)}
                  </td>
                  <td className={`text-right font-mono difference-cell ${isSignificantDiff ? 'diff-positive' : ''}`}>
                    {diffText}
                  </td>
                  <td className="details-cell">
                    <span className="details-text">{item.details}</span>
                    {item.b_entries && item.b_entries.length > 0 && (
                      <span className="entries-tag">
                        Entries: {item.b_entries.join(', ')}
                      </span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default DisagreementTable;
