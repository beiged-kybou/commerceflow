/** Starts the web interface. */

import "@fontsource-variable/anek-bangla";
import "@fontsource-variable/pixelify-sans";
import "./theme/themes.css";
import "./base.css";
import "./components/components.css";
import "./theme/theme.css";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";

import { App } from "./App";
import { NoticeProvider } from "./components/Notice";
import { ApiError } from "./lib/api";
import { SESSION_CHANGED } from "./lib/session";
import { WeatherLayer } from "./theme/WeatherLayer";

const MAX_RETRIES = 2;

const queries = new QueryClient({
  defaultOptions: {
    queries: {
      // A refusal will be refused again; only connection problems are worth retrying.
      retry: (failures, error) => !(error instanceof ApiError) && failures < MAX_RETRIES,
    },
  },
});
// Never show one person's data to the next person who signs in.
window.addEventListener(SESSION_CHANGED, () => queries.clear());

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queries}>
      <NoticeProvider>
        <WeatherLayer />
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </NoticeProvider>
    </QueryClientProvider>
  </StrictMode>,
);
