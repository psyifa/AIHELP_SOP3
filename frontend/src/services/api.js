/**
 * API Service
 * Handle all API communications with backend
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
const API_VERSION = import.meta.env.VITE_API_VERSION || 'v1';
const API_URL = `${API_BASE_URL}/api/${API_VERSION}`;

class ApiService {
  /**
   * Generic request handler
   */
  async request(endpoint, options = {}) {
    const url = `${API_URL}${endpoint}`;
    
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    try {
      const response = await fetch(url, config);
      
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Request failed');
      }

      return await response.json();
    } catch (error) {
      console.error('API request failed:', error);
      throw error;
    }
  }

  /**
   * Send chat query
   */
  async sendQuery(query, useContext = true) {
    return this.request('/chat/query', {
      method: 'POST',
      body: JSON.stringify({
        query,
        use_context: useContext,
      }),
    });
  }

  /**
   * Get documents list
   */
  async getDocuments() {
    return this.request('/documents/list');
  }

  /**
   * Get documents statistics
   */
  async getStats() {
    return this.request('/documents/stats');
  }

  /**
   * Search documents
   */
  async searchDocuments(query, topK = 5) {
    return this.request(`/documents/search?query=${encodeURIComponent(query)}&top_k=${topK}`);
  }

  /**
   * Delete document
   */
  async deleteDocument(source) {
    return this.request(`/documents/${encodeURIComponent(source)}`, {
      method: 'DELETE',
    });
  }

  /**
   * Submit feedback
   */
  async submitFeedback(query, answer, rating, comment = null) {
    return this.request('/chat/feedback', {
      method: 'POST',
      body: JSON.stringify({
        query,
        answer,
        rating,
        comment,
      }),
    });
  }

  /**
   * Check health
   */
  async checkHealth() {
    return this.request('/chat/health');
  }

  /**
   * Health check for main API
   */
  async healthCheck() {
    try {
      const response = await fetch(`${API_BASE_URL}/health`);
      return await response.json();
    } catch (error) {
      console.error('Health check failed:', error);
      throw error;
    }
  }
}

export const apiService = new ApiService();
export default apiService;