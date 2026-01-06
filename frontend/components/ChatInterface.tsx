"use client";

import React, { useState } from 'react';
import { Send, BarChart2 } from 'lucide-react';
import { A2UIRenderer } from './A2UIRenderer';
import { SDUIComponent } from '../types/sdui';

interface ChatMessage {
    role: 'user' | 'assistant';
    content?: string;
    component?: SDUIComponent;
}

export function ChatInterface() {
    const [messages, setMessages] = useState<ChatMessage[]>([
        { role: 'assistant', content: "I've analyzed your data. You can ask me to show 'Margins', 'Picking Slips', or a 'Summary'." }
    ]);
    const [inputValue, setInputValue] = useState("");
    const [loading, setLoading] = useState(false);

    const handleSend = async () => {
        if (!inputValue.trim()) return;

        const userMsg = inputValue;
        setInputValue("");
        setMessages(prev => [...prev, { role: 'user', content: userMsg }]);
        setLoading(true);

        try {
            const res = await fetch('http://localhost:8000/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: userMsg })
            });
            const data = await res.json();

            // The backend returns an SDUI Component JSON
            setMessages(prev => [...prev, { role: 'assistant', component: data }]);
        } catch (e) {
            console.error(e);
            setMessages(prev => [...prev, { role: 'assistant', content: "Error connecting to analyst." }]);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="flex flex-col h-screen bg-gray-50">
            {/* Header */}
            <div className="bg-white border-b px-6 py-4 flex items-center shadow-sm z-10">
                <div className="p-2 bg-indigo-100 rounded-lg mr-3">
                    <BarChart2 className="w-6 h-6 text-indigo-600" />
                </div>
                <div>
                    <h1 className="text-xl font-bold text-gray-900">AI Business Analyst</h1>
                    <p className="text-sm text-gray-500">Ask questions about your data</p>
                </div>
            </div>

            {/* Chat Area */}
            <div className="flex-1 overflow-y-auto p-6 space-y-6">
                {messages.map((msg, idx) => (
                    <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                        <div className={`${msg.role === 'user' ? 'max-w-lg bg-indigo-600 text-white rounded-2xl rounded-tr-none px-6 py-3' : 'max-w-[90%] w-full'}`}>
                            {msg.content && <p>{msg.content}</p>}
                            {msg.component && (
                                <div className="mt-2 w-full">
                                    <A2UIRenderer component={msg.component} />
                                </div>
                            )}
                        </div>
                    </div>
                ))}
                {loading && (
                    <div className="flex justify-start">
                        <div className="bg-white p-4 rounded-2xl shadow-sm">
                            <div className="flex space-x-2">
                                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" />
                                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce delay-75" />
                                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce delay-150" />
                            </div>
                        </div>
                    </div>
                )}
            </div>

            {/* Input Area */}
            <div className="bg-white border-t p-4">
                <div className="max-w-4xl mx-auto flex space-x-4">
                    <input
                        type="text"
                        className="flex-1 border border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-indigo-500 shadow-sm"
                        placeholder="Type 'Show margins' or 'List picking slips'..."
                        value={inputValue}
                        onChange={(e) => setInputValue(e.target.value)}
                        onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                    />
                    <button
                        onClick={handleSend}
                        disabled={loading}
                        className="bg-indigo-600 text-white px-6 py-3 rounded-xl font-medium hover:bg-indigo-700 transition-colors shadow-sm disabled:opacity-50 flex items-center"
                    >
                        <Send className="w-5 h-5 mr-2" />
                        Send
                    </button>
                </div>
            </div>
        </div>
    );
}
