const API_BASE = ""; // Handled by Vite proxy in development

const getHeaders = () => {
  const token = localStorage.getItem("tax_token");
  const headers = {
    "Content-Type": "application/json",
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
};

const handleResponse = async (response, defaultError = "Request failed") => {
  let errorMessage = defaultError;
  
  if (!response.ok) {
    try {
      const contentType = response.headers.get("content-type");
      if (contentType && contentType.includes("application/json")) {
        const err = await response.json();
        errorMessage = err.detail || defaultError;
      } else {
        const text = await response.text();
        errorMessage = text || `Server error (${response.status}): ${response.statusText}`;
      }
    } catch (e) {
      errorMessage = `Server error (${response.status}): ${response.statusText}`;
    }
    throw new Error(errorMessage);
  }
  
  try {
    const contentType = response.headers.get("content-type");
    if (contentType && contentType.includes("application/json")) {
      return await response.json();
    }
    const text = await response.text();
    return text ? JSON.parse(text) : {};
  } catch (e) {
    throw new Error("Failed to parse response from server");
  }
};

export const api = {
  // Authentication
  async login(email, password) {
    const params = new URLSearchParams();
    params.append("username", email);
    params.append("password", password);
    
    const response = await fetch(`${API_BASE}/api/auth/login`, {
      method: "POST",
      headers: {
        "Content-Type": "application/x-www-form-urlencoded",
      },
      body: params.toString(),
    });
    
    const data = await handleResponse(response, "Login failed");
    localStorage.setItem("tax_token", data.access_token);
    return data;
  },

  async register(email, password, fullName) {
    const response = await fetch(`${API_BASE}/api/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password, full_name: fullName }),
    });
    
    return handleResponse(response, "Registration failed");
  },

  async getMe() {
    const response = await fetch(`${API_BASE}/api/auth/me`, {
      method: "GET",
      headers: getHeaders(),
    });
    if (!response.ok) {
      localStorage.removeItem("tax_token");
    }
    return handleResponse(response, "Session expired");
  },

  logout() {
    localStorage.removeItem("tax_token");
  },

  // Tax Profile
  async getProfile() {
    const response = await fetch(`${API_BASE}/api/profile`, {
      method: "GET",
      headers: getHeaders(),
    });
    return handleResponse(response, "Failed to load profile");
  },

  async updateProfile(profileData) {
    const response = await fetch(`${API_BASE}/api/profile`, {
      method: "PUT",
      headers: getHeaders(),
      body: JSON.stringify(profileData),
    });
    return handleResponse(response, "Failed to update profile");
  },

  async calculateTax() {
    const response = await fetch(`${API_BASE}/api/profile/calculate`, {
      method: "GET",
      headers: getHeaders(),
    });
    return handleResponse(response, "Failed to run calculations");
  },

  // File Upload
  async uploadDocument(sessionId, file) {
    const token = localStorage.getItem("tax_token");
    const formData = new FormData();
    formData.append("file", file);

    const headers = {};
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(
      `${API_BASE}/api/profile/upload?session_id=${sessionId}`,
      {
        method: "POST",
        headers,
        body: formData,
      }
    );

    return handleResponse(response, "Failed to upload document");
  },

  // Chat Sessions & Conversations
  async getSessions() {
    const response = await fetch(`${API_BASE}/api/chat/sessions`, {
      method: "GET",
      headers: getHeaders(),
    });
    return handleResponse(response, "Failed to load sessions");
  },

  async createSession(sessionId = null) {
    let url = `${API_BASE}/api/chat/sessions`;
    if (sessionId) {
      url += `?session_id=${sessionId}`;
    }
    const response = await fetch(url, {
      method: "POST",
      headers: getHeaders(),
    });
    return handleResponse(response, "Failed to create chat session");
  },

  async getSession(sessionId) {
    const response = await fetch(`${API_BASE}/api/chat/sessions/${sessionId}`, {
      method: "GET",
      headers: getHeaders(),
    });
    return handleResponse(response, "Failed to load chat thread");
  },

  async sendMessage(sessionId, message) {
    const response = await fetch(
      `${API_BASE}/api/chat/sessions/${sessionId}/message`,
      {
        method: "POST",
        headers: getHeaders(),
        body: JSON.stringify({ message }),
      }
    );
    return handleResponse(response, "Failed to send message");
  },
};
