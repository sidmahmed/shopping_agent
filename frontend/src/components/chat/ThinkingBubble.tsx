import { useState } from "react";

interface Props {
  reasoning: string;
  isStreaming: boolean;
}

export function ThinkingBubble({ reasoning, isStreaming }: Props) {
  const [isExpanded, setIsExpanded] = useState(false);
  const preview =
    reasoning.length > 120 ? reasoning.slice(0, 120) + "..." : reasoning;

  return (
    <div className="thinking-bubble">
      <button
        className="thinking-header"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <span>
          {isStreaming ? <span className="thinking-spinner" /> : "\uD83D\uDCA1"}
        </span>
        <span>
          {isStreaming
            ? "Thinking..."
            : `Thought process (${reasoning.length} chars)`}
        </span>
        <span className={`chevron ${isExpanded ? "expanded" : ""}`}>
          &#9654;
        </span>
      </button>
      {isExpanded && (
        <div className="thinking-content">
          <pre>{reasoning}</pre>
        </div>
      )}
      {!isExpanded && !isStreaming && (
        <div className="thinking-preview">{preview}</div>
      )}
    </div>
  );
}
