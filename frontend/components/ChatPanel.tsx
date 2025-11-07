// @ts-nocheck
"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import axios from "axios";

type Message = {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: Record<string, unknown>[];
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000/api";

export function ChatPanel() {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const queryMutation = useMutation({
    mutationFn: async (question: string) => {
      const response = await axios.post(`${API_BASE}/query`, { question });
      return response.data;
    },
    onSuccess: (data) => {
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: data.answer ?? "No answer returned",
          sources: data.sources,
        },
      ]);
    },
  });

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const question = input.trim();
    if (!question) return;

    setMessages((prev) => [
      ...prev,
      { id: crypto.randomUUID(), role: "user", content: question },
    ]);
    setInput("");
    queryMutation.mutate(question);
  };

  const handleUpload: React.ChangeEventHandler<HTMLInputElement> = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    await axios.post(`${API_BASE}/upload`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });

    setMessages((prev) => [
      ...prev,
      {
        id: crypto.randomUUID(),
        role: "assistant",
        content: `Uploaded ${file.name}. Ingestion will complete shortly.`,
      },
    ]);
  };

  useEffect(() => {
    let disposed = false;

    async function initAdkPlayground() {
      try {
        const { createAgentController } = await import(
          "@google-ai/generative-ai-adk-web"
        );
        if (disposed) return;
        await createAgentController({
          agentName: "medical_doc_agent",
          baseUrl: process.env.NEXT_PUBLIC_ADK_URL ?? "http://localhost:8000",
        });
      } catch (error) {
        console.warn("Failed to initialize ADK playground", error);
      }
    }

    initAdkPlayground();
    return () => {
      disposed = true;
    };
  }, []);

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-6 py-10">
      <header>
        <h1 className="text-3xl font-semibold">AskDocs</h1>
        <p className="mt-2 text-sm text-slate-400">
          Upload encounter notes or reports and ask grounded clinical questions.
        </p>
      </header>

      <div className="flex items-center gap-3">
        <button
          type="button"
          className="rounded border border-slate-700 px-3 py-2 text-sm"
          onClick={() => fileInputRef.current?.click()}
        >
          Upload Document
        </button>
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.txt,.md,.json"
          className="hidden"
          onChange={handleUpload}
        />
      </div>

      <section className="flex flex-col gap-4 rounded border border-slate-800 bg-slate-900/40 p-4">
        {messages.length === 0 ? (
          <p className="text-sm text-slate-500">
            Upload a document and ask a question to get started.
          </p>
        ) : (
          messages.map((message) => (
            <article key={message.id} className="rounded bg-slate-900/60 p-3">
              <div className="text-xs uppercase text-slate-500">
                {message.role === "user" ? "You" : "AskDocs"}
              </div>
              <p className="mt-1 whitespace-pre-wrap text-sm">{message.content}</p>
              {message.sources && message.sources.length > 0 && (
                <details className="mt-2 text-xs text-slate-400">
                  <summary>Sources</summary>
                  <pre className="mt-1 overflow-auto rounded bg-slate-950/50 p-2 text-[11px]">
                    {JSON.stringify(message.sources, null, 2)}
                  </pre>
                </details>
              )}
            </article>
          ))
        )}
      </section>

      <form onSubmit={handleSubmit} className="flex gap-3">
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Ask a clinical question..."
          className="flex-1 rounded border border-slate-800 bg-slate-900 px-3 py-2 text-sm text-slate-50"
        />
        <button
          type="submit"
          className="rounded bg-emerald-500 px-4 py-2 text-sm font-medium text-emerald-950"
          disabled={queryMutation.isPending}
        >
          {queryMutation.isPending ? "Thinking..." : "Send"}
        </button>
      </form>
    </div>
  );
}

