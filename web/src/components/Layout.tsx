import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth";
import type { Permission } from "../types";

const NAV: { to: string; label: string; permission: Permission; end?: boolean }[] = [
  { to: "/", label: "Overview", permission: "dashboard:read", end: true },
  { to: "/documents", label: "Documents", permission: "records:read" },
  { to: "/records", label: "Records", permission: "records:read" },
  { to: "/review", label: "Review queue", permission: "records:decide" },
  { to: "/audit", label: "Audit trail", permission: "audit:read" },
  { to: "/users", label: "Users", permission: "users:manage" },
];

export default function Layout() {
  const { user, can, signOut } = useAuth();
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true" />
          <div>
            <strong>Land Register</strong>
            <small>Digitization and validation</small>
          </div>
        </div>
        <nav aria-label="Main">
          {NAV.filter((item) => can(item.permission)).map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end}>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="me">
          <div>{user?.full_name}</div>
          <small>
            {user?.role}
            {user?.district ? ` · ${user.district}` : ""}
          </small>
          <button className="link" onClick={signOut}>Sign out</button>
        </div>
      </aside>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
