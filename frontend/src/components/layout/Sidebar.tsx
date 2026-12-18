import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Map,
  Network,
  BookOpenCheck,
  BarChart3,
  Library,
  Settings,
  LogOut,
} from "lucide-react";
import Logo from "./Logo";
import { useAuth } from "../../context/AuthContext";

const links = [
  ["/dashboard", "Overview", LayoutDashboard],
  ["/roadmap", "Roadmap", Map],
  ["/knowledge-graph", "Knowledge graph", Network],
  ["/learn/sql", "Learn", BookOpenCheck],
  ["/progress", "Progress", BarChart3],
  ["/resources", "Resources", Library],
] as const;

export default function Sidebar() {
  const { user, logout } = useAuth();
  const initial = user?.name.trim().charAt(0).toUpperCase() || "A";

  return (
    <aside className="sidebar">
      <div className="side-top">
        <Logo />
      </div>
      <div className="side-section">
        <span className="side-label">WORKSPACE</span>
        {links.map(([to, label, Icon]) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) => `side-link ${isActive ? "active" : ""}`}
          >
            <Icon size={17} />
            <span>{label}</span>
          </NavLink>
        ))}
      </div>
      <div className="side-bottom">
        <div className="profile">
          <div className="avatar">{initial}</div>
          <div>
            <strong>{user?.name ?? "Learner"}</strong>
            <span>{user?.email ?? "Signed in"}</span>
          </div>
        </div>
        <NavLink to="/onboarding" className="side-link">
          <Settings size={17} />
          <span>Preferences</span>
        </NavLink>
        <button type="button" className="side-link sidebar-logout" onClick={logout}>
          <LogOut size={17} />
          <span>Log out</span>
        </button>
      </div>
    </aside>
  );
}
