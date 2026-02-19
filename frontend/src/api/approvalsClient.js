/**
 * Client for Human-in-the-Loop (HITL) approval API endpoints.
 *
 * This client handles communication with the backend approval system,
 * allowing users to approve or deny tool executions.
 */

export class ApprovalsClient {
  /**
   * Create a new ApprovalsClient.
   * @param {string} baseUrl - Base URL for API endpoints (default: /api)
   */
  constructor(baseUrl = '/api') {
    this.baseUrl = baseUrl;
  }

  /**
   * Get all pending approval requests.
   * @returns {Promise<{approvals: Array}>} List of pending approvals
   */
  async getPendingApprovals() {
    const response = await fetch(`${this.baseUrl}/approvals/pending`, {
      credentials: 'include',
    });
    if (!response.ok) {
      if (response.status === 401) {
        throw new Error('UNAUTHORIZED');
      }
      throw new Error(`Failed to fetch pending approvals: ${response.statusText}`);
    }
    return await response.json();
  }

  /**
   * Send an approval decision for a specific request.
   * @param {Object} approvalRequest - The approval decision
   * @param {string} approvalRequest.request_id - ID of the approval request
   * @param {boolean} approvalRequest.approved - Whether to approve (true) or deny (false)
   * @returns {Promise<{status: string, request_id: string}>} Result of the approval
   */
  async sendApproval(approvalRequest) {
    const response = await fetch(`${this.baseUrl}/approve`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      credentials: 'include',
      body: JSON.stringify(approvalRequest),
    });

    if (!response.ok) {
      if (response.status === 401) {
        throw new Error('UNAUTHORIZED');
      }
      throw new Error(`Failed to send approval: ${response.statusText}`);
    }

    return await response.json();
  }

  /**
   * Approve a pending request.
   * @param {string} requestId - ID of the approval request to approve
   * @returns {Promise<{status: string, request_id: string}>} Result of the approval
   */
  async approve(requestId) {
    return this.sendApproval({
      request_id: requestId,
      approved: true,
    });
  }

  /**
   * Deny a pending request.
   * @param {string} requestId - ID of the approval request to deny
   * @returns {Promise<{status: string, request_id: string}>} Result of the denial
   */
  async deny(requestId) {
    return this.sendApproval({
      request_id: requestId,
      approved: false,
    });
  }
}

// Singleton instance
export const approvalsClient = new ApprovalsClient();

export default approvalsClient;
