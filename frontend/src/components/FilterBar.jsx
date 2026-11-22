import React from 'react';

function FilterBar({
  selectedOrg,
  onOrgChange,
  selectedReason,
  onReasonChange,
  selectedSort,
  onSortChange,
  onResetFilters,
}) {
  return (
    <div className="filter-bar">
      {/* Organization Toggle Buttons */}
      <div className="filter-group org-toggle-group">
        <label className="filter-label">Select Organization</label>
        <div className="btn-group">
          <button
            type="button"
            className={`btn-toggle ${selectedOrg === 'ORG-A' ? 'active' : ''}`}
            onClick={() => onOrgChange('ORG-A')}
          >
            ORG-A
          </button>
          <button
            type="button"
            className={`btn-toggle ${selectedOrg === 'ORG-B' ? 'active' : ''}`}
            onClick={() => onOrgChange('ORG-B')}
          >
            ORG-B
          </button>
        </div>
      </div>

      {/* Disagreement Reason Dropdown */}
      <div className="filter-group">
        <label htmlFor="reason-select" className="filter-label">Disagreement Reason</label>
        <select
          id="reason-select"
          className="filter-select"
          value={selectedReason}
          onChange={(e) => onReasonChange(e.target.value)}
        >
          <option value="">All Disagreement Types</option>
          <option value="VALUE_MISMATCH">Value Mismatch</option>
          <option value="DUPLICATE_IN_B">Duplicate in System B</option>
          <option value="MISSING_IN_B">Missing in System B</option>
          <option value="ORPHAN_IN_B">Orphan in System B</option>
          <option value="LOCATION_MISMATCH">Location Mismatch</option>
          <option value="DATE_MISMATCH">Date Mismatch</option>
          <option value="VOIDED_RECORD">Voided Record</option>
        </select>
      </div>

      {/* Sort Dropdown */}
      <div className="filter-group">
        <label htmlFor="sort-select" className="filter-label">Sort By</label>
        <select
          id="sort-select"
          className="filter-select"
          value={selectedSort}
          onChange={(e) => onSortChange(e.target.value)}
        >
          <option value="-difference">Difference: Highest First</option>
          <option value="difference">Difference: Lowest First</option>
          <option value="-a_value">System A Value: Highest First</option>
          <option value="a_value">System A Value: Lowest First</option>
          <option value="-b_value">System B Value: Highest First</option>
          <option value="b_value">System B Value: Lowest First</option>
          <option value="record_id">Record ID: A to Z</option>
          <option value="-record_id">Record ID: Z to A</option>
        </select>
      </div>

      {/* Reset Filters Button */}
      <div className="filter-group filter-actions">
        <label className="filter-label">&nbsp;</label>
        <button
          type="button"
          className="btn-reset"
          onClick={onResetFilters}
          title="Reset reason and sort filters"
        >
          Reset Filters
        </button>
      </div>
    </div>
  );
}

export default FilterBar;
