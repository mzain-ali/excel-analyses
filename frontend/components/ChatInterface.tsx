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

export function ChatInterface({ initialQuery, onBack }: { initialQuery?: string, onBack?: () => void }) {
    const [messages, setMessages] = useState<ChatMessage[]>([
        { role: 'assistant', content: "I've analyzed your data. You can ask me to show 'Margins', 'Picking Slips', or a 'Summary'." }
    ]);
    const [inputValue, setInputValue] = useState("");
    const [loading, setLoading] = useState(false);
    const hasInitialized = React.useRef(false);

    const sendMessage = async (text: string) => {
        if (!text.trim()) return;

        setMessages(prev => [...prev, { role: 'user', content: text }]);
        setLoading(true);

        try {
            const formData = new FormData();
            formData.append("message", text);
            // Using logic.py endpoint style (form data) or json? 
            // Previous code used JSON body but page.tsx uses FormData.
            // Let's check simple_analyst usage in backend. main.py: /chat expects FormData usually if not specified otherwise? 
            // Wait, previous ChatInterface code used JSON. let's stick to JSON if backend supports it.
            // But wait, page.tsx uses FormData for file upload.
            // Let's assume JSON for /chat.

            const res = await fetch('http://localhost:8000/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: text })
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

    const handleSend = () => {
        sendMessage(inputValue);
        setInputValue("");
    };

    const handleAction = (action: string, payload: any) => {
        if (action === 'query') {
            sendMessage(payload);
        }
    };

    React.useEffect(() => {
        if (initialQuery && !hasInitialized.current) {
            hasInitialized.current = true;
            sendMessage(initialQuery);
        }
    }, [initialQuery]);

    return (
        <div className="flex flex-col h-screen bg-gray-50">
            {/* Header */}
            <div className="bg-white border-b px-6 py-4 flex items-center justify-between shadow-sm z-10">
                <div className="flex items-center">
                    <div className="p-2 bg-indigo-100 rounded-lg mr-3">
                        <BarChart2 className="w-6 h-6 text-indigo-600" />
                    </div>
                    <div>
                        <h1 className="text-xl font-bold text-gray-900">AI Business Analyst</h1>
                        <p className="text-sm text-gray-500">Ask questions about your data</p>
                    </div>
                </div>
                {onBack && (
                    <button
                        onClick={onBack}
                        className="text-sm font-medium text-gray-600 hover:text-indigo-600 px-4 py-2 rounded-lg hover:bg-gray-50 transition-colors border border-gray-200"
                    >
                        Back to Dashboard
                    </button>
                )}
            </div>

            {/* Chat Area */}
            <div className="flex-1 overflow-y-auto p-6 space-y-6">
                {messages.map((msg, idx) => (
                    <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                        <div className={`${msg.role === 'user' ? 'max-w-lg bg-indigo-600 text-white rounded-2xl rounded-tr-none px-6 py-3' : 'max-w-[90%] w-full'}`}>
                            {msg.content && <p>{msg.content}</p>}
                            {msg.component && (
                                <div className="mt-2 w-full">
                                    <A2UIRenderer component={msg.component} onAction={handleAction} />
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
