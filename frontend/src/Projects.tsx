import { useEffect, useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { FolderGit2, ChevronRight } from "lucide-react";
import type { Progress, LanguageInfo, Project } from "../../shared/api-types";
import { api, refresh, usePages } from "./api";
import { Deadlines, Reader } from "./Learning";
type Props = { progress?: Progress; now: number };
function Blueprint({
  project,
  progress,
}: {
  project: Project;
  progress?: Progress;
}) {
  const [path, set] = useState(project.id),
    [id, select] = useState("");
  const instances = progress?.projects.filter(
    (p) => p.project_id === project.id,
  );
  const instance =
    instances?.find((p) => p.instance_id === id) ?? instances?.[0];
  const action = useMutation({
    onSuccess: refresh,
    mutationFn: async (task: () => Promise<string>) => task(),
  });
  return (
    <div className="pad">
      <h1>{project.title}</h1>
      <Reader text={project.description_md} />
      <fieldset disabled={action.isPending}>
        <input
          aria-label="Scaffold path"
          value={path}
          onChange={(e) => set(e.target.value)}
        />
        <button
          className="primary"
          onClick={() =>
            action.mutate(async () => {
              const created = await api("POST /api/projects/scaffold", {
                project_id: project.id,
                path,
              });
              select(created.instance_id);
              return "Created " + created.path + " · Open files in Code";
            })
          }
        >
          Scaffold
        </button>
        {instance && (
          <>
            <div className="bar">
              <select
                aria-label="Project instance"
                value={instance.instance_id}
                onChange={(e) => select(e.target.value)}
              >
                {instances?.map((p) => (
                  <option key={p.instance_id} value={p.instance_id}>
                    {p.path}
                  </option>
                ))}
              </select>
              <button
                onClick={() =>
                  action.mutate(async () => {
                    const result = await api("POST /api/projects/export-git", {
                      instance_id: instance.instance_id,
                    });
                    return result.path + " · " + result.commit;
                  })
                }
              >
                <FolderGit2 /> Git Portfolio Export
              </button>
            </div>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const due_at = new Date(
                  String(new FormData(e.currentTarget).get("date")),
                ).toISOString();
                action.mutate(async () => {
                  await api("POST /api/deadlines", {
                    title: project.title,
                    due_at,
                    target: { kind: "project", id: instance.instance_id },
                  });
                  return "Deadline created";
                });
              }}
            >
              <input
                required
                aria-label="Local deadline"
                name="date"
                type="datetime-local"
              />
              <button>Create Deadline</button>
            </form>
          </>
        )}
        <div role="status">
          {action.isPending
            ? "Working…"
            : (action.error?.message ?? action.data)}
        </div>
        <h3>Milestones</h3>
        {project.milestones.map((m) => (
          <section className="milestone" key={m.id}>
            <strong>
              {instance?.verified_milestones.includes(m.id) ? "☑" : "☐"}{" "}
              {m.title}
            </strong>
            <Reader text={m.instructions_md} />
            <button
              disabled={!instance}
              onClick={() =>
                instance &&
                action.mutate(async () => {
                  const result = await api(
                    "POST /api/projects/milestone/verify",
                    { instance_id: instance.instance_id, milestone_id: m.id },
                  );
                  return (
                    (result.passed ? "Passed · " : "Failed · ") +
                    result.feedback
                  );
                })
              }
            >
              Verify
            </button>
          </section>
        ))}
      </fieldset>
    </div>
  );
}
export function Projects({
  languages,
  progress,
  now,
}: Props & { languages: LanguageInfo[] }) {
  const catalog = usePages("GET /api/projects");
  const [language, filter] = useState(""),
    [query, search] = useState(""),
    [id, select] = useState("");
  const scrollRef = useRef<HTMLElement>(null);
  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = 0;
  }, [id]);
  const project = catalog.data?.find((p) => p.id === id);
  const list = catalog.data?.filter(
    (p) =>
      (!language || p.language === language) &&
      p.title.toLowerCase().includes(query.toLowerCase()),
  );
  const sync = useMutation({
    mutationFn: () => api("POST /api/deadlines/sync-desktop", {}),
  });
  return (
    <>
      <section ref={scrollRef} className="grow scroll pad">
        {project ? (
          <>
            <button onClick={() => select("")}>← Blueprints</button>
            <Blueprint project={project} progress={progress} />
          </>
        ) : (
          <>
            <div className="bar">
              <h1 className="fill">Blueprints / {list?.length}</h1>
              <input
                placeholder="Search projects"
                value={query}
                onChange={(e) => search(e.target.value)}
              />
              <select
                aria-label="Project language"
                value={language}
                onChange={(e) => filter(e.target.value)}
              >
                <option value="">All languages</option>
                {languages.map((l) => (
                  <option key={l.id} value={l.id}>
                    {l.name}
                  </option>
                ))}
              </select>
            </div>
            {catalog.error?.message}
            {catalog.isPending && "Loading…"}
            {!list?.length && catalog.isSuccess && "No matching projects"}
            <div className="gallery">
              {list?.map((p, i) => (
                <button key={p.id} onClick={() => select(p.id)}>
                  <small>
                    {String(i + 1).padStart(2, "0")}　/　{p.language}
                  </small>
                  <strong>{p.title}</strong>
                  <span>
                    {p.milestones.length} milestones <ChevronRight />
                  </span>
                </button>
              ))}
            </div>
          </>
        )}
      </section>
      <aside className="pad">
        <h3>Deadlines</h3>
        <Deadlines progress={progress} now={now} />
        <button disabled={sync.isPending} onClick={() => sync.mutate()}>
          Sync to P5R Desktop HUD
        </button>
        <p role="status">
          {sync.error?.message}
          {sync.data &&
            [
              sync.data.written + " written",
              sync.data.warning ||
                (!sync.data.triggered ? "Refresh pending" : "HUD refreshed"),
            ].join(" · ")}
        </p>
      </aside>
    </>
  );
}
