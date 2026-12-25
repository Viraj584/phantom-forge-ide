import { QueryClient, useQuery } from "@tanstack/react-query";
import type { Route, Input, Output, Problem } from "../../shared/api-types";
export const client = new QueryClient({
  defaultOptions: {
    queries: { retry: false, refetchOnWindowFocus: false, staleTime: Infinity },
  },
});
export async function api<R extends Route>(
  route: R,
  input: Input<R>,
  signal?: AbortSignal,
): Promise<Output<R>> {
  const [method, path] = route.split(" ");
  const body = method === "PUT" || method === "POST";
  const params = new URLSearchParams();
  if (!body && input)
    for (const [key, value] of Object.entries(input))
      if (value !== undefined) params.set(key, String(value));
  const response = await fetch(path + (params.size ? "?" + params : ""), {
    method,
    signal,
    ...(body && {
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    }),
  });
  if (!response.ok) {
    const problem: Problem | null = await response.json().catch(() => null);
    throw Object.assign(
      Error(
        problem?.detail ||
          problem?.title ||
          "Request failed (" + response.status + ")",
      ),
      { status: response.status },
    );
  }
  return response.status === 204 ? undefined : response.json();
}
type Catalog =
  | "GET /api/files"
  | "GET /api/curriculum"
  | "GET /api/projects"
  | "GET /api/practice"
  | "GET /api/boss-exams";
export function usePages<R extends Catalog>(route: R, path?: string) {
  return useQuery({
    queryKey: [route, path],
    queryFn: async ({ signal }) => {
      const items: Output<R>["items"][number][] = [];
      let cursor: string | undefined;
      do {
        const page: Output<R> = await api(
          route,
          { limit: 100, cursor, path },
          signal,
        );
        items.push(...page.items);
        cursor = page.next_cursor ?? undefined;
      } while (cursor);
      return items;
    },
  });
}
export function refresh() {
  for (const route of ["GET /api/progress", "GET /api/files"])
    void client.invalidateQueries({ queryKey: [route] });
}
