
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  Radar,
  Bot,
  Radio,
  Activity,
  Crosshair,
  LogOut,
} from "lucide-react";

import { useAuth } from "../../context/AuthContext";

const navigation = [
  {
    label: "Overview",
    path: "/",
    icon: LayoutDashboard,
  },
  {
    label: "Events & Observations",
    path: "/events",
    icon: Radar,
  },
  {
    label: "AI Intelligence",
    path: "/assistant",
    icon: Bot,
  },
];

export default function Sidebar() {
  const location = useLocation();
  const navigate = useNavigate();
  const { logout, admin } = useAuth();

  async function handleLogout() {
    try {
      await logout();
      navigate("/login", { replace: true });
    } catch (error) {
      console.error("Logout failed:", error);
    }
  }

  return (
    <aside className="flex h-screen w-64 shrink-0 flex-col border-r border-[#D8D0B9] bg-[#EDE8D9]">
      <div className="border-b border-[#D8D0B9] px-6 py-6">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center border border-[#68775A] bg-[#68775A] text-[#FAF8F1]">
            <Crosshair size={22} />
          </div>

          <div>
            <h1 className="font-mono text-sm font-bold tracking-tight">
              SURVEILLANCE
            </h1>
            <p className="font-mono text-[9px] tracking-[0.15em] text-[#858477]">
              INTELLIGENCE SYSTEM
            </p>
          </div>
        </div>
      </div>

      <div className="mx-4 mt-6 border border-[#D8D0B9] bg-[#F4F0E5] p-3">
        <div className="mb-2 flex items-center gap-2">
          <Radio size={14} className="text-[#68775A]" />
          <span className="font-mono text-[10px] tracking-wider">
            SYSTEM STATUS
          </span>
        </div>

        <div className="flex items-center gap-2">
          <span className="h-2 w-2 bg-[#68775A]" />
          <span className="text-xs text-[#68775A]">
            Intelligence services ready
          </span>
        </div>
      </div>

      <div className="mt-8 px-4">
        <p className="mb-3 px-3 font-mono text-[10px] tracking-[0.15em] text-[#858477]">
          WORKSPACE
        </p>

        <nav className="space-y-1">
          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === "/"}
                className={() => {
                  const isAssistantActive =
                    item.path === "/assistant" &&
                    (location.pathname === "/assistant" ||
                      location.pathname.endsWith("/assistant"));

                  const isActive =
                    location.pathname === item.path || isAssistantActive;

                  return `flex items-center gap-3 border px-3 py-3 text-sm transition-colors ${
                    isActive
                      ? "border-[#68775A] bg-[#68775A] text-[#FAF8F1]"
                      : "border-transparent text-[#625F52] hover:border-[#D8D0B9] hover:bg-[#F4F0E5]"
                  }`;
                }}
              >
                <Icon size={17} strokeWidth={1.8} />
                {item.label}
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="mt-auto border-t border-[#D8D0B9] p-4">
        <div className="flex items-center gap-3 px-2 py-3 text-[#858477]">
          <Activity size={16} />
          <span className="font-mono text-[10px] tracking-wider">
            SURVEILLANCE NETWORK
          </span>
        </div>

        <div className="px-2 py-2">
          <p className="text-xs text-[#858477]">Signed in as</p>
          <p className="truncate text-sm font-medium text-[#302F28]">
            {admin?.username}
          </p>
        </div>

        <button
          onClick={handleLogout}
          className="flex w-full items-center gap-3 px-2 py-2 text-sm text-[#625F52] transition-colors hover:text-red-700"
        >
          <LogOut size={16} />
          Sign out
        </button>

        <p className="mt-4 font-mono text-[9px] text-[#A29B88]">
          SURVEILLANCE INTELLIGENCE / V1.0
        </p>
      </div>
    </aside>
  );
}
