// src/api/client.js

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

/**
 * Generic API request wrapper
 */
async function apiRequest(endpoint, options = {}) {
  try {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(
        data?.message || `API Error: ${response.status}`
      );
    }

    return data;
  } catch (error) {
    console.error("API request failed:", error);
    throw error;
  }
}

/**
 * Process leads (main backend API)
 */
export async function processLeads(urls, messageStyle = "professional") {
  return apiRequest("/api/v1/leads/process", {
    method: "POST",
    body: JSON.stringify({
      urls,
      message_style: messageStyle,
    }),
  });
}

/**
 * Health check (optional)
 */
export async function healthCheck() {
  return apiRequest("/", {
    method: "GET",
  });
}
