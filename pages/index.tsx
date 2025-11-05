"use client"

import { useEffect, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkBreaks from 'remark-breaks';

export default function Home() {
    const [idea, setIdea] = useState<string>('…loading');

    useEffect(() => {
        // Replace EventSource with fetch streaming
        const controller = new AbortController();
        let acc = '';

        const streamFetch = async () => {
            try {
                const res = await fetch('http://localhost:8000/api', {
                    method: 'GET',
                    headers: { Accept: 'text/event-stream' },
                    signal: controller.signal,
                });

                if (!res.ok || !res.body) {
                    console.error('Fetch failed', res.status);
                    setIdea('Error: failed to connect');
                    return;
                }

                const reader = res.body.getReader();
                const decoder = new TextDecoder();
                let buf = '';

                while (true) {
                    const { value, done } = await reader.read();
                    if (done) break;
                    buf += decoder.decode(value, { stream: true });

                    // SSE format: lines separated by CRLF or LF. We extract "data: ..." lines.
                    const parts = buf.split(/\r?\n/);
                    // keep last partial line in buf
                    buf = parts.pop() || '';

                    for (const line of parts) {
                        if (!line) continue;
                        if (line.startsWith('data:')) {
                            let chunk = line.replace(/^data:\s?/, '');
                            // convert backend paragraph placeholder(s) into a single paragraph break
                            // collapse consecutive placeholders into one paragraph break
                            chunk = chunk.replace(/(?:__PARA__)+/g, '\n\n');
                            acc += chunk;
                            // update state with accumulated content so UI streams incrementally
                            setIdea(acc);
                        }
                        // ignore other SSE fields (event:, id:, etc.)
                    }
                }

                // flush any remaining buffer (if it contains a final data: line)
                if (buf.startsWith('data:')) {
                    let chunk = buf.replace(/^data:\s?/, '');
                    chunk = chunk.replace(/(?:__PARA__)+/g, '\n\n');
                    acc += chunk;
                    setIdea(acc);
                }
            } catch (err: any) {
                if (err.name === 'AbortError') return;
                console.error('Stream error', err);
                setIdea('Error: streaming failed');
            }
        };

        streamFetch();
        return () => { controller.abort(); };
    }, []);

    return (
        <main className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 dark:from-gray-900 dark:to-gray-800">
            <div className="container mx-auto px-4 py-12">
                {/* Header */}
                <header className="text-center mb-12">
                    <h1 className="text-5xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent mb-4">
                        Business Idea Generator
                    </h1>
                    <p className="text-gray-600 dark:text-gray-400 text-lg">
                        AI-powered innovation at your fingertips
                    </p>
                </header>

                {/* Content Card */}
                <div className="max-w-3xl mx-auto">
                    <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-xl p-8 backdrop-blur-lg bg-opacity-95">
                        {idea === '…loading' ? (
                            <div className="flex items-center justify-center py-12">
                                <div className="animate-pulse text-gray-400">
                                    Generating your NEW business idea...
                                </div>
                            </div>
                        ) : (
                            <div className="markdown-content text-gray-700 dark:text-gray-300">
                                <ReactMarkdown
                                    remarkPlugins={[remarkGfm, remarkBreaks]}
                                >
                                    {idea}
                                </ReactMarkdown>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </main>
    );
}