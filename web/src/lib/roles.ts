/** Who may do what. The backend enforces the same rules; this only hides dead ends. */

import { useOne } from "./hooks";
import type { User } from "./types";

export const EVERYONE = ["admin", "manager", "agent", "analyst"];
export const STAFF = ["admin", "manager", "agent"];
export const MANAGERS = ["admin", "manager"];
export const ADMINS = ["admin"];

/** Tells whether the signed-in person has one of the roles. */
export function useHasRole(roles: string[]): boolean {
  const { data: user } = useOne<User>("/auth/me");
  return user !== undefined && roles.includes(user.role);
}
