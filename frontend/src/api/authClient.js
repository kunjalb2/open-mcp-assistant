/**
 * Auth API client for authentication endpoints.
 * Uses httpOnly cookies for token storage.
 */

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/**
 * Auth client for user authentication operations.
 */
class AuthClient {
  /**
   * Register a new user.
   * @param {Object} data - Registration data
   * @param {string} data.email - User email
   * @param {string} data.password - User password (min 6 characters)
   * @param {string} data.first_name - User first name
   * @param {string} data.last_name - User last name
   * @returns {Promise<Object>} Auth response with token and user data
   */
  async register(data) {
    const response = await fetch(`${API_BASE_URL}/api/auth/register`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      credentials: 'include',
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Registration failed');
    }

    return response.json();
  }

  /**
   * Login with email and password.
   * @param {Object} data - Login data
   * @param {string} data.email - User email
   * @param {string} data.password - User password
   * @returns {Promise<Object>} Auth response with token and user data
   */
  async login(data) {
    const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      credentials: 'include',
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Login failed');
    }

    return response.json();
  }

  /**
   * Logout the current user.
   * @returns {Promise<Object>} Success message
   */
  async logout() {
    const response = await fetch(`${API_BASE_URL}/api/auth/logout`, {
      method: 'POST',
      credentials: 'include',
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Logout failed');
    }

    return response.json();
  }

  /**
   * Get current user information.
   * @returns {Promise<Object>} User data
   */
  async getMe() {
    const response = await fetch(`${API_BASE_URL}/api/auth/me`, {
      method: 'GET',
      credentials: 'include',
    });

    if (!response.ok) {
      if (response.status === 401) {
        return null;
      }
      const error = await response.json();
      throw new Error(error.detail || 'Failed to get user info');
    }

    return response.json();
  }
}

// Export singleton instance
export const authClient = new AuthClient();
export default authClient;
