import { Markdown } from "./Markdown";
import { ThinkingBubble } from "./ThinkingBubble";
import type { ChatMessage } from "../../types";

interface Props {
  message: ChatMessage;
  isStreaming?: boolean;
}

export function MessageBubble({ message, isStreaming }: Props) {
  const isUser = message.role === "user";
  return (
    <div className="mb-3">
      {message.reasoning && (
        <div className="mb-2">
          <ThinkingBubble reasoning={message.reasoning} isStreaming={false} />
        </div>
      )}
      <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
        <div
          className={`max-w-[85%] rounded-lg px-4 py-2.5 text-sm ${
            isUser
              ? "bg-blue-600 text-white"
              : "bg-gray-100 text-gray-900"
          } ${isStreaming ? "animate-pulse" : ""}`}
        >
          {isUser ? (
            <p>{message.content}</p>
          ) : (
            <Markdown>{message.content}</Markdown>
          )}
        </div>
      </div>
    </div>
  );
}
