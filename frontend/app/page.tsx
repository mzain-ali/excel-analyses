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
  const [initialQuery, setInitialQuery] = useState<string | undefined>(undefined);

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

  const handleAction = (action: string, payload: any) => {
    if (action === 'query') {
      setInitialQuery(payload);
      setShowChat(true);
    }
  };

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
      // Note: We could stay on Dashboard here, but we default to chat for now.
      // Or we can stay on Dashboard and let user navigate?
      // For now, let's show the Dashboard first (returned by analyze), then they can click to chat.
      const data = await res.json();
      setUiData(data);
      setShowChat(false); // Stay on dashboard initially so they see the charts!

    } catch (err: any) {
      console.error("Upload error details:", err);
      setError(err.message || "An unexpected error occurred");
    } finally {
      setLoading(false);
    }
  };

  if (showChat) {
    return <ChatInterface initialQuery={initialQuery} onBack={() => setShowChat(false)} />;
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

      <A2UIRenderer component={uiData} onUpload={handleUpload} onAction={handleAction} />

      {/* Floating Chat Button - Only show if data is loaded (not upload zone) */}
      {uiData?.children?.[0]?.type !== 'upload-zone' && (
        <button
          onClick={() => setShowChat(true)}
          className="fixed bottom-8 right-8 bg-indigo-600 text-white p-4 rounded-full shadow-lg hover:bg-indigo-700 transition-all flex items-center space-x-2 z-40"
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
          </svg>
          <span className="font-medium">Ask AI</span>
        </button>
      )}
    </main>
  );
}
