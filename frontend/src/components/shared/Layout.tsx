import type { ReactNode } from "react";
import { useAppStore } from "../../store/appStore";

export function Layout({ children }: { children: ReactNode }) {
  const resetSession = useAppStore((s) => s.resetSession);

  return (
    <div className="h-screen flex flex-col bg-white">
      <header className="flex items-center justify-between px-6 py-3 border-b border-gray-200 bg-white shrink-0">
        <div className="flex items-center gap-3">
          <span className="text-xl">🛒</span>
          <h1 className="text-lg font-semibold text-gray-900">
            Grocery Shopping Assistant
          </h1>
          <span className="text-xs px-2 py-0.5 bg-blue-100 text-blue-700 rounded-full font-medium">
            Prototype
          </span>
        </div>
        <button
          onClick={resetSession}
          className="px-3 py-1.5 text-sm text-gray-600 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
        >
          New Chat
        </button>
      </header>
      <main className="flex-1 flex overflow-hidden">{children}</main>
    </div>
  );
}
