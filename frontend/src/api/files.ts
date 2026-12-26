export type FileSource = "generated" | "shared";

export interface FileEntry {
  name: string;
  source: FileSource;
  path: string;
  updated_at: string;
}

async function parseOrThrow<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.detail ?? `リクエストに失敗しました (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export function fetchFiles(token: string): Promise<FileEntry[]> {
  return fetch("/api/files", {
    headers: { Authorization: `Bearer ${token}` },
  }).then((res) => parseOrThrow<FileEntry[]>(res));
}

// URL for an iframe src. It cannot carry an Authorization header, so authenticate via ?token= query.
export function pdfUrl(path: string, token: string): string {
  return `/api/pdf/${encodeURI(path)}?token=${encodeURIComponent(token)}`;
}
