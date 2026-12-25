import { useState, useEffect } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  CloudUpload,
  CloudDownload,
  Download,
  ExternalLink,
  Copy,
  Check,
  RefreshCw,
} from "lucide-react";
import { api, client, refresh } from "./api";

export function TracewisePanel({ close }: { close: () => void }) {
  const status = useQuery({
    queryKey: ["tracewise-status"],
    queryFn: ({ signal }) => api("GET /api/tracewise/status", undefined, signal),
  });
  const [gistId, setGistId] = useState("");
  const [token, setToken] = useState("");
  const [copied, setCopied] = useState(false);
  const [note, setNote] = useState("");

  useEffect(() => {
    if (status.data?.gist_id) setGistId(status.data.gist_id);
  }, [status.data?.gist_id]);

  const invalidate = () => {
    void client.invalidateQueries({ queryKey: ["tracewise-status"] });
    refresh();
  };

  const toggleAuto = useMutation({
    mutationFn: (auto_sync: boolean) =>
      api("POST /api/tracewise/config", { auto_sync, gist_id: gistId }),
    onSuccess: (d) => {
      invalidate();
      setNote(
        d.auto_sync
          ? "Auto-sync enabled — completions & quizzes push to Tracewise automatically."
          : "Auto-sync paused.",
      );
    },
  });

  const push = useMutation({
    mutationFn: () =>
      api("POST /api/tracewise/sync", {
        gist_id: gistId.trim() || undefined,
        token: token.trim() || undefined,
      }),
    onSuccess: (d) => {
      setGistId(d.gist_id);
      invalidate();
      setNote(
        `Synced ${d.pushed_pads} Tracewise PCB pads (merged ${d.merged_remote_pads} remote pads).`,
      );
    },
  });

  const pull = useMutation({
    mutationFn: () =>
      api("POST /api/tracewise/pull", {
        gist_id: gistId.trim() || undefined,
        token: token.trim() || undefined,
      }),
    onSuccess: (d) => {
      invalidate();
      setNote(
        `Pulled ${d.remote_pads} remote pads · imported ${d.imported_lessons} matching lessons.`,
      );
    },
  });

  async function downloadJson() {
    const payload = await api("GET /api/tracewise/export", undefined);
    const blob = new Blob([JSON.stringify(payload, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `tracewise-backup-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
    setNote("Downloaded tracewise-backup.json — import directly in Tracewise Backup Dialog.");
  }

  function copyGist() {
    if (!gistId) return;
    void navigator.clipboard?.writeText(gistId);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  const s = status.data;
  const busy = push.isPending || pull.isPending || toggleAuto.isPending;

  return (
    <aside className="sensei tracewise-panel">
      <div className="bar">
        <h3 className="fill">Tracewise Progress Sync</h3>
        <button title="Refresh" onClick={() => status.refetch()}>
          <RefreshCw />
        </button>
        <button onClick={close}>Close</button>
      </div>
      <div className="pad col-gap">
        <div className="tw-stats">
          <div>
            <small>PCB Pads Mapped</small>
            <strong>{s?.mapped_pads ?? 0}</strong>
          </div>
          <div>
            <small>Study Logged</small>
            <strong>{s?.study_minutes ?? 0}m</strong>
          </div>
          <div>
            <small>GitHub Auth</small>
            <strong className={s?.gh_available ? "ok" : "bad"}>
              {s?.gh_user ? `@${s.gh_user}` : "PAT / Offline"}
            </strong>
          </div>
        </div>

        <small>
          Syncs Phantom Forge lessons, quizzes, practice drills, SRS reviews &amp; study minutes to
          Tracewise&apos;s native v3 <code>tracewise-backup.json</code> private GitHub Gist.
        </small>

        <label className="field">
          <small>Shared Tracewise Gist ID (leave blank on 1st sync to auto-create)</small>
          <div className="row gap-sm">
            <input
              className="fill"
              placeholder="Auto-created on first push…"
              value={gistId}
              onChange={(e) => setGistId(e.target.value)}
            />
            {gistId && (
              <button title="Copy Gist ID for Tracewise" onClick={copyGist}>
                {copied ? <Check /> : <Copy />}
              </button>
            )}
          </div>
        </label>

        {!s?.gh_available && (
          <label className="field">
            <small>Optional GitHub PAT (gist scope, if `gh` CLI isn&apos;t signed in)</small>
            <input
              type="password"
              placeholder="ghp_…"
              value={token}
              onChange={(e) => setToken(e.target.value)}
            />
          </label>
        )}

        <label className="row gap-sm check-row">
          <input
            type="checkbox"
            checked={!!s?.auto_sync}
            disabled={busy}
            onChange={(e) => toggleAuto.mutate(e.target.checked)}
          />
          <span>Auto-sync to Tracewise on every completed lesson, quiz, or drill</span>
        </label>

        <div className="row gap-sm wrap">
          <button
            className="primary fill"
            disabled={busy}
            onClick={() => push.mutate()}
          >
            <CloudUpload /> {push.isPending ? "Syncing…" : "Push & Merge to Tracewise"}
          </button>
          <button
            disabled={busy || !gistId.trim()}
            onClick={() => pull.mutate()}
          >
            <CloudDownload /> Pull
          </button>
        </div>

        <div className="row gap-sm wrap">
          <button onClick={() => void downloadJson()}>
            <Download /> Export JSON
          </button>
          <a
            className="btn-link"
            href={s?.tracewise_url ?? "https://devatlas-one.vercel.app"}
            target="_blank"
            rel="noreferrer"
          >
            <ExternalLink /> Open Tracewise
          </a>
        </div>

        {s?.last_synced && (
          <small>Last synced: {new Date(s.last_synced).toLocaleString()}</small>
        )}

        <div role="status" className="status-box">
          {push.error?.message ||
            pull.error?.message ||
            toggleAuto.error?.message ||
            status.error?.message ||
            note}
        </div>
      </div>
    </aside>
  );
}
