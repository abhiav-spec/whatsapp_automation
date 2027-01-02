// Menu and header.
import { errorText } from "@whatsapp/api-client";
import { useLogout, useSession } from "../auth/useCurrentUser";
import { useDashboard } from "../reports/useDashboard";
import { ErrorMessage, Logo } from "@whatsapp/ui";
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router";
import type { MenuItem } from "./menu";

const itemLook = "flex min-h-11 items-center gap-3 rounded-lg px-3 font-medium text-on-deep hover:bg-deep-2 hover:text-white";

export function Layout({ menu }: { menu: MenuItem[] }) {
  const { data: session } = useSession();
  const { data: numbers } = useDashboard();
  const logout = useLogout();
  const { pathname } = useLocation();
  const [isOpen, setIsOpen] = useState(false); // only on a small screen
  useEffect(() => setIsOpen(false), [pathname]);
  const hidden = isOpen ? "flex" : "hidden md:flex";

  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <aside className="flex flex-col gap-7 bg-deep px-4 py-4 text-white md:sticky md:top-0 md:h-screen md:w-62 md:flex-none md:overflow-y-auto md:py-6">
        <div className="flex items-center justify-between px-2">
          <Logo onDark />
          <button type="button" aria-expanded={isOpen} onClick={() => setIsOpen(!isOpen)} className="h-11 rounded-lg border border-[#5f8877] px-4 md:hidden">
            Menu
          </button>
        </div>
        <nav aria-label="Main menu" className={`${hidden} flex-col gap-1`}>
          {menu.map(({ text, path, icon, count }) => {
            const waiting = (numbers && count?.(numbers)) || 0;
            return (
              <NavLink key={path} to={path} end={path === "/"} className={({ isActive }) => `${itemLook} ${isActive ? "bg-deep-2 font-semibold text-white" : ""}`}>
                <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden className="size-5 flex-none">
                  {icon}
                </svg>
                {text}{" "}
                {waiting > 0 && (
                  <span className="ml-auto min-w-6 rounded-full bg-white px-1.5 text-center text-[13px] font-semibold text-deep">
                    {waiting} <span className="sr-only">waiting</span>
                  </span>
                )}
              </NavLink>
            );
          })}
        </nav>
        <div className={`${hidden} mt-auto flex-col gap-1 border-t border-[#2b5c4a] pt-4`}>
          {logout.error && <ErrorMessage>{errorText(logout.error)}</ErrorMessage>}
          <p className="px-3 font-semibold break-words">{session?.user.name}</p>
          <Link to="/change-password" className={itemLook}>
            Change password
          </Link>
          <button type="button" onClick={() => logout.mutate()} disabled={logout.isPending} className={itemLook}>
            Log out
          </button>
        </div>
      </aside>
      <main className="flex min-w-0 flex-1 flex-col gap-7 px-5 pt-7 pb-12 md:px-11 md:pt-9">
        <Outlet />
      </main>
    </div>
  );
}
