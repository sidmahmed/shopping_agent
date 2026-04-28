import { useEffect, useRef } from "react";
import { useAppStore } from "../../store/appStore";
import { MessageBubble } from "./MessageBubble";
import { ThinkingBubble } from "./ThinkingBubble";
import { StreamingIndicator } from "./StreamingIndicator";
import { ApprovalCard } from "./ApprovalCard";
import { Markdown } from "./Markdown";

export function MessageList() {
  const messages = useAppStore((s) => s.messages);
  const isStreaming = useAppStore((s) => s.isStreaming);
  const streamingContent = useAppStore((s) => s.streamingContent);
  const reasoningContent = useAppStore((s) => s.reasoningContent);
  const toolStatus = useAppStore((s) => s.toolStatus);
  const needsListReview = useAppStore((s) => s.needsListReview);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent, reasoningContent, toolStatus]);

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-1">
      {messages.length === 0 && (
        <div className="flex items-center justify-center h-full text-gray-400">
          <div className="text-center">
            <p className="text-lg font-medium mb-1">Welcome!</p>
            <p className="text-sm">
              Ask me to find products, create shopping lists, or suggest recipes.
            </p>
          </div>
        </div>
      )}

      {messages.map((msg) => (
        <MessageBubble key={msg.id} message={msg} />
      ))}

      {isStreaming && (
        <>
          {reasoningContent && (
            <div className="mb-2">
              <ThinkingBubble reasoning={reasoningContent} isStreaming />
            </div>
          )}
          <StreamingIndicator status={toolStatus} />
          {streamingContent && (
            <div className="flex justify-start mb-3">
              <div className="max-w-[85%] rounded-lg px-4 py-2.5 text-sm bg-gray-100 text-gray-900 animate-pulse">
                <Markdown>{streamingContent}</Markdown>
              </div>
            </div>
          )}
        </>
      )}

      {needsListReview && !isStreaming && <ApprovalCard />}

      <div ref={bottomRef} />
    </div>
  );
}
