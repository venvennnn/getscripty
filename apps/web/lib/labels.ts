const LABELS: Record<string, string> = {
  queued: "Queued",
  running: "Running",
  finished: "Finished",
  failed: "Failed",
  not_implemented: "Not implemented",
  not_run: "Did not run",
  uploaded: "Uploaded",
  scan_queued: "Scan queued",
  scan_running: "Scan running",
  scan_finished: "Scan finished",
  scan_failed: "Scan failed",
};

export function statusLabel(status: string): string {
  return LABELS[status] ?? status;
}

export function formatWhen(value: string | null): string | null {
  if (!value) {
    return null;
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString();
}
