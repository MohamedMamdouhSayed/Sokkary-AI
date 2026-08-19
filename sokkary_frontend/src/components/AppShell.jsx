import Sidebar from "./Sidebar";
import BottomNav from "./BottomNav";

export default function AppShell({ children }) {
  return (
    <div className="flex min-h-screen bg-brand-lightest">
      <Sidebar />
      <main className="flex-1 pb-20 md:pb-0">{children}</main>
      <BottomNav />
    </div>
  );
}
