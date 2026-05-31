import { message } from "antd";
import { SetStateAction, useCallback } from "react";

import { Message } from "../types/chat.types";


const BUSY_MESSAGE = "服务繁忙，请稍后重试。";
const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

interface UseStreamChatProps {
  currentThreadId: string;
  agentId: string;
  setMessages: (value: SetStateAction<Message[]>) => void;
  isStreaming: boolean;
  setIsStreaming: (value: boolean) => void;
}

interface StreamStartOptions {
  aiMessageId?: string;
  skipInitialMessages?: boolean;
}

const persistMessages = (threadId: string, nextMessages: Message[]) => {
  if (threadId) {
    localStorage.setItem(`chatMessages-${threadId}`, JSON.stringify(nextMessages));
  }
};

const createAiPlaceholder = (id?: string): Message => ({
  id: id || `ai_${Date.now()}`,
  type: "ai",
  content: "",
});

export const useStreamChat = ({
  currentThreadId,
  agentId,
  setMessages,
  isStreaming,
  setIsStreaming,
}: UseStreamChatProps) => {
  const updateAiMessageById = (
    threadId: string,
    aiMessageId: string,
    updater: (message: Message) => Message
  ) => {
    setMessages((prev) => {
      const next = [...prev];
      const aiIndex = next.findIndex((item) => item.id === aiMessageId);

      if (aiIndex === -1) {
        next.push(updater(createAiPlaceholder(aiMessageId)));
      } else {
        next[aiIndex] = updater(next[aiIndex]);
      }

      persistMessages(threadId, next);
      return next;
    });
  };

  const mergeAssistantContent = (current: string, incoming: string) => {
    if (!incoming) return current;
    if (!current) return incoming;
    if (incoming === current || current.includes(incoming)) return current;
    if (incoming.includes(current)) return incoming;
    return current;
  };

  const handleStream = useCallback(async (
    input: string,
    threadIdOverride?: string,
    options?: StreamStartOptions
  ) => {
    const requestThreadId = threadIdOverride || currentThreadId;
    if (!input.trim() || isStreaming || !requestThreadId) return;

    setIsStreaming(true);
    let buffer = "";
    let hasAssistantContent = false;
    const userMessageId = `user_${Date.now()}`;
    const aiMessageId =
      options?.aiMessageId ||
      `ai_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;

    const initialMessages: Message[] = [
      {
        id: userMessageId,
        type: "user",
        content: input,
      },
      createAiPlaceholder(aiMessageId),
    ];

    if (!options?.skipInitialMessages) {
      setMessages((prev) => {
        const next = [...prev, ...initialMessages];
        persistMessages(requestThreadId, next);
        return next;
      });
    }

    try {
      const response = await fetch(`${API_BASE_URL}/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          thread_id: requestThreadId,
          role: "user",
          message: input,
          agent_id: agentId,
        }),
      });

      if (!response.ok) {
        throw new Error(`Request failed with status ${response.status}`);
      }

      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error("Response body is empty.");
      }

      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;

          const raw = line.replace("data: ", "").trim();
          if (!raw) continue;

          let data;
          try {
            data = JSON.parse(raw);
          } catch (error) {
            console.error("Invalid stream event:", raw, error);
            handleErrorData(requestThreadId, aiMessageId, BUSY_MESSAGE);
            await reader.cancel();
            return;
          }

          if (data.type === "message") {
            const incomingContent = data.content?.content || "";
            if (incomingContent) {
              hasAssistantContent = true;
            }
            handleMessageData(requestThreadId, aiMessageId, data.content);
          }

          if (data.type === "token") {
            if (data.content) {
              hasAssistantContent = true;
            }
            handleTokenData(requestThreadId, aiMessageId, data.content);
          }

          if (data.type === "error") {
            handleErrorData(requestThreadId, aiMessageId, data.content || BUSY_MESSAGE);
            await reader.cancel();
            return;
          }

          if (data.type === "end") {
            if (!hasAssistantContent) {
              handleErrorData(requestThreadId, aiMessageId, BUSY_MESSAGE);
            }
            await reader.cancel();
            return;
          }
        }
      }
    } catch (error) {
      console.error("Request failed:", error);
      handleErrorData(requestThreadId, aiMessageId, BUSY_MESSAGE);
      message.error(BUSY_MESSAGE);
    } finally {
      setIsStreaming(false);
    }
  }, [agentId, currentThreadId, isStreaming, setIsStreaming, setMessages]);

  const handleMessageData = (threadId: string, aiMessageId: string, content: any) => {
    if (!content || content.type === "tool" || content.tool_calls?.length > 0) {
      return;
    }

    if (content.type === "ai" && content.content) {
      updateAiMessageById(threadId, aiMessageId, (msg) => ({
        ...msg,
        type: "ai",
        content: mergeAssistantContent(msg.content, content.content),
      }));
    }
  };

  const handleTokenData = (threadId: string, aiMessageId: string, token: string) => {
    updateAiMessageById(threadId, aiMessageId, (msg) => ({
      ...msg,
      type: "ai",
      content: msg.content + token,
    }));
  };

  const handleErrorData = (threadId: string, aiMessageId: string, content: string) => {
    updateAiMessageById(threadId, aiMessageId, (msg) => ({
      ...msg,
      type: "ai",
      content: content || BUSY_MESSAGE,
    }));
  };

  return { handleStream };
};
