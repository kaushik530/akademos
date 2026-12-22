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
  Pin,
  PinOff,
  X,
} from "lucide-react";
import Logo from "./Logo";
import { useAuth } from "../../context/AuthContext";

const links = [
  ["/dashboard", "Overview", LayoutDashboard],
  ["/roadmap", "Roadmap", Map],
  ["/knowledge-graph", "Knowledge graph", Network],
  ["/learn", "Learn", BookOpenCheck],
  ["/progress", "Progress", BarChart3],
  ["/resources", "Resources", Library],
] as const;

export default function Sidebar({
  id,
  open = true,
  pinned = true,
  mobile = false,
  onModeToggle,
  onMobileClose,
  onNavigate,
  onPointerEnter,
  onPointerLeave,
}: {
  id?: string;
  open?: boolean;
  pinned?: boolean;
  mobile?: boolean;
  onModeToggle?: () => void;
  onMobileClose?: () => void;
  onNavigate?: () => void;
  onPointerEnter?: () => void;
  onPointerLeave?: () => void;
} = {}) {
  const { user, logout } = useAuth();
  const initial = user?.name.trim().charAt(0).toUpperCase() || "A";

  return (
    <aside
      id={id}
      className="sidebar"
      aria-hidden={!open}
      inert={!open}
      onPointerEnter={onPointerEnter}
      onPointerLeave={onPointerLeave}
    >
      <div className="side-top">
        <div className="side-top-row">
          <button
            type="button"
            className="sidebar-mode-toggle"
            aria-label={pinned ? "Switch to auto-hide sidebar" : "Pin sidebar open"}
            aria-pressed={pinned}
            title={pinned ? "Pinned — click to enable edge reveal" : "Auto-hide — click to pin open"}
            onClick={onModeToggle}
          >
            {pinned ? <PinOff size={16} /> : <Pin size={16} />}
          </button>
          <Logo />
          {mobile && (
            <button
              type="button"
              className="sidebar-mobile-close"
              aria-label="Close navigation menu"
              onClick={onMobileClose}
            >
              <X size={18} />
            </button>
          )}
        </div>
        <span className="sidebar-mode-caption">
          {mobile ? "NAVIGATION" : pinned ? "PINNED SIDEBAR" : "EDGE REVEAL"}
        </span>
      </div>
      <div className="side-section">
        <span className="side-label">WORKSPACE</span>
        {links.map(([to, label, Icon]) => (
          <NavLink
            key={to}
            to={to}
            onClick={onNavigate}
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
        <NavLink to="/onboarding" className="side-link" onClick={onNavigate}>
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
