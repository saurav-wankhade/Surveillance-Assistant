import { Outlet } from "react-router-dom";
import Sidebar from "./sidebar.tsx";

export default function AppLayout() {
  return (
    <div className="flex min-h-screen bg-cream">
      <Sidebar />

      <main className="min-w-0 flex-1">
        <Outlet />
      </main>
    </div>
  );
}