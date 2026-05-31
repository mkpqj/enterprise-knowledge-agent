"use client";

import React from "react";
import ChatWorkspace from "../components/ChatWorkspace";

interface Props {
  params: { threadId: string };
}

export default function ChatPage({ params }: Props) {
  return (
    <ChatWorkspace
      key={params.threadId}
      threadId={params.threadId}
    />
  );
}
