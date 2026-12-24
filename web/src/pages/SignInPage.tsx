/** Where staff sign in. */

import { useChange } from "../lib/hooks";
import { send } from "../lib/api";
import { saveToken } from "../lib/session";
import { type FieldSpec, type FormValues, RecordForm } from "../components/RecordForm";
import { ShopScene } from "../scene/ShopScene";
import { ThemePicker } from "../theme/ThemePicker";

const FIELDS: FieldSpec[] = [
  { name: "email", label: "Email", type: "email", autoComplete: "username" },
  { name: "password", label: "Password", type: "password", autoComplete: "current-password" },
];
/** Parcels outside the shop on this page, purely for the picture. */
const DISPLAY_PARCELS = 6;

export function SignInPage() {
  const signIn = useChange(
    async (values: FormValues) => {
      const token = await send<{ access_token: string }>("POST", "/auth/login", values);
      saveToken(token.access_token);
    },
    () => "Signed in",
  );
  return (
    <main className="sign-in">
      <ThemePicker />
      <h1>CommerceFlow</h1>
      <p>Orders, customers and follow-ups from every channel, in one place.</p>
      <ShopScene ordersToShip={DISPLAY_PARCELS} />
      <RecordForm fields={FIELDS} submitLabel="Sign in" busy={signIn.isPending} onSubmit={(values) => signIn.mutate(values)} />
    </main>
  );
}
