import { useEffect, useState } from "react";
import { ArrowLeft, Download } from "lucide-react";
import { request } from "./model";
import { Preview } from "./Preview";

type Result = {
  pdf: Blob;
  fonts: string[];
  links: string[];
  faces: Record<string, string>;
  warnings: string[];
};

export default function Reconstruction({
  source,
  close,
  download,
}: {
  source: File;
  close: () => void;
  download: (blob: Blob, name: string) => void;
}) {
  const [result, setResult] = useState<Result>();
  const [error, setError] = useState("");
  const [fallback, setFallback] = useState("Liberation Sans");
  const [accepted, setAccepted] = useState(false);
  const [page, setPage] = useState(1);
  const [attempt, retry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError("");
    async function run() {
      try {
        const response = await request(
          "reconstruct?fallback=" + encodeURIComponent(fallback),
          "POST",
          source,
          undefined,
          controller.signal,
        );
        const data = await response.json();
        if (controller.signal.aborted) return;
        const bytes = Uint8Array.from(atob(data.pdf), (c) => c.charCodeAt(0));
        setResult({
          ...data,
          pdf: new Blob([bytes], { type: "application/pdf" }),
        });
      } catch (e) {
        if (!controller.signal.aborted) setError(String(e));
      }
    }
    void run();
    return () => controller.abort();
  }, [source, fallback, attempt]);
  return (
    <main className="rebuild">
      <header>
        <button onClick={close}>
          <ArrowLeft />
          Back
        </button>
        <strong>Reconstruct PDF</strong>
        <button
          className="primary ml-auto"
          disabled={!result || !accepted}
          onClick={() =>
            result &&
            download(
              result.pdf,
              source.name.slice(0, -4) + "-reconstructed.pdf",
            )
          }
        >
          <Download />
          Export PDF
        </button>
      </header>
      {!result ? (
        <div className="dashboard">
          {error ? (
            <>
              <p role="alert">{error}</p>
              <button className="outline" onClick={() => retry(attempt + 1)}>
                Retry
              </button>
            </>
          ) : (
            <p role="status">Rebuilding text and dividers with WeasyPrint…</p>
          )}
        </div>
      ) : (
        <>
          <section className="comparisonInfo">
            <div>
              <strong>Review before export</strong>
              <p>
                Approximate layout only. Check spacing, overlaps, missing
                graphics and links. Hidden text may become visible. Nothing is
                saved to your library.
              </p>
              {!!result.links.length && (
                <details>
                  <summary>Exported links ({result.links.length})</summary>
                  <ul>
                    {result.links.map((link) => (
                      <li key={link}>{link}</li>
                    ))}
                  </ul>
                </details>
              )}
              {result.warnings.map((w) => (
                <p className="warning" key={w}>
                  {w}
                </p>
              ))}
              <label>
                <input
                  type="checkbox"
                  checked={accepted}
                  onChange={(e) => setAccepted(e.target.checked)}
                />{" "}
                I reviewed the layout and font substitutions
              </label>
            </div>
            <div>
              <label>
                Unmatched fonts{" "}
                <select
                  value={fallback}
                  onChange={(e) => {
                    setAccepted(false);
                    setResult(undefined);
                    setFallback(e.target.value);
                  }}
                >
                  {result.fonts.map((f) => (
                    <option key={f}>{f}</option>
                  ))}
                </select>
              </label>
              <ul>
                {Object.entries(result.faces).map(([face, target]) => (
                  <li key={face}>
                    {face || "Unknown"} → <strong>{target}</strong>
                  </li>
                ))}
              </ul>
            </div>
          </section>
          <div className="comparison">
            <section>
              <strong>Original PDF</strong>
              <Preview
                file={source}
                label="Original"
                page={page}
                setPage={setPage}
              />
            </section>
            <section>
              <strong>WeasyPrint reconstruction</strong>
              <Preview
                file={result.pdf}
                label="Reconstructed"
                page={page}
                setPage={setPage}
              />
            </section>
          </div>
        </>
      )}
    </main>
  );
}
