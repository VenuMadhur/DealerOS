import axios from 'axios';

const API_BASE_URL = 'http://127.0.0.1:8000/api';

/**
 * Shared Axios instance for backend API communication.
 */
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * Fetch reconciliation disagreements for a specific tenant organization.
 *
 * @param {string} org - Organization ID ('ORG-A' or 'ORG-B')
 * @param {string} [reason=''] - Optional disagreement reason filter
 * @param {string} [sort='-difference'] - Optional sort field
 * @param {AbortSignal} [signal=null] - Optional AbortController signal for cancellation
 * @returns {Promise<Object>} API response payload containing org_id, total_disagreements, summary, and results
 */
export const fetchDisagreements = async (org, reason = '', sort = '-difference', signal = null) => {
  const params = { org };

  if (reason) {
    params.reason = reason;
  }

  if (sort) {
    params.sort = sort;
  }

  const config = { params };
  if (signal) {
    config.signal = signal;
  }

  const response = await apiClient.get('/disagreements/', config);
  return response.data;
};

export default apiClient;
