"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

import { ChatPanel } from "../components/ChatPanel";

export default function HomePage() {
  const [client] = useState(() => new QueryClient());

  return (
    <QueryClientProvider client={client}>
      <main className="px-6">
        <ChatPanel />
      </main>
    </QueryClientProvider>
  );
}

