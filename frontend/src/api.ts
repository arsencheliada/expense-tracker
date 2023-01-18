export const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export type Category = { id: number; name: string; color: string };
export type Transaction = { id: number; date: string; description: string; amount: string; category: number | null };
export type Page<T> = { count: number; next: string | null; results: T[] };
export type MonthTotal = { month: string; income: string; expense: string; net: string };
export type CategoryTotal = { category_id: number | null; name: string; color: string; total: string; share: number };
export type ImportResult = { created: number; duplicates: number; errors: { line: number; error: string }[] };
export type TransactionQuery = { month: string; search: string; uncategorized: boolean; page: number };

const request = async <T>(path: string, init?: RequestInit): Promise<T> => {
  const response = await fetch(`${API_URL}/api${path}`, init);
  const body = response.status === 204 ? undefined : await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = body && typeof body === "object" && "detail" in body ? String(body.detail) : "Request failed.";
    throw new Error(detail);
  }
  return body as T;
};

const json = (method: string, data: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data),
});

export const api = {
  categories: () => request<Category[]>("/categories/"),
  years: () => request<number[]>("/stats/years/"),
  monthly: (year: number) => request<MonthTotal[]>(`/stats/monthly/?year=${year}`),
  byCategory: (month: string) => {
    const [year, m] = month.split("-");
    return request<CategoryTotal[]>(`/stats/categories/?year=${year}&month=${Number(m)}`);
  },
  transactions: (q: TransactionQuery) => {
    const params = new URLSearchParams({ month: q.month, page: String(q.page) });
    if (q.search) params.set("search", q.search);
    if (q.uncategorized) params.set("uncategorized", "true");
    return request<Page<Transaction>>(`/transactions/?${params}`);
  },
  setCategory: (id: number, category: number | null, remember: boolean) =>
    request<Transaction>(`/transactions/${id}/`, json("PATCH", { category, remember })),
  importCsv: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<ImportResult>("/transactions/import/", { method: "POST", body: form });
  },
};
