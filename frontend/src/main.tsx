import { DesignPanel } from "./DesignPanel";
import { createRoot } from "react-dom/client";
import { useEffect, useRef, useState, lazy, Suspense } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import {
  FileText,
  Plus,
  Upload,
  Copy,
  Trash2,
  ArrowLeft,
  Download,
  ChevronUp,
  ChevronDown,
  Eye,
  EyeOff,
  GripVertical,
  Check,
  LockKeyhole,
  ArrowUpRight,
  X,
} from "lucide-react";
import {
  blank,
  section,
  kinds,
  put,
  request,
  uid,
  type Resume,
  type RecordData,
} from "./model";
import "./style.css";
const Preview = lazy(() =>
  import("./Preview").then((module) => ({ default: module.Preview })),
);
const Reconstruction = lazy(() => import("./Reconstruction"));
const brand = (
  <div className="brand">
    <i>V</i>VitaCraft
  </div>
);
type Row = {
  id: string;
  revision: number;
  name: string;
  candidate: string;
  updated: string;
};
function App() {
  const [current, setCurrent] = useState<RecordData>();
  const [rows, setRows] = useState<Row[]>();
  const [error, setError] = useState("");
  const [review, setReview] = useState<Review>();
  const [busy, setBusy] = useState(false);
  const [source, setSource] = useState<File>();
  const layoutInput = useRef<HTMLInputElement>(null);
  const upload = useRef<HTMLInputElement>(null);
  async function act(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  async function refresh() {
    setRows(await (await request("resumes")).json());
  }
  useEffect(() => {
    if (!current) void act(refresh);
  }, [current]);
  async function create(document: Resume, id: string = uid()) {
    const revision = await put(id, document, 0);
    setReview(undefined);
    setCurrent({ id, document, revision });
  }
  async function open(id: string, copy = false) {
    const record = await (await request("resumes/" + id)).json();
    if (copy)
      await create({
        ...record.document,
        name: record.document.name + " copy",
      });
    else setCurrent({ ...record, id });
  }
  async function importFile(file: File) {
    const ext = file.name.split(".").pop()?.toLowerCase();
    const format = ext === "yml" ? "yaml" : ext === "markdown" ? "md" : ext;
    if (!format || !["json", "yaml", "md", "pdf"].includes(format))
      throw Error("Choose JSON, YAML, Markdown or PDF.");
    if (file.size > (format === "pdf" ? 5000000 : 1000000))
      throw Error("Limit PDF files to 5 MB and text files to 1 MB.");
    const draft: Review = await (
      await request("import/" + format, "POST", file)
    ).json();
    setReview(draft);
    setCurrent({ document: draft.document, id: uid(), revision: 0 });
  }
  if (source)
    return (
      <Suspense fallback={<p>Opening comparison…</p>}>
        <Reconstruction
          source={source}
          close={() => setSource(undefined)}
          download={download}
        />
      </Suspense>
    );
  if (current)
    return (
      <Editor
        key={current.id + (review ? "-review" : "")}
        record={current}
        review={review}
        close={() => {
          setReview(undefined);
          setCurrent(undefined);
        }}
        copy={(doc) => create(doc, review ? current.id : uid())}
      />
    );
  return (
    <>
      <header>
        {brand}
        <span className="ml-auto flex items-center gap-2">
          <LockKeyhole />
          Local workspace
        </span>
      </header>
      <main className="dashboard">
        <div className="heading">
          <h1>Your resumes</h1>
          <input
            hidden
            ref={layoutInput}
            type="file"
            accept=".pdf"
            onChange={(e) => {
              const file = e.target.files?.[0];
              e.target.value = "";
              if (!file) return;
              if (
                file.size > 5000000 ||
                !file.name.toLowerCase().endsWith(".pdf")
              ) {
                setError("Choose a PDF up to 5 MB.");
                return;
              }
              setError("");
              setSource(file);
            }}
          />
          <button
            className="outline"
            disabled={busy}
            onClick={() => layoutInput.current?.click()}
          >
            <FileText />
            Reconstruct PDF
          </button>
          <input
            hidden
            ref={upload}
            type="file"
            accept=".pdf,.json,.yaml,.yml,.md,.markdown"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) void act(() => importFile(file));
              e.target.value = "";
            }}
          />
          <button
            className="outline"
            disabled={busy}
            onClick={() => upload.current?.click()}
          >
            <Upload />
            Import resume
          </button>
          <button
            className="primary"
            disabled={busy}
            onClick={() => act(() => create(blank()))}
          >
            <Plus />
            New resume
          </button>
        </div>
        <p className="importHint">
          Import JSON, YAML, Markdown or a text PDF to edit. Reconstruct PDF
          keeps an approximate layout for export only.
        </p>
        {error && <p role="alert">{error}</p>}
        {busy && <p role="status">Working…</p>}
        {rows?.length === 0 && (
          <div className="welcome">
            <div>
              <h2>Start with a blank resume</h2>
              <p>
                Start in Classic Professional or import PDF, JSON, YAML or
                Markdown.
              </p>
              <button
                className="primary"
                onClick={() => act(() => create(blank()))}
                disabled={busy}
              >
                Create resume <ArrowUpRight />
              </button>
            </div>
            <div className="art" aria-hidden="true">
              <div className="sheet">
                <strong>Alex Morgan</strong>
                <small>Product Designer</small>
                {["Profile", "Experience", "Education"].map((label) => (
                  <div key={label}>
                    <b>{label}</b>
                    <hr />
                    <hr />
                    <hr />
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {rows?.map((row) => (
            <article key={row.id}>
              <button
                className="card"
                disabled={busy}
                onClick={() => act(() => open(row.id))}
              >
                <FileText />
                <strong>{row.name || "Untitled resume"}</strong>
                <span>{row.candidate || "Classic Professional"}</span>
              </button>
              <footer>
                Edited {new Date(row.updated).toLocaleDateString()}
                <button
                  title="Duplicate"
                  disabled={busy}
                  onClick={() => act(() => open(row.id, true))}
                >
                  <Copy />
                </button>
                <button
                  title="Delete"
                  disabled={busy}
                  onClick={() => {
                    if (confirm("Delete " + row.name + "?"))
                      void act(async () => {
                        await request(
                          "resumes/" + row.id,
                          "DELETE",
                          undefined,
                          row.revision,
                        );
                        await refresh();
                      });
                  }}
                >
                  <Trash2 />
                </button>
              </footer>
            </article>
          ))}
        </div>
      </main>
    </>
  );
}
function move<T>(items: T[], from: number, to: number) {
  const [item] = items.splice(from, 1);
  items.splice(to, 0, item);
}
type Review = { document: Resume; source: string; warnings: string[] };

function download(blob: Blob, name: string) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
}

function FileExport({ doc }: { doc: Resume }) {
  const [error, setError] = useState("");
  const [open, setOpen] = useState(false);
  async function save(kind: string) {
    try {
      const file = await (await request("export/" + kind, "POST", doc)).blob();
      download(file, (doc.name || "resume") + "." + kind);
      setOpen(false);
    } catch (e) {
      setError(String(e));
    }
  }
  return (
    <Dialog.Root open={open} onOpenChange={setOpen}>
      <Dialog.Trigger asChild>
        <button
          className="outline"
          title="Export configuration"
          aria-label="Export configuration"
        >
          <FileText />
          <span className="fileLabel">Export file</span>
        </button>
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="overlay" />
        <Dialog.Content className="modal exportOptions">
          <Dialog.Title>Export editable resume</Dialog.Title>
          <Dialog.Description>
            JSON and YAML include all content, hidden sections and design
            settings. Private fonts must be installed separately.
          </Dialog.Description>
          {error && <p role="alert">{error}</p>}
          {["json", "yaml", "md"].map((kind, i) => (
            <button className="outline" key={kind} onClick={() => save(kind)}>
              <Download />
              {["VitaCraft JSON", "VitaCraft YAML", "Markdown"][i]}
              <small>
                {i === 2 ? "Visible content only" : "Full configuration"}
              </small>
            </button>
          ))}
          <Dialog.Close>Close</Dialog.Close>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

function Editor({
  review,
  record,
  close,
  copy,
}: {
  review?: Review;
  record: RecordData;
  close: () => void;
  copy: (doc: Resume) => Promise<void>;
}) {
  const [doc, setDoc] = useState(record.document);
  const [source, setSource] = useState(false);
  const [committing, setCommitting] = useState(false);
  async function accept() {
    setCommitting(true);
    try {
      await copy(doc);
    } catch (e) {
      setError(String(e));
      setCommitting(false);
    }
  }
  const [designing, setDesigning] = useState(false);
  const [active, setActive] = useState("");
  const [mobile, setMobile] = useState(false);
  const [ready, setReady] = useState<{ doc: Resume; blob: Blob }>();
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(doc);
  const revision = useRef(record.revision);
  const pending = useRef<Promise<void> | null>(null);
  const latest = useRef(doc);
  const stored = useRef(doc);
  const dirty = saved !== doc;
  function edit(change: (draft: Resume) => void) {
    const next = structuredClone(latest.current);
    change(next);
    latest.current = next;
    setDoc(next);
  }
  function flush() {
    if (pending.current) return pending.current;
    pending.current = (async () => {
      while (stored.current !== latest.current) {
        const snapshot = latest.current;
        revision.current = await put(record.id, snapshot, revision.current);
        stored.current = snapshot;
        setSaved(snapshot);
      }
      setError("");
    })()
      .catch((e) => {
        setError(String(e));
        throw e;
      })
      .finally(() => {
        pending.current = null;
      });
    return pending.current;
  }
  useEffect(() => {
    if (!dirty) return;
    const timer = review
      ? undefined
      : setTimeout(() => flush().catch(() => {}), 500);
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("beforeunload", warn);
    };
  }, [doc, dirty]);
  const { basics, sections } = doc.content;
  const index = sections.findIndex((item) => item.id === active);
  const selected = sections[index];
  const education = selected?.kind === "education";
  const skills = selected?.kind === "skills";
  const option = education ? "educationLayout" : "skillAlign";
  const fields = education
    ? {
        title: "Degree or qualification",
        company: "College or university",
        location: "Location",
        dates: "Graduation year or dates",
        grade: "Grade or honors (optional)",
        description: "Additional details",
      }
    : {
        title: selected?.kind === "work" ? "Job title" : "Title",
        company: "Company or organization",
        dates: "Dates",
        location: "Location",
        description: "Description",
        ...(selected?.entries.some((entry) => entry.grade)
          ? { grade: "Grade or honors" }
          : {}),
      };
  function exportPdf() {
    if (ready?.doc !== doc) return;
    download(ready.blob, (doc.name || "resume") + ".pdf");
  }
  return (
    <>
      <header>
        <button
          disabled={committing}
          title={review ? "Cancel import" : "Back to resumes"}
          onClick={() =>
            review
              ? close()
              : flush()
                  .then(close)
                  .catch(() => {})
          }
        >
          <ArrowLeft />
        </button>
        {brand}
        <input
          disabled={committing}
          aria-label="Resume name"
          className="title"
          value={doc.name}
          onChange={(e) => edit((d) => (d.name = e.target.value))}
        />
        {review ? (
          <div className="ml-auto flex items-center gap-2">
            <button disabled={committing} onClick={close}>
              Cancel
            </button>
            <button disabled={committing} className="primary" onClick={accept}>
              Save as new
            </button>
          </div>
        ) : (
          <>
            <span className="save">
              {error ? (
                "Unsaved"
              ) : dirty ? (
                "Saving…"
              ) : (
                <>
                  <Check />
                  Saved locally
                </>
              )}
            </span>
            <FileExport doc={doc} />
            <button
              className="primary"
              disabled={dirty || ready?.doc !== doc}
              onClick={exportPdf}
            >
              <Download />
              Export PDF
            </button>
          </>
        )}
      </header>
      {review && (
        <div className="reviewBar">
          <strong>Review import</strong>
          <span>Autosave is off</span>
          <button
            className="outline"
            onClick={() => {
              setSource(!source);
              setMobile(true);
            }}
          >
            {source ? "Show preview" : "Compare source"}
          </button>
          {review.warnings.length > 0 && (
            <details>
              <summary>
                {review.warnings.length}{" "}
                {review.warnings.length === 1 ? "review note" : "review notes"}
              </summary>
              {review.warnings.map((w) => (
                <p key={w}>{w}</p>
              ))}
            </details>
          )}
          {error && <p role="alert">{error}</p>}
        </div>
      )}
      {!review && error && (
        <div role="alert">
          {error}
          <button onClick={() => flush().catch(() => {})}>Retry</button>
          <button
            onClick={() =>
              copy({ ...doc, name: doc.name + " copy" }).catch((e) =>
                setError(String(e)),
              )
            }
          >
            Save copy
          </button>
          <button
            onClick={() => {
              if (confirm("Discard local changes?")) close();
            }}
          >
            Discard
          </button>
        </div>
      )}
      <button className="switch" onClick={() => setMobile(!mobile)}>
        {mobile ? "Edit content" : source ? "Original text" : "PDF preview"}
      </button>
      <div
        inert={committing}
        className={
          "workspace " +
          (review ? "reviewing " : "") +
          (mobile ? "showPdf" : "")
        }
      >
        <nav>
          <div className="modes">
            {["Content", "Design"].map((mode, i) => (
              <button
                key={mode}
                aria-pressed={designing === !!i}
                onClick={() => setDesigning(!!i)}
              >
                {mode}
              </button>
            ))}
          </div>
          <h3>Sections</h3>
          <button
            className={!active ? "active" : ""}
            onClick={() => {
              setActive("");
              setDesigning(false);
            }}
          >
            Personal information
          </button>
          {sections.map((s, i) => (
            <button
              key={s.id}
              draggable
              onDragStart={(e) => e.dataTransfer.setData("text/plain", s.id)}
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                const from = sections.findIndex(
                  (item) => item.id === e.dataTransfer.getData("text/plain"),
                );
                if (from >= 0) edit((d) => move(d.content.sections, from, i));
              }}
              className={s.id === active ? "active" : ""}
              onClick={() => {
                setActive(s.id);
                setDesigning(false);
              }}
            >
              <GripVertical />
              {s.title || "Custom section"}
              {s.hidden && <EyeOff />}
            </button>
          ))}
          <select
            aria-label="Add section"
            value=""
            disabled={sections.length >= 24}
            onChange={(e) => {
              const added = section(e.target.value);
              edit((d) => d.content.sections.push(added));
              setActive(added.id);
              setDesigning(false);
            }}
          >
            <option disabled value="">
              ＋ Add section
            </option>
            {Object.entries(kinds).map(([key, title]) => (
              <option key={key} value={key}>
                {title}
              </option>
            ))}
          </select>
        </nav>
        {designing ? (
          <DesignPanel doc={doc} edit={edit} />
        ) : (
          <div className="form">
            {!selected ? (
              <>
                <h2>Personal information</h2>
                {(["name", "label", "contact"] as const).map((key, i) => (
                  <label key={key}>
                    {
                      [
                        "Full name",
                        "Professional title",
                        "Contact information",
                      ][i]
                    }
                    <input
                      maxLength={i ? 4000 : 150}
                      placeholder={
                        [
                          "Alex Morgan",
                          "Product Designer",
                          "City · Email · Phone · Portfolio",
                        ][i]
                      }
                      value={basics[key]}
                      onChange={(e) =>
                        edit((d) => (d.content.basics[key] = e.target.value))
                      }
                    />
                  </label>
                ))}
                <p>
                  Use [Portfolio](https://example.com) for a clickable link.
                </p>
                {sections[0] && (
                  <button
                    className="outline"
                    onClick={() => setActive(sections[0].id)}
                  >
                    Continue to {sections[0].title}
                  </button>
                )}
              </>
            ) : (
              <>
                <div className="flex items-center">
                  <h2 className="mr-auto">{selected.title || "Untitled"}</h2>
                  <button
                    title="Move section up"
                    disabled={!index}
                    onClick={() =>
                      edit((d) => move(d.content.sections, index, index - 1))
                    }
                  >
                    <ChevronUp />
                  </button>
                  <button
                    title="Move section down"
                    disabled={index === sections.length - 1}
                    onClick={() =>
                      edit((d) => move(d.content.sections, index, index + 1))
                    }
                  >
                    <ChevronDown />
                  </button>
                  <button
                    title={selected.hidden ? "Show" : "Hide"}
                    onClick={() =>
                      edit(
                        (d) =>
                          (d.content.sections[index].hidden = !selected.hidden),
                      )
                    }
                  >
                    {selected.hidden ? <EyeOff /> : <Eye />}
                  </button>
                  <button
                    title="Delete section"
                    onClick={() => {
                      if (confirm("Remove this section?")) {
                        edit((d) => {
                          delete d.presentation.sections[selected.id];
                          d.content.sections.splice(index, 1);
                        });
                        setActive("");
                      }
                    }}
                  >
                    <Trash2 />
                  </button>
                </div>
                <label>
                  {review ? "Map section to" : "Section type"}
                  <select
                    className="block w-full"
                    value={selected.kind}
                    onChange={(e) =>
                      edit(
                        (d) =>
                          (d.content.sections[index].kind = e.target.value),
                      )
                    }
                  >
                    {Object.entries(kinds).map(([key, title]) => (
                      <option key={key} value={key}>
                        {title}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Section heading
                  <input
                    value={selected.title}
                    onChange={(e) =>
                      edit(
                        (d) =>
                          (d.content.sections[index].title = e.target.value),
                      )
                    }
                  />
                </label>
                <label>
                  {education
                    ? "Education notes (optional)"
                    : skills
                      ? "Skills · Markdown"
                      : "Section text"}
                  <textarea
                    rows={
                      skills
                        ? 7
                        : selected.kind === "custom"
                          ? 12
                          : selected.kind === "summary"
                            ? 6
                            : 2
                    }
                    value={selected.text}
                    onChange={(e) =>
                      edit(
                        (d) =>
                          (d.content.sections[index].text = e.target.value),
                      )
                    }
                  />
                </label>
                {(education || skills) && (
                  <label>
                    {education ? "Education layout" : "Skills column alignment"}
                    <select
                      className="block w-full"
                      value={
                        doc.presentation.sections[selected.id]?.[option] ?? ""
                      }
                      onChange={(e) =>
                        edit((d) => {
                          const style = (d.presentation.sections[
                            selected.id
                          ] ??= { roles: {} });
                          if (e.target.value) style[option] = e.target.value;
                          else delete style[option];
                        })
                      }
                    >
                      {education ? (
                        <>
                          <option value="">Template default</option>
                          <option value="inline">
                            Degree — college, location · year on right
                          </option>
                          <option value="stacked">
                            Degree above college · year on right
                          </option>
                          <option value="institution">
                            College above degree · year on right
                          </option>
                        </>
                      ) : (
                        <>
                          <option value="">From Markdown (default left)</option>
                          <option value="left">Left</option>
                          <option value="right">Right</option>
                        </>
                      )}
                    </select>
                  </label>
                )}
                {education && (
                  <p>
                    Use one degree per entry. Notes print above the entries, so
                    remove any repeated text after checking your preview.
                  </p>
                )}
                {skills && (
                  <p>
                    Use one row per line, for example{" "}
                    <code>| Languages | Python, SQL |</code>. The first column
                    is bold.
                  </p>
                )}
                <p>
                  Markdown supports **bold**, *italic* and
                  [links](https://example.com).
                </p>
                {skills && selected.entries.length > 0 && (
                  <p>
                    Previously saved entries still appear in the PDF. Change the
                    section type to edit them.
                  </p>
                )}
                {!skills &&
                  selected.entries.map((entry, j) => (
                    <fieldset key={entry.id}>
                      <div className="flex items-center">
                        <strong className="mr-auto">
                          {entry.title ||
                            (education ? "New degree" : "New entry")}
                        </strong>
                        <button
                          title="Move up"
                          disabled={!j}
                          onClick={() =>
                            edit((d) =>
                              move(d.content.sections[index].entries, j, j - 1),
                            )
                          }
                        >
                          <ChevronUp />
                        </button>
                        <button
                          title="Move down"
                          disabled={j === selected.entries.length - 1}
                          onClick={() =>
                            edit((d) =>
                              move(d.content.sections[index].entries, j, j + 1),
                            )
                          }
                        >
                          <ChevronDown />
                        </button>
                        <button
                          title="Remove entry"
                          onClick={() => {
                            if (confirm("Remove entry?"))
                              edit((d) =>
                                d.content.sections[index].entries.splice(j, 1),
                              );
                          }}
                        >
                          <Trash2 />
                        </button>
                      </div>
                      {(Object.keys(fields) as Array<keyof typeof fields>).map(
                        (key) => (
                          <label key={key}>
                            {fields[key]}
                            <textarea
                              rows={key === "description" ? 3 : 1}
                              placeholder={
                                key === "grade"
                                  ? "e.g. CGPA 9.1/10 or First Class Honors"
                                  : undefined
                              }
                              value={entry[key] ?? ""}
                              onChange={(e) =>
                                edit(
                                  (d) =>
                                    (d.content.sections[index].entries[j][key] =
                                      e.target.value),
                                )
                              }
                            />
                          </label>
                        ),
                      )}
                      <label>
                        {education ? "Coursework or awards" : "Highlights"} ·
                        one bullet per line
                        <textarea
                          rows={education ? 2 : 4}
                          value={entry.highlights.join("\n")}
                          onChange={(e) =>
                            edit(
                              (d) =>
                                (d.content.sections[index].entries[
                                  j
                                ].highlights = e.target.value
                                  ? e.target.value.split("\n")
                                  : []),
                            )
                          }
                        />
                      </label>
                    </fieldset>
                  ))}
                {skills ? (
                  <button
                    className="outline"
                    onClick={() =>
                      edit((d) => {
                        const block = d.content.sections[index];
                        block.text +=
                          (block.text && !block.text.endsWith("\n")
                            ? "\n"
                            : "") + "| Category | Skills |";
                      })
                    }
                  >
                    <Plus />
                    Add skill row
                  </button>
                ) : (
                  <button
                    className="outline"
                    disabled={selected.entries.length >= 50}
                    onClick={() =>
                      edit((d) =>
                        d.content.sections[index].entries.push({
                          id: uid(),
                          title: "",
                          dates: "",
                          company: "",
                          location: "",
                          description: "",
                          highlights: [],
                        }),
                      )
                    }
                  >
                    <Plus />
                    {education ? "Add degree" : "Add entry"}
                  </button>
                )}
              </>
            )}
          </div>
        )}
        {review && source ? (
          <aside className="viewer source">
            <strong>Original text</strong>
            <pre>{review.source}</pre>
          </aside>
        ) : (
          <Suspense fallback={<p>Loading viewer…</p>}>
            <Preview
              doc={doc}
              onReady={(doc, blob) => setReady({ doc, blob })}
            />
          </Suspense>
        )}
      </div>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
