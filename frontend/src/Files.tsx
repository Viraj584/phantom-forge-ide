import { useState } from "react";
import {
  Folder,
  FolderOpen,
  FileCode2,
  FilePlus2,
  RefreshCw,
  Trash2,
} from "lucide-react";
import { refresh, usePages } from "./api";
type Actions = {
  open: (path: string) => void;
  remove: (path: string) => void;
  active: string;
};
function Branch(props: Actions & { path?: string }) {
  const [expanded, toggle] = useState<string[]>([]);
  const files = usePages("GET /api/files", props.path);
  return (
    <div className="branch">
      {files.error?.message}
      {files.isPending
        ? "Loading…"
        : files.data?.length === 0 && <small>Empty folder</small>}
      {files.data?.map(({ path, kind }) => {
        const expandedHere = expanded.includes(path),
          dir = kind === "directory";
        const Icon = dir ? (expandedHere ? FolderOpen : Folder) : FileCode2;
        return (
          <div key={path}>
            <div className="row">
              <button
                className="fill"
                aria-pressed={path === props.active}
                title={path}
                onClick={() =>
                  dir
                    ? toggle(
                        expandedHere
                          ? expanded.filter((p) => p !== path)
                          : [...expanded, path],
                      )
                    : props.open(path)
                }
              >
                <Icon />
                {path.split("/").pop()}
              </button>
              {!dir && (
                <button
                  aria-label={"Delete " + path}
                  onClick={() => props.remove(path)}
                >
                  <Trash2 />
                </button>
              )}
            </div>
            {dir && expandedHere && <Branch {...props} path={path} />}
          </div>
        );
      })}
    </div>
  );
}
export function Files({
  create,
  ...props
}: Actions & { create: (path: string) => void }) {
  const [adding, set] = useState(false);
  return (
    <aside>
      <div className="bar">
        <h3 className="fill">Explorer</h3>
        <button title="New file" onClick={() => set(!adding)}>
          <FilePlus2 />
        </button>
        <button title="Refresh files" onClick={refresh}>
          <RefreshCw />
        </button>
      </div>
      <h3 className="pad">
        <FolderOpen /> Workspace
      </h3>
      {adding && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            create(String(new FormData(e.currentTarget).get("path")));
            set(false);
          }}
        >
          <input
            name="path"
            required
            autoFocus
            placeholder="Relative file path"
          />
          <button>Create</button>
        </form>
      )}
      <Branch {...props} />
    </aside>
  );
}
