import React, { useEffect, useRef, useState } from "react";
import { v4 as uuidv4 } from "uuid";

import { useLayoutContext } from "../../layout-context";
import useChatActions from "../hooks/useChatActions";
import { useStreamChat } from "../hooks/useStreamChat";
import { ChatComponentProps, Message } from "../types/chat.types";
import MessageBubble from "./MessageBubble";
import MessageInput from "./MessageInput";


let globalPendingMessage: { threadId: string; text: string } | null = null;

const sanitizeStoredMessages = (value: string | null): Message[] => {
  if (!value) return [];
  try {
    const parsed = JSON.parse(value);
    if (!Array.isArray(parsed)) return [];
    return parsed
      .map((msg: Message) => ({
        ...msg,
        toolCall: undefined,
      }))
      .filter((msg: Message) => {
        if (!msg || !msg.id || !msg.type) return false;
        if (msg.type === "ai" && !msg.content) return false;
        return true;
      });
  } catch {
    return [];
  }
};

const ChatComponent: React.FC<ChatComponentProps> = ({ threadId }) => {
  const activeThreadId = threadId || "";
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const pendingMessageRef = useRef<string | null>(null);
  const chatMessagesRef = useRef<HTMLDivElement | null>(null);
  const previousMessageCountRef = useRef(0);
  const { agentId, currentThreadId, setCurrentThreadId } = useLayoutContext();

  const { handleNewChat } = useChatActions({
    setMessages,
    setInput,
    isStreaming,
    setIsStreaming,
  });

  useEffect(() => {
    const container = chatMessagesRef.current;
    if (!container) return;

    const currentCount = messages.length;
    const previousCount = previousMessageCountRef.current;

    if (currentCount > previousCount) {
      container.scrollTo({
        top: container.scrollHeight,
        behavior: previousCount === 0 ? "auto" : "smooth",
      });
    }

    previousMessageCountRef.current = currentCount;
  }, [messages]);

  useEffect(() => {
    if (messages.length > 0 && activeThreadId) {
      localStorage.setItem(
        `chatMessages-${activeThreadId}`,
        JSON.stringify(messages)
      );
    }
  }, [messages, activeThreadId]);

  useEffect(() => {
    previousMessageCountRef.current = 0;
    setIsStreaming(false);

    if (!activeThreadId) {
      handleNewChat();
      return;
    }

    const storageKey = `chatMessages-${activeThreadId}`;
    const nextMessages = sanitizeStoredMessages(localStorage.getItem(storageKey));
    setMessages(nextMessages);
    if (nextMessages.length === 0) {
      localStorage.removeItem(storageKey);
    }
  }, [activeThreadId, handleNewChat, setIsStreaming]);

  const { handleStream } = useStreamChat({
    currentThreadId: activeThreadId || currentThreadId,
    agentId,
    setMessages,
    isStreaming,
    setIsStreaming,
  });

  useEffect(() => {
    if (!activeThreadId) return;

    const pendingKey = `pendingMessage-${activeThreadId}`;
    const pendingAiKey = `pendingAiMessageId-${activeThreadId}`;
    const pendingFromGlobal = globalPendingMessage;

    if (
      pendingFromGlobal &&
      pendingFromGlobal.threadId === activeThreadId &&
      pendingFromGlobal.text
    ) {
      const pendingAiMessageId =
        sessionStorage.getItem(pendingAiKey) || undefined;
      globalPendingMessage = null;
      pendingMessageRef.current = null;
      sessionStorage.removeItem(pendingKey);
      handleStream(pendingFromGlobal.text, activeThreadId, {
        aiMessageId: pendingAiMessageId,
        skipInitialMessages: true,
      });
      sessionStorage.removeItem(pendingAiKey);
      return;
    }

    const pendingMessage =
      pendingMessageRef.current || sessionStorage.getItem(pendingKey);
    if (!pendingMessage) return;

    const pendingAiMessageId =
      sessionStorage.getItem(pendingAiKey) || undefined;
    pendingMessageRef.current = null;
    sessionStorage.removeItem(pendingKey);
    handleStream(pendingMessage, activeThreadId, {
      aiMessageId: pendingAiMessageId,
      skipInitialMessages: true,
    });
    sessionStorage.removeItem(pendingAiKey);
  }, [activeThreadId, handleStream]);

  const handleSend = async () => {
    if (!input.trim() || isStreaming) return;

    const messageText = input;
    const nextThreadId = activeThreadId || uuidv4();
    setInput("");

    if (!activeThreadId) {
      const aiPlaceholderId = `ai_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
      const draftMessages: Message[] = [
        {
          id: `user_${Date.now()}`,
          type: "user",
          content: messageText,
        },
        {
          id: aiPlaceholderId,
          type: "ai",
          content: "",
        },
      ];

      globalPendingMessage = { threadId: nextThreadId, text: messageText };
      setCurrentThreadId(nextThreadId);
      sessionStorage.setItem(`pendingMessage-${nextThreadId}`, messageText);
      sessionStorage.setItem(`pendingAiMessageId-${nextThreadId}`, aiPlaceholderId);
      localStorage.setItem(
        `chatMessages-${nextThreadId}`,
        JSON.stringify(draftMessages)
      );
      pendingMessageRef.current = messageText;
      window.dispatchEvent(
        new CustomEvent("add-session", {
          detail: { threadId: nextThreadId, msg: messageText },
        })
      );
      return;
    }

    await handleStream(messageText, nextThreadId);
  };

  return (
    <div className="flex h-full min-h-0 min-w-0 flex-col">
      <div
        ref={chatMessagesRef}
        className="enterprise-scrollbar min-h-[420px] flex-1 overflow-y-auto px-5 py-5 md:px-6"
      >
        {messages.length === 0 && (
          <div className="flex min-h-full flex-col items-center justify-center space-y-4 text-center">
            <div className="text-3xl font-extrabold text-[var(--text-main)]">
              欢迎使用企业知识库智能体
            </div>
            <div className="max-w-2xl text-base leading-8 text-[var(--text-soft)]">
              你可以查询员工信息、部门资料、员工手册和入职流程，也可以先在右侧上传员工资料或企业文档，再回到这里直接发起检索与问答。
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} isStreaming={isStreaming} />
        ))}
      </div>

      <MessageInput
        input={input}
        setInput={setInput}
        handleSend={handleSend}
        isStreaming={isStreaming}
      />
    </div>
  );
};

export default ChatComponent;
