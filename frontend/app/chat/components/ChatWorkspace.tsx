"use client";

import React from "react";

import ChatComponent from "./ChatComponent";
import DocumentImportPanel from "./DocumentImportPanel";

interface ChatWorkspaceProps {
  threadId: string;
}

const ChatWorkspace: React.FC<ChatWorkspaceProps> = ({ threadId }) => {
  return (
    <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[minmax(0,1fr)_360px]">
      <section className="min-w-0 overflow-hidden rounded-2xl border border-slate-200 bg-white">
        <div className="border-b border-slate-200 px-6 py-5">
          <div className="text-sm font-semibold text-slate-700">
            企业知识助手工作台
          </div>
          <div className="mt-2 break-words text-sm leading-6 text-slate-500">
            左侧继续聊天问答，右侧上传员工资料或企业文档。
          </div>
        </div>
        <ChatComponent threadId={threadId} />
      </section>

      <aside className="min-w-0 lg:sticky lg:top-4">
        <DocumentImportPanel />
      </aside>
    </div>
  );
};

export default ChatWorkspace;
