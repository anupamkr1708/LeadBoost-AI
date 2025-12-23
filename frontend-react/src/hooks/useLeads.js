// src/hooks/useLeads.js

import { useState } from "react";
import { processLeads } from "../api/client";

/**
 * Custom hook to manage lead processing lifecycle
 */
export function useLeads() {
  const [leads, setLeads] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  /**
   * Submit URLs to backend
   */
  const runLeadProcessing = async (urls, messageStyle = "professional") => {
    setLoading(true);
    setError(null);

    try {
      const response = await processLeads(urls, messageStyle);

      // Defensive: ensure array
      setLeads(Array.isArray(response.data) ? response.data : []);
    } catch (err) {
      setError(err.message || "Something went wrong");
      setLeads([]);
    } finally {
      setLoading(false);
    }
  };

  /**
   * Reset state (optional)
   */
  const resetLeads = () => {
    setLeads([]);
    setError(null);
  };

  return {
    leads,
    loading,
    error,
    runLeadProcessing,
    resetLeads,
  };
}
