import { Layout } from "./components/shared/Layout";
import { ChatPanel } from "./components/chat/ChatPanel";
import { DashboardPanel } from "./components/dashboard/DashboardPanel";

export default function App() {
  return (
    <Layout>
      <div className="w-2/5 min-w-[320px]">
        <ChatPanel />
      </div>
      <div className="w-3/5">
        <DashboardPanel />
      </div>
    </Layout>
  );
}
