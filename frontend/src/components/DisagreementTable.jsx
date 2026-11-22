import React from 'react';

const formatCurrency = (val) => {
  if (val === null || val === undefined || val === '') return 'N/A';
  const num = typeof val === 'number' ? val : parseFloat(val);
  if (isNaN(num)) return 'N/A';
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num);
};

const getReasonBadgeClass = (reason) => {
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
  if (!reason) return 'Unknown';
  return reason.replace(/_/g, ' ');
};

function DisagreementTable({
  results = [],
  loading = false,
  selectedSort = '-difference',
  onSortChange,
  onClearFilter,
}) {
  const handleHeaderClick = (field) => {
    if (!onSortChange) return;

    if (selectedSort === field) {
      onSortChange(`-${field}`);
    } else if (selectedSort === `-${field}`) {
      onSortChange(field);
    } else {
      if (field === 'record_id') {
        onSortChange(field);
      } else {
        onSortChange(`-${field}`);
      }
    }
  };

  const renderSortIndicator = (field) => {
    if (selectedSort === field) {
      return <span className="sort-indicator active" aria-hidden="true"> ▲</span>;
    }
    if (selectedSort === `-${field}`) {
      return <span className="sort-indicator active" aria-hidden="true"> ▼</span>;
    }
    return <span className="sort-indicator inactive" aria-hidden="true"> ⇅</span>;
  };

  const getAriaSort = (field) => {
    if (selectedSort === field) return 'ascending';
    if (selectedSort === `-${field}`) return 'descending';
    return 'none';
  };

  if (loading) {
    return (
      <div className="table-card">
        <div className="loading-state">
          <div className="spinner"></div>
          <p>Loading reconciliation records...</p>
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
          <p>There are no reconciliation disagreements matching the selected criteria.</p>
          {onClearFilter && (
            <button type="button" className="btn-clear" onClick={onClearFilter}>
              Clear Filter
            </button>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="table-card">
      <div className="table-header-bar">
        <h2 className="table-title">Disagreement Details</h2>
        <span className="results-count">Showing {results.length} record(s)</span>
      </div>

      <div className="table-responsive">
        <table className="disagreements-table">
          <thead>
            <tr>
              <th scope="col">Reason</th>
              <th scope="col" aria-sort={getAriaSort('record_id')}>
                <button
                  type="button"
                  className="th-sort-btn"
                  onClick={() => handleHeaderClick('record_id')}
                  title="Sort by Record ID"
                >
                  <span>Record ID</span>
                  {renderSortIndicator('record_id')}
                </button>
              </th>
              <th scope="col">Location</th>
              <th scope="col" className="text-right" aria-sort={getAriaSort('a_value')}>
                <button
                  type="button"
                  className="th-sort-btn text-right"
                  onClick={() => handleHeaderClick('a_value')}
                  title="Sort by System A Value"
                >
                  <span>System A Value</span>
                  {renderSortIndicator('a_value')}
                </button>
              </th>
              <th scope="col" className="text-right" aria-sort={getAriaSort('b_value')}>
                <button
                  type="button"
                  className="th-sort-btn text-right"
                  onClick={() => handleHeaderClick('b_value')}
                  title="Sort by System B Value"
                >
                  <span>System B Value</span>
                  {renderSortIndicator('b_value')}
                </button>
              </th>
              <th scope="col" className="text-right" aria-sort={getAriaSort('difference')}>
                <button
                  type="button"
                  className="th-sort-btn text-right"
                  onClick={() => handleHeaderClick('difference')}
                  title="Sort by Difference"
                >
                  <span>Difference</span>
                  {renderSortIndicator('difference')}
                </button>
              </th>
              <th scope="col">Audit Details</th>
            </tr>
          </thead>
          <tbody>
            {results.map((item, index) => {
              const uniqueKey = `${item.record_id || 'no-id'}-${item.reason}-${index}`;
              const isExternal =
                item.location === '[EXTERNAL_LOCATION]' ||
                (item.details && item.details.includes('[EXTERNAL_LOCATION]'));

              return (
                <tr key={uniqueKey}>
                  <td>
                    <span className={`reason-badge ${getReasonBadgeClass(item.reason)}`}>
                      {formatReasonLabel(item.reason)}
                    </span>
                  </td>
                  <td className="font-mono record-id-cell">{item.record_id || 'N/A'}</td>
                  <td>
                    <span className={`location-pill ${isExternal ? 'masked' : ''}`}>
                      {item.location || 'N/A'}
                    </span>
                  </td>
                  <td className="text-right font-mono">{formatCurrency(item.a_value)}</td>
                  <td className="text-right font-mono">{formatCurrency(item.b_value)}</td>
                  <td className="text-right font-mono font-semibold">
                    {formatCurrency(item.difference)}
                  </td>
                  <td className="details-cell">
                    <div className="details-text">{item.details}</div>
                    {item.b_entries && item.b_entries.length > 0 && (
                      <div className="entries-list">
                        <span className="entries-label">System B Entries:</span>{' '}
                        {item.b_entries.map((entry) => (
                          <span key={entry} className="entry-tag">
                            {entry}
                          </span>
                        ))}
                      </div>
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
