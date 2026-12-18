import { useEffect, useState, useRef } from "react";
import {
  getDocument,
  GlobalWorkerOptions,
  type PDFDocumentProxy,
} from "pdfjs-dist";
import worker from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import {
  ChevronLeft,
  ChevronRight,
  Minus,
  Plus,
  Maximize,
  Minimize,
} from "lucide-react";
import { request, type Resume } from "./model";
GlobalWorkerOptions.workerSrc = worker;

type PreviewProps =
  | {
      doc: Resume;
      onReady: (doc: Resume, blob: Blob) => void;
    }
  | {
      file: Blob;
      label: string;
      page: number;
      setPage: (n: number) => void;
    };

export function Preview(props: PreviewProps) {
  const doc = "doc" in props ? props.doc : undefined;
  const file = "file" in props ? props.file : undefined;
  const [pdf, setPdf] = useState<PDFDocumentProxy>();
  const [localPage, setLocalPage] = useState(1);
  const [page, setPage] =
    "file" in props
      ? ([props.page, props.setPage] as const)
      : ([localPage, setLocalPage] as const);
  const [zoom, setZoom] = useState<number | "width" | "page">("width");
  const [scale, setScale] = useState(1);
  const [full, setFull] = useState(false);
  const [status, setStatus] = useState("Rendering…");
  const [retry, setRetry] = useState(0);
  const area = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState([0, 0]);
  useEffect(() => {
    const el = area.current!;
    const observer = new ResizeObserver(() =>
      setSize([el.clientWidth, el.clientHeight]),
    );
    observer.observe(el);
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setFull(false);
    };
    window.addEventListener("keydown", escape);
    return () => {
      observer.disconnect();
      window.removeEventListener("keydown", escape);
    };
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    setStatus("Updating…");
    const timer = setTimeout(
      async () => {
        try {
          const blob =
            file ??
            (await (
              await request("render", "POST", doc, undefined, controller.signal)
            ).blob());
          const next = await getDocument({
            data: await blob.arrayBuffer(),
            useSystemFonts: false,
            maxImageSize: 16000000,
          }).promise;
          if (controller.signal.aborted) {
            next.loadingTask.destroy();
            return;
          }
          setPdf(next);
          setLocalPage((n) => Math.min(n, next.numPages));
          setStatus("");
          if ("doc" in props) props.onReady(props.doc, blob);
        } catch (error) {
          if (!controller.signal.aborted) setStatus(String(error));
        }
      },
      file ? 0 : 450,
    );
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [doc, file, retry]);
  useEffect(
    () => () => {
      void pdf?.loadingTask.destroy();
    },
    [pdf],
  );
  useEffect(() => {
    if (!pdf || !size[0]) return;
    let stale = false;
    let cancel = () => {};
    async function paint() {
      const sheet = await pdf!.getPage(page);
      if (stale) return;
      const natural = sheet.getViewport({ scale: 1 });
      const width = (size[0] - 48) / natural.width;
      const ratio =
        typeof zoom === "number"
          ? zoom
          : zoom === "width"
            ? width
            : Math.min(width, (size[1] - 48) / natural.height);
      const factor = Math.max(0.25, Math.min(3, ratio));
      const viewport = sheet.getViewport({ scale: factor });
      const pixelRatio = Math.min(
        devicePixelRatio,
        2,
        4500 / Math.max(viewport.width, viewport.height),
      );
      const canvas = document.createElement("canvas");
      canvas.width = viewport.width * pixelRatio;
      canvas.height = viewport.height * pixelRatio;
      canvas.style.width = viewport.width + "px";
      canvas.style.height = viewport.height + "px";
      const task = sheet.render({
        canvas,
        viewport,
        transform: [pixelRatio, 0, 0, pixelRatio, 0, 0],
      });
      cancel = () => task.cancel();
      await task.promise;
      if (!stale) {
        area.current!.replaceChildren(canvas);
        setScale(factor);
      }
    }
    paint().catch(() => {
      if (!stale) setStatus("Preview failed");
    });
    return () => {
      stale = true;
      cancel();
    };
  }, [pdf, page, size, zoom]);
  return (
    <aside className={"viewer " + (full ? "expanded" : "")}>
      <div className="tools">
        <button
          title="Previous page"
          disabled={page <= 1}
          onClick={() => setPage(page - 1)}
        >
          <ChevronLeft />
        </button>
        {page} / {pdf?.numPages ?? "–"}
        <button
          title="Next page"
          disabled={!pdf || page >= pdf.numPages}
          onClick={() => setPage(page + 1)}
        >
          <ChevronRight />
        </button>
        <button title="Zoom out" onClick={() => setZoom(scale - 0.15)}>
          <Minus />
        </button>
        <select
          aria-label="Zoom"
          value={typeof zoom === "number" ? "custom" : zoom}
          onChange={(e) =>
            setZoom(e.target.value === "page" ? "page" : "width")
          }
        >
          <option value="width">Fit width</option>
          <option value="page">Fit page</option>
          <option disabled value="custom">
            {Math.round(scale * 100)}%
          </option>
        </select>
        <button title="Zoom in" onClick={() => setZoom(scale + 0.15)}>
          <Plus />
        </button>
        <button title="Full screen" onClick={() => setFull(!full)}>
          {full ? <Minimize /> : <Maximize />}
        </button>
      </div>
      <div className="paper" ref={area} aria-label="PDF page" />
      <footer>
        {"label" in props
          ? props.label
          : props.doc.presentation.template
              .split("-")
              .map((word) => word[0].toUpperCase() + word.slice(1))
              .join(" ")}{" "}
        {doc && "· " + doc.pdf.pageSize}{" "}
        <span role="status">
          {status || "Preview up to date"}{" "}
          {status && !status.endsWith("…") && (
            <button onClick={() => setRetry(retry + 1)}>Retry</button>
          )}
        </span>
      </footer>
    </aside>
  );
}
