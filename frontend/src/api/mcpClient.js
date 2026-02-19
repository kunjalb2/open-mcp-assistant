const API_BASE = import.meta.env.VITE_API_URL || '/api';

/**
 * MCP API Client for communicating with the backend
 */
export class MCPClient {
  constructor() {
    this.baseUrl = API_BASE;
  }

  /**
   * Send a chat message and get a streaming response
   * @param {string} message - User message
   * @param {Array} conversationHistory - Previous messages
   * @param {Function} onChunk - Callback for each chunk of response
   * @returns {Promise<void>}
   */
  async sendMessage(message, conversationHistory = [], onChunk) {
    const response = await fetch(`${this.baseUrl}/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      credentials: 'include',
      body: JSON.stringify({
        message,
        conversation_history: conversationHistory,
      }),
    });

    if (!response.ok) {
      if (response.status === 401) {
        // Unauthorized - redirect to login or trigger logout
        throw new Error('UNAUTHORIZED');
      }
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        onChunk(chunk);
      }
    } catch (error) {
      console.error('Stream reading error:', error);
      throw error;
    }
  }

  /**
   * Get list of available tools
   * @returns {Promise<Array>} List of tools
   */
  async getTools() {
    const response = await fetch(`${this.baseUrl}/tools`, {
      credentials: 'include',
    });
    if (!response.ok) {
      if (response.status === 401) {
        return null;
      }
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const data = await response.json();
    return data.tools;
  }

  /**
   * Health check
   * @returns {Promise<Object>} Health status
   */
  async healthCheck() {
    const response = await fetch(`${this.baseUrl}/chat/../health`, {
      credentials: 'include',
    });
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    return response.json();
  }
}

// Singleton instance
export const mcpClient = new MCPClient();
