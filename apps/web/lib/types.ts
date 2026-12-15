export type Workspace = {
  id: string;
  name: string;
  plan: string;
  role: string;
  training_opt_in: boolean;
};

export type Me = {
  user: { id: string; email: string; name: string | null };
  workspaces: Workspace[];
};

export type Project = {
  id: string;
  workspace_id: string;
  name: string;
  created_at: string;
  video_count: number;
};

export type VideoRow = {
  id: string;
  project_id: string;
  status: string;
  filename: string | null;
  duration_ms: number | null;
  fps: number | null;
  width: number | null;
  height: number | null;
  destinations: string[];
  created_at: string;
  latest_scan_id: string | null;
  latest_scan_status: string | null;
};

export type Stage = {
  id: string;
  label: string;
  status: string;
  message: string;
  reused: boolean;
  model_versions: { implementation: string; models: string[] };
  started_at: string | null;
  finished_at: string | null;
};

export type Scan = {
  id: string;
  video_id: string;
  project_id: string;
  status: string;
  error: string | null;
  summary: string;
  layers_enabled: string[];
  generator: { id: string; label: string; template_unverified: boolean } | null;
  config_hash: string;
  destinations: { id: string; label: string; unverified: boolean }[];
  inputs: Record<string, unknown>;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
  cost_estimate: Record<string, unknown> | null;
  verdict: { decision: string; reasons: Record<string, unknown> } | null;
  video: {
    id: string;
    filename: string | null;
    status: string;
    duration_ms: number | null;
    fps: number | null;
    width: number | null;
    height: number | null;
  };
  stages: Stage[];
  flags: unknown[];
  flags_note: string | null;
  preflight_note: string | null;
};

export type Inspection = {
  layers: { id: string; title: string; implemented: boolean }[];
  coming_later: { id: string; title: string }[];
  presets: { id: string; label: string; description: string; layers: string[] }[];
};

export type Platform = {
  id: string;
  label: string;
  unverified: boolean;
  last_verified: string | null;
  rules: { id: string; title: string; unverified: boolean; checkable: boolean }[];
};

export type Generator = {
  id: string;
  label: string;
  template_unverified: boolean;
};

export type Thresholds = {
  calibrated: boolean;
  eval_run_id: string | null;
};

export type Member = {
  user_id: string;
  email: string;
  name: string | null;
  role: string;
};

export type SignResponse = {
  storage_key: string;
  upload_url: string;
  headers: Record<string, string>;
  expires_at: string;
};
