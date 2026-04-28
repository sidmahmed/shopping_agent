export function StreamingIndicator({ status }: { status: string }) {
  if (!status) return null;
  return (
    <div className="flex justify-start mb-2">
      <div className="bg-blue-50 text-blue-700 text-xs px-3 py-1.5 rounded-full flex items-center gap-2">
        <span className="thinking-spinner" />
        <span>{status}</span>
      </div>
    </div>
  );
}
