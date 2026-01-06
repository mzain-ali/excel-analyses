"use client";

import { useState, useEffect } from "react";
import { A2UIRenderer } from "@/components/A2UIRenderer";
import { ChatInterface } from "@/components/ChatInterface";
import { SDUIComponent } from "@/types/sdui";

const API_URL = "http://localhost:8000"; // Should be env var

export default function Home() {
  const [uiData, setUiData] = useState<SDUIComponent | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showChat, setShowChat] = useState(false);

  // Initial state: Show Upload Zone
  const initialSchema: SDUIComponent = {
    type: "layout-grid",
    props: { className: "min-h-screen flex items-center justify-center bg-gray-50" },
    children: [
      {
        type: "upload-zone",
        props: {
          title: "AI Business Analyst",
          description: "Upload your Excel file to start chatting with your data."
        }
      }
    ]
  };

  useEffect(() => {
    setUiData(initialSchema);
  }, []);

  const handleUpload = async (files: FileList) => {
    if (!files || files.length === 0) return;

    setLoading(true);
    setError(null);
    const formData = new FormData();

    // Append all files with the same key "files"
    Array.from(files).forEach((file) => {
      formData.append("files", file);
    });

    try {
      console.log("Starting upload to:", `${API_URL}/analyze`);
      const res = await fetch(`${API_URL}/analyze`, {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const errText = await res.text();
        throw new Error(`Analysis failed: ${res.status} ${res.statusText} - ${errText}`);
      }

      // Backend returns the dashboard view, but we are switching to chat now.
      // We assume if 200 OK, the backend has stored the dataframe.
      console.log("Files processed successfully. Switching to Chat.");
      setShowChat(true);

    } catch (err: any) {
      console.error("Upload error details:", err);
      setError(err.message || "An unexpected error occurred");
    } finally {
      setLoading(false);
    }
  };

  if (showChat) {
    return <ChatInterface />;
  }

  if (!uiData) return null;

  return (
    <main className="min-h-screen bg-gray-50 font-sans text-gray-900">
      {loading && (
        <div className="fixed inset-0 bg-white/50 backdrop-blur-sm z-50 flex items-center justify-center">
          <div className="flex flex-col items-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600 mb-4"></div>
            <p className="text-indigo-600 font-medium">Analyzing Data...</p>
          </div>
        </div>
      )}

      {error && (
        <div className="fixed top-4 left-1/2 transform -translate-x-1/2 z-50 w-full max-w-md">
          <div className="bg-red-50 border-l-4 border-red-500 p-4 shadow-lg rounded-r">
            <div className="flex">
              <div className="flex-shrink-0">
                <svg className="h-5 w-5 text-red-500" viewBox="0 0 20 20" fill="currentColor">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                </svg>
              </div>
              <div className="ml-3">
                <p className="text-sm text-red-700 font-medium">Error</p>
                <p className="text-sm text-red-600 mt-1">{error}</p>
              </div>
              <div className="ml-auto pl-3">
                <button onClick={() => setError(null)} className="text-red-500 hover:text-red-700">✕</button>
              </div>
            </div>
          </div>
        </div>
      )}

      <A2UIRenderer component={uiData} onUpload={handleUpload} />
    </main>
  );
}
