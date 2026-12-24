/** React hooks for loading and changing backend data. */

import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { useSyncExternalStore } from "react";

import { useNotice } from "../components/Notice";
import { getOne, getPage, type Query, withQuery } from "./api";
import { readToken, SESSION_CHANGED } from "./session";

/** Loads one record or report. The old value stays visible while a new one loads. */
export function useOne<Data>(path: string, query?: Query) {
  const url = withQuery(path, query);
  return useQuery({
    queryKey: [url],
    queryFn: () => getOne<Data>(url),
    placeholderData: keepPreviousData,
  });
}

/** Loads one page of a list. */
export function usePage<Item>(path: string, query?: Query) {
  const url = withQuery(path, query);
  return useQuery({
    queryKey: [url],
    queryFn: () => getPage<Item>(url),
    placeholderData: keepPreviousData,
  });
}

/** Runs a change, then refreshes what is on screen and says what happened. */
export function useChange<Input, Result>(
  change: (input: Input) => Promise<Result>,
  describe: (result: Result) => string,
) {
  const queries = useQueryClient();
  const notify = useNotice();
  return useMutation({
    mutationFn: change,
    onSuccess: (result) => {
      notify(describe(result));
      return queries.invalidateQueries();
    },
    onError: (error) => notify(error.message, "bad"),
  });
}

/** Follows the login token, so that the page reacts to signing in and out. */
export function useToken(): string | null {
  return useSyncExternalStore((onChange) => {
    window.addEventListener(SESSION_CHANGED, onChange);
    return () => window.removeEventListener(SESSION_CHANGED, onChange);
  }, readToken);
}
