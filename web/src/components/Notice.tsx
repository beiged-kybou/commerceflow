/** Short messages that confirm an action or explain a failure, then leave. */

import { createContext, type ReactNode, useCallback, useContext, useState } from "react";

type Tone = "good" | "bad";
type Notify = (text: string, tone?: Tone) => void;

const NoticeContext = createContext<Notify>(() => {});
const VISIBLE_MS = 4500;

/** Returns the function that shows a message. */
export const useNotice = (): Notify => useContext(NoticeContext);

export function NoticeProvider({ children }: { children: ReactNode }) {
  const [notices, setNotices] = useState<{ id: number; text: string; tone: Tone }[]>([]);

  const notify = useCallback<Notify>((text, tone = "good") => {
    const id = performance.now();
    setNotices((shown) => [...shown, { id, text, tone }]);
    setTimeout(() => setNotices((shown) => shown.filter((notice) => notice.id !== id)), VISIBLE_MS);
  }, []);

  return (
    <NoticeContext value={notify}>
      {children}
      <div className="notices" role="status">
        {notices.map((notice) => (
          <p key={notice.id} className="notice" data-tone={notice.tone}>
            {notice.text}
          </p>
        ))}
      </div>
    </NoticeContext>
  );
}
