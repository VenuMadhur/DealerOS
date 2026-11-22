import React from 'react';

function SummaryCards({ totalDisagreements, summary = {}, selectedReason, onSelectReason }) {
  const cards = [
    {
      id: '',
      title: 'Total Disagreements',
      count: totalDisagreements || 0,
      badgeClass: 'card-total',
      description: 'Click to view all records',
    },
    {
      id: 'VALUE_MISMATCH',
      title: 'Value Mismatches',
      count: summary.VALUE_MISMATCH || 0,
      badgeClass: 'card-value',
      description: 'Differing monetary amounts',
    },
    {
      id: 'DUPLICATE_IN_B',
      title: 'Duplicate Entries',
      count: summary.DUPLICATE_IN_B || 0,
      badgeClass: 'card-duplicate',
      description: 'Multiple B entries with wrong sum',
    },
    {
      id: 'MISSING_IN_B',
      title: 'Missing in System B',
      count: summary.MISSING_IN_B || 0,
      badgeClass: 'card-missing',
      description: 'In System A with no B entries',
    },
    {
      id: 'ORPHAN_IN_B',
      title: 'Orphan Entries',
      count: summary.ORPHAN_IN_B || 0,
      badgeClass: 'card-orphan',
      description: 'In System B with no A record',
    },
    {
      id: 'LOCATION_MISMATCH',
      title: 'Location Mismatches',
      count: summary.LOCATION_MISMATCH || 0,
      badgeClass: 'card-location',
      description: 'Differing dealership locations',
    },
    {
      id: 'DATE_MISMATCH',
      title: 'Date Mismatches',
      count: summary.DATE_MISMATCH || 0,
      badgeClass: 'card-date',
      description: 'Event and recorded dates differ',
    },
    {
      id: 'VOIDED_RECORD',
      title: 'Voided in System A',
      count: summary.VOIDED_RECORD || 0,
      badgeClass: 'card-voided',
      description: 'Voided records with active B entries',
    },
  ];

  return (
    <div className="summary-cards-grid">
      {cards.map((card) => {
        const isSelected = selectedReason === card.id;
        return (
          <button
            key={card.id || 'total'}
            type="button"
            className={`summary-card ${card.badgeClass} ${isSelected ? 'selected' : ''}`}
            onClick={() => onSelectReason(card.id)}
            title={`Filter by ${card.title}`}
          >
            <div className="card-header">
              <span className="card-title">{card.title}</span>
              <span className="card-count">{card.count}</span>
            </div>
            <div className="card-desc">{card.description}</div>
          </button>
        );
      })}
    </div>
  );
}

export default SummaryCards;
