/** The frame around every page: name, navigation, theme and sign-out. */

import { NavLink, Outlet, useLocation } from "react-router";

import { saveToken } from "../lib/session";
import { ThemePicker } from "../theme/ThemePicker";
import { SlidingMarker } from "./SlidingMarker";

interface Props {
  links: { path: string; name: string }[];
}

export function Shell({ links }: Props) {
  const { pathname } = useLocation();
  return (
    <>
      <header className="top-bar">
        <span className="brand">CommerceFlow</span>
        <nav aria-label="Main">
          <SlidingMarker className="tabs" current={pathname}>
            {links.map(({ path, name }) => (
              <NavLink key={path} to={path} end>
                {name}
              </NavLink>
            ))}
          </SlidingMarker>
        </nav>
        <div className="top-actions">
          <ThemePicker />
          <button type="button" className="quiet" onClick={() => saveToken(null)}>
            Sign out
          </button>
        </div>
      </header>
      <main key={pathname} className="page">
        <Outlet />
      </main>
    </>
  );
}
