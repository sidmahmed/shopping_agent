import { useChat } from "../../hooks/useChat";
import { useAppStore } from "../../store/appStore";

export function ApprovalCard() {
  const { sendMessage } = useChat();
  const setNeedsListReview = useAppStore((s) => s.setNeedsListReview);

  const handleApprove = () => {
    setNeedsListReview(false);
    sendMessage("Approve the shopping list and finalize it.");
  };

  const handleReject = () => {
    setNeedsListReview(false);
    sendMessage("Regenerate the shopping list with different items.");
  };

  const handleEdit = () => {
    const adj = prompt("Describe the changes you'd like:");
    if (adj) {
      setNeedsListReview(false);
      sendMessage(`Edit the shopping list: ${adj}`);
    }
  };

  return (
    <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 mb-3 mx-2">
      <p className="text-sm font-medium text-amber-800 mb-3">
        Shopping list ready for review
      </p>
      <div className="flex gap-2">
        <button
          onClick={handleApprove}
          className="px-3 py-1.5 text-xs font-medium bg-green-600 text-white rounded hover:bg-green-700"
        >
          Looks Good
        </button>
        <button
          onClick={handleEdit}
          className="px-3 py-1.5 text-xs font-medium bg-amber-600 text-white rounded hover:bg-amber-700"
        >
          Edit
        </button>
        <button
          onClick={handleReject}
          className="px-3 py-1.5 text-xs font-medium bg-gray-500 text-white rounded hover:bg-gray-600"
        >
          Regenerate
        </button>
      </div>
    </div>
  );
}
