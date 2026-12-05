import { create } from "zustand";
import { persist } from "zustand/middleware";

export interface SourceRef {
  provision_id: string;
  law_slug: string;
  anchor_id: string;
  label: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  sources?: SourceRef[];
  error?: string;
}

interface ChatState {
  messages: ChatMessage[];
  setMessages: (messages: ChatMessage[]) => void;
  clear: () => void;
}

// Recent chat history survives reloads (HANDOFF.md, section 2).
export const useChatStore = create<ChatState>()(
  persist(
    (set) => ({
      messages: [],
      setMessages: (messages) => set({ messages }),
      clear: () => set({ messages: [] }),
    }),
    { name: "abogad-ai-chat", partialize: (s) => ({ messages: s.messages.slice(-40) }) },
  ),
);
