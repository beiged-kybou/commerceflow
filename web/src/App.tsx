/** Chooses between signing in and the pages the signed-in person may use. */

import { Navigate, Route, Routes } from "react-router";

import { Shell } from "./components/Shell";
import { useOne, useToken } from "./lib/hooks";
import type { User } from "./lib/types";
import { ROUTES } from "./pages/routes";
import { SignInPage } from "./pages/SignInPage";

function SignedInApp() {
  const { data: user } = useOne<User>("/auth/me");
  if (!user) return null;
  const allowed = ROUTES.filter((route) => route.roles.includes(user.role));
  return (
    <Routes>
      <Route element={<Shell links={allowed} />}>
        {allowed.map(({ path, Page }) => (
          <Route key={path} path={path} element={<Page />} />
        ))}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}

export function App() {
  const token = useToken();
  return token ? <SignedInApp key={token} /> : <SignInPage />;
}
