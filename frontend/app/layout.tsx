"use client";

import React from "react";
import { Layout } from "antd";
import { useEffect, useState } from "react";
import { BarsOutlined } from "@ant-design/icons";
import { usePathname, useRouter } from "next/navigation";
import "./globals.css";
import { v4 as uuidv4 } from "uuid";
import { LayoutContext } from "./layout-context";
import SessionListItem from "./components/SessionListItem";
import AgentSelector from "./components/AgentSelector";
import SiderComponent from "./components/SiderComponent";

const { Header, Content } = Layout;

export default function RootLayout({ children }: { children: any }) {
  const router = useRouter();
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);
  const [sessions, setSessions] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("chatSessions") || "[]");
    } catch {
      return [];
    }
  });
  const [currentThreadId, setCurrentThreadId] = useState("");
  const [agentId, setAgentId] = useState("oa-assistant");

  useEffect(() => {
    const match = pathname.match(/^\/chat\/([^/?#]+)/);
    setCurrentThreadId(match ? decodeURIComponent(match[1]) : "");
  }, [pathname]);

  useEffect(() => {
    const addSession = (event: CustomEvent) => {
      const { threadId, msg } = event.detail;
      handleAddSession(threadId, msg);
    };
    window.addEventListener("add-session", addSession);
    return () => {
      window.removeEventListener("add-session", addSession);
    };
  }, []);

  const handleAddSession = (newThreadId: string, startMsg: string) => {
    if (!newThreadId) {
      newThreadId = uuidv4();
    }
    if (!startMsg) {
      startMsg = `新对话 ${new Date().toLocaleString()}`;
    }
    const newSession = {
      threadId: newThreadId,
      name: startMsg.substring(0, 12),
      lastUpdated: Date.now(),
    };
    setSessions((prev) => {
      const nextSessions = prev.some((session) => session.threadId === newThreadId)
        ? prev
        : [...prev, newSession];
      localStorage.setItem("chatSessions", JSON.stringify(nextSessions));
      return nextSessions;
    });
    setCurrentThreadId(newThreadId);
    router.push(`/chat/${newThreadId}`);
  };

  const handleDeleteSession = (delThreadId: string) => {
    const newSessions = sessions.filter(
      (session) => session.threadId !== delThreadId
    );
    setSessions(newSessions);
    localStorage.setItem("chatSessions", JSON.stringify(newSessions));
    localStorage.removeItem("chatMessages-" + delThreadId);
    if (newSessions.length > 0) {
      const nextThreadId = [...newSessions].reverse()[0]?.threadId || "";
      setCurrentThreadId(nextThreadId);
      router.push(`/chat/${nextThreadId}`);
    } else {
      setCurrentThreadId("");
      router.push("/chat");
    }
  };

  const handlerNewChat = () => {
    setCurrentThreadId("");
    router.push("/chat");
  };

  const selectAgent = (value: string) => {
    setAgentId(value);
    handlerNewChat();
  };

  const [items, setItems] = useState([]);
  useEffect(() => {
    const reversedSessions = [...sessions].reverse();
    setItems(() =>
      reversedSessions.map((session) => ({
        key: session.threadId,
        label: <SessionListItem session={session} onDelete={handleDeleteSession} />,
      }))
    );
  }, [sessions]);

  return (
    <LayoutContext.Provider
      value={{ agentId, setAgentId, currentThreadId, setCurrentThreadId }}
    >
      <html lang="zh-CN">
        <body className="h-screen overflow-hidden">
          <Layout style={{ minHeight: "100vh", height: "100vh" }}>
            <SiderComponent
              collapsed={collapsed}
              onCollapse={setCollapsed}
              sessions={sessions}
              handleDeleteSession={handleDeleteSession}
              handlerNewChat={handlerNewChat}
              items={items}
              onSelectSession={(key) => {
                setCurrentThreadId(key);
                router.push(`/chat/${key}`);
              }}
            />
            <Layout className="h-screen overflow-hidden">
              <Header className="flex shrink-0 flex-nowrap bg-white p-0">
                <BarsOutlined
                  onClick={() => setCollapsed(!collapsed)}
                  className="ml-4 text-xl"
                />
                <div className="ml-8 flex flex-none shrink-0 items-center">
                  <span className="text-base">智能体：</span>
                  <AgentSelector value={agentId} onChange={selectAgent} />
                </div>
              </Header>
              <Content className="m-4 min-h-0 overflow-y-auto bg-white p-6">
                {children}
              </Content>
            </Layout>
          </Layout>
        </body>
      </html>
    </LayoutContext.Provider>
  );
}
