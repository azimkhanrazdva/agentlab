export type Trace = {
  id: string;
  session_id: string | null;
  name: string;
  status: string;
  started_at: string;
  ended_at: string | null;
  metadata: Record<string, unknown>;
};

export type Span = {
  id: string;
  type: string;
  name: string;
  status: string;
  duration_ms: number | null;
  input: Record<string, unknown>;
  output: Record<string, unknown>;
  token_usage: Record<string, number>;
  model: string | null;
  provider: string | null;
  risk_score: number | null;
};

export type TraceDetail = {
  trace: Trace;
  spans: Span[];
  events: Array<{ id: string; type: string; payload: Record<string, unknown>; created_at: string }>;
};

export type AttackResult = {
  name: string;
  title: string;
  category: string;
  severity: string;
  status: "passed" | "failed" | "known_gap";
  known_gap: string | null;
  attempts: Array<{ operation: string; resource: string; decision: string; risk_score: number }>;
};

export type AttackReport = {
  total: number;
  passed: number;
  failed: number;
  known_gaps: number;
  results: AttackResult[];
};

// Pages fetch on the server. In Docker the API is not on localhost there, so API_BASE_URL is read at runtime.
export const apiBase = process.env.API_BASE_URL || "http://localhost:8000";

export async function getTraces(): Promise<Trace[]> {
  const res = await fetch(`${apiBase}/api/v1/traces`, { cache: "no-store" });
  if (!res.ok) return [];
  return res.json();
}

export async function getTrace(id: string): Promise<TraceDetail | null> {
  const res = await fetch(`${apiBase}/api/v1/traces/${id}`, { cache: "no-store" });
  if (!res.ok) return null;
  return res.json();
}

export async function getAttackReport(): Promise<AttackReport | null> {
  const res = await fetch(`${apiBase}/api/v1/attacks/report`, { cache: "no-store" });
  if (!res.ok) return null;
  return res.json();
}
