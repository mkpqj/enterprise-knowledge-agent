import React from "react";
import { Button, Input } from "antd";

interface MessageInputProps {
  input: string;
  setInput: (value: string) => void;
  handleSend: () => void;
  isStreaming: boolean;
}

const MessageInput: React.FC<MessageInputProps> = ({
  input,
  setInput,
  handleSend,
  isStreaming,
}) => {
  return (
    <div className="min-w-0 border-t p-4">
      <div className="flex min-w-0 flex-col items-stretch gap-2 sm:flex-row sm:items-end">
        <div className="min-w-0 flex-1 overflow-hidden">
          <Input.TextArea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="请输入你的问题..."
            onKeyDown={(e) => {
              if (e.nativeEvent.isComposing || e.key !== "Enter") {
                return;
              }
              if (e.ctrlKey || e.shiftKey) {
                return;
              }
              e.preventDefault();
              handleSend();
            }}
            disabled={isStreaming}
            className="!block !w-full min-h-[80px] rounded-lg border border-gray-300 p-3 transition-colors focus:border-blue-500 focus:ring-blue-500"
            autoSize={{ minRows: 3, maxRows: 5 }}
          />
        </div>
        <Button
          type="primary"
          className="h-12 w-full shrink-0 rounded-lg bg-blue-500 px-6 font-semibold text-white shadow-md transition-colors hover:bg-blue-600 sm:h-24 sm:w-auto"
          onClick={handleSend}
          disabled={!input.trim() || isStreaming}
        >
          {isStreaming ? "生成中..." : "发送"}
        </Button>
      </div>
    </div>
  );
};

export default MessageInput;
