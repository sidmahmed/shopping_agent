import { MessageList } from "./MessageList";
import { ChatInput } from "./ChatInput";

export function ChatPanel() {
  return (
    <div className="flex flex-col h-full border-r border-gray-200">
      <MessageList />
      <ChatInput />
    </div>
  );
}
