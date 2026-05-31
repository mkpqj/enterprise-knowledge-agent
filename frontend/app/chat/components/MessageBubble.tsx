import React from "react";
import { Avatar, Spin } from "antd";
import { UserOutlined, RobotOutlined } from "@ant-design/icons";
import ReactMarkdown from "react-markdown";
import { Message } from "../types/chat.types";

interface MessageBubbleProps {
  message: Message;
  isStreaming: boolean;
}

const MessageBubble: React.FC<MessageBubbleProps> = ({ message, isStreaming }) => {
  const { type, content } = message;

  return (
    <div className={`mb-4 ${type === "user" ? "text-right flex justify-end" : "text-left"}`}>
      <div className={`flex ${type === "user" ? "flex-row-reverse" : "flex-row"} items-start gap-3 max-w-2xl`}>
        <Avatar
          size={40}
          className={`${type === "user" ? "bg-blue-500" : "bg-gray-500"} text-white`}
        >
          {type === "user" ? <UserOutlined /> : <RobotOutlined />}
        </Avatar>
        <div className={`p-3 rounded-lg ${type === "user" ? "bg-blue-50" : "bg-gray-50"} flex-1`}>
          {type === "ai" && isStreaming && content === "" ? (
            <div className="flex items-center gap-2 text-gray-500">
              <Spin size="small" />
              <span>正在生成回答...</span>
            </div>
          ) : (
            <ReactMarkdown>{content}</ReactMarkdown>
          )}
        </div>
      </div>
    </div>
  );
};

export default MessageBubble;
