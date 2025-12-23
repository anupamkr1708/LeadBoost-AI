// src/pages/FinderPage.jsx

import { useState } from "react";
import { useLeads } from "../hooks/useLeads";
import LeadCard from "../components/LeadCard";
import LoadingState from "../components/LoadingState";

export default function FinderPage() {
  const [urlsInput, setUrlsInput] = useState("");
  const [messageStyle, setMessageStyle] = useState("professional");

  const {
    leads,
    loading,
    error,
    runLeadProcessing,
  } = useLeads();

  const handleSubmit = async (e) => {
    e.preventDefault();

    const urls = urlsInput
      .split("\n")
      .map((u) => u.trim())
      .filter(Boolean);

    if (urls.length === 0) return;

    await runLeadProcessing(urls, messageStyle);
  };

  return (
    <div className="max-w-4xl mx-auto p-6 space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">
          Lead Intelligence Finder
        </h1>
        <p className="text-gray-600 mt-1">
          Enter company URLs to discover enriched leads, scores, and outreach messages.
        </p>
      </div>

      {/* Input Form */}
      <form
        onSubmit={handleSubmit}
        className="bg-white border rounded-lg p-4 space-y-4"
      >
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Company URLs (one per line)
          </label>
          <textarea
            rows={4}
            className="w-full border rounded-md p-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder={`https://example.com\nhttps://another-company.com`}
            value={urlsInput}
            onChange={(e) => setUrlsInput(e.target.value)}
          />
        </div>

        <div className="flex items-center justify-between">
          {/* Message Style */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Message Style
            </label>
            <select
              value={messageStyle}
              onChange={(e) => setMessageStyle(e.target.value)}
              className="border rounded-md p-2 text-sm"
            >
              <option value="professional">Professional</option>
              <option value="friendly">Friendly</option>
              <option value="short">Short</option>
            </select>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="bg-blue-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
          >
            {loading ? "Processing..." : "Process Leads"}
          </button>
        </div>
      </form>

      {/* Results */}
      <LoadingState
        loading={loading}
        error={error}
        isEmpty={!loading && leads.length === 0}
        emptyMessage="No leads processed yet."
      />

      <div className="space-y-4">
        {leads.map((lead, idx) => (
          <LeadCard key={idx} lead={lead} />
        ))}
      </div>
    </div>
  );
}
