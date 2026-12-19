import { useState, useEffect, type ReactNode } from "react";
import { RotateCcw, Check, Upload } from "lucide-react";
import {
  defaults,
  request,
  type Resume,
  type Design,
  type Values,
} from "./model";

type Template = {
  id: string;
  title: string;
  defaults: { color: string; sidebarColor?: string };
  density: Record<string, Values>;
};
type Catalog = {
  templates: Template[];
  fonts: { id: string; label: string; weight?: number; italic?: boolean }[];
  presets: { name: string; presentation: Design; pdf: Resume["pdf"] }[];
};
type Options = Record<string, string>;
const roles: Options = {
  name: "Candidate name",
  title: "Professional title",
  contact: "Contact details",
  heading: "Section headings",
  entry: "Entry titles",
  date: "Dates",
  company: "Company or college",
  location: "Location",
  grade: "Grade or honors",
  text: "Body text",
};
const ranges: [string, string, number, number, number, number?][] = [
  ["margin", "Margins · mm", 8, 35, 0.1, 15],
  ["leading", "Line height", 1, 2, 0.05, 1.3],
  ["gap", "Section gap · pt", 0, 40, 0.5, 10],
  ["entryGap", "Entry gap · pt", 0, 40, 0.5],
  ["paragraph", "Paragraph gap · pt", 0, 24, 0.5, 0],
  ["indent", "Bullet indent · pt", 8, 48, 0.5, 15],
  ["thickness", "Divider · pt", 0, 4, 0.1, 0.6],
];
function Choice({
  value,
  options,
  onChange,
  label,
}: {
  value: string;
  options: Options;
  onChange: (v: string) => void;
  label: string;
}) {
  return (
    <select
      aria-label={label}
      value={value}
      onChange={(e) => onChange(e.target.value)}
    >
      {Object.entries(options).map(([key, text]) => (
        <option key={key} value={key}>
          {text}
        </option>
      ))}
    </select>
  );
}
function Setting({
  label,
  reset,
  children,
}: {
  label: string;
  reset?: () => void;
  children: ReactNode;
}) {
  return (
    <div className="setting">
      <span>{label}</span>
      {children}
      <button disabled={!reset} title={"Reset " + label} onClick={reset}>
        <RotateCcw />
      </button>
    </div>
  );
}
function Numeric({
  value,
  change,
  label,
  min,
  max,
  step,
  placeholder,
}: {
  value?: number;
  change: (n: number) => void;
  label: string;
  min: number;
  max: number;
  step: number;
  placeholder?: string;
}) {
  const [draft, setDraft] = useState(String(value ?? ""));
  useEffect(() => setDraft(String(value ?? "")), [value]);
  return (
    <input
      type="number"
      aria-label={label}
      value={draft}
      min={min}
      max={max}
      step={step}
      placeholder={placeholder}
      onChange={(e) => {
        setDraft(e.target.value);
        if (e.target.validity.valid && e.target.value)
          change(Number(e.target.value));
      }}
      onBlur={() => setDraft(String(value ?? ""))}
    />
  );
}
function ColorField({
  label,
  value,
  change,
}: {
  label: string;
  value: string;
  change: (value: string) => void;
}) {
  const [draft, setDraft] = useState(value);
  useEffect(() => setDraft(value), [value]);

  return (
    <div className="color-field">
      <input
        type="color"
        aria-label={label + " picker"}
        value={value}
        onChange={(e) => change(e.target.value)}
      />
      <input
        type="text"
        aria-label={label + " hex value"}
        value={draft}
        spellCheck={false}
        onChange={(e) => {
          const text = e.target.value;
          setDraft(text);
          const match = /^#?([0-9a-f]{6})$/i.exec(text.trim());
          if (match) change("#" + match[1].toLowerCase());
        }}
        onBlur={() => setDraft(value)}
      />
    </div>
  );
}

export function DesignPanel({
  doc,
  edit,
}: {
  doc: Resume;
  edit: (fn: (d: Resume) => void) => void;
}) {
  const [catalog, setCatalog] = useState<Catalog>();
  const [scope, setScope] = useState("");
  const [role, setRole] = useState("heading");
  const [message, setMessage] = useState("");
  const [preset, setPreset] = useState("");
  const [css, setCss] = useState(doc.presentation.css);
  const design = doc.presentation;
  async function load() {
    setCatalog(await (await request("design")).json());
  }
  async function run(action: () => Promise<void>) {
    setMessage("");
    try {
      await action();
    } catch (error) {
      setMessage(String(error));
    }
  }
  useEffect(() => {
    void run(load);
  }, []);
  if (!catalog)
    return (
      <div className="form">
        {message || "Loading designs…"}
        {message && <button onClick={() => run(load)}>Retry</button>}
      </div>
    );
  const template = catalog.templates.find(
    (item) => item.id === design.template,
  )!;
  const density = template.density[design.density];
  const fonts = Object.fromEntries(
    catalog.fonts.map((font) => [font.id, font.label]),
  ) as Options;
  const overrides = design.overrides;
  const layout = overrides as unknown as Values;
  const local = scope ? design.sections[scope] : overrides;
  const values = local?.roles[role] ?? {};
  const inherited = scope ? (overrides.roles[role] ?? {}) : {};
  const available = Object.fromEntries(
    Object.entries(roles).filter(
      ([key]) => !scope || !["name", "title", "contact"].includes(key),
    ),
  );
  const accent = local?.color ?? overrides.color ?? template.defaults.color;
  const sidebarScope = doc.content.sections.some(
    (section) =>
      section.id === scope && ["education", "skills"].includes(section.kind),
  );
  const sidebarColor =
    role === "contact" || sidebarScope
      ? template.defaults.sidebarColor
      : undefined;
  function change(key: string, value?: string | number, global = false) {
    edit((d) => {
      const p = d.presentation;
      const selected =
        scope && !global ? (p.sections[scope] ??= { roles: {} }) : p.overrides;
      const fields = global
        ? (selected as unknown as Values)
        : (selected.roles[role] ??= {});
      if (value === undefined) delete fields[key];
      else fields[key] = value;
    });
  }
  function setting(
    key: string,
    label: string,
    child: ReactNode,
    global = false,
  ) {
    const fields = global ? layout : values;
    return (
      <Setting
        key={key}
        label={label}
        reset={
          fields[key] != null ? () => change(key, undefined, global) : undefined
        }
      >
        {child}
      </Setting>
    );
  }
  function choose(key: string, label: string, options: Options) {
    return setting(
      key,
      label,
      <Choice
        label={label}
        options={{ "": "Inherited", ...options }}
        value={String(values[key] ?? "")}
        onChange={(value) => change(key, value || undefined)}
      />,
    );
  }
  function color(key: string, label: string, base: string, global = false) {
    return setting(
      key,
      label,
      <ColorField
        key={scope + ":" + role + ":" + key}
        label={label}
        value={String((global ? layout : values)[key] ?? base)}
        change={(value) => change(key, value, global)}
      />,
      global,
    );
  }
  const sizes: Values = {
    ...density,
    entry: 11,
    company: 11,
    location: 10,
    grade: 11,
    date: 10,
    contact: 10,
    text: local?.body ?? overrides.body ?? density.body,
  };
  const defaultSize = Number(inherited.size ?? sizes[role]);
  function apply(presentation: Design, pdf: Resume["pdf"]) {
    edit((d) => {
      d.presentation = structuredClone(presentation);
      d.pdf = { ...pdf };
    });
    setCss(presentation.css);
    setScope("");
    setMessage("");
  }
  // Preset section overrides use kind and occurrence, never another resume's private IDs.
  function remap(p: Design, saving: boolean) {
    const result = structuredClone(p);
    result.sections = {};
    const counts: Record<string, number> = {};
    for (const section of doc.content.sections) {
      counts[section.kind] = (counts[section.kind] ?? 0) + 1;
      const slot = section.kind + "-" + counts[section.kind];
      const source = p.sections[saving ? section.id : slot];
      if (source)
        result.sections[saving ? slot : section.id] = structuredClone(source);
    }
    return result;
  }
  return (
    <div className="form design">
      <div className="flex justify-between items-center">
        <h2>Design</h2>
        <button
          onClick={() => {
            if (confirm("Reset all design settings to Classic Professional?"))
              apply(defaults(), { pageSize: "A4" });
          }}
        >
          <RotateCcw />
          Reset all
        </button>
      </div>
      {message && (
        <div className="notice" role="status">
          {message}
        </div>
      )}
      <h3 id="template-gallery-heading">Template</h3>
      <section className="gallery" aria-labelledby="template-gallery-heading">
        {catalog.templates.map((item) => (
          <button
            key={item.id}
            aria-pressed={template.id === item.id}
            onClick={() => edit((d) => (d.presentation.template = item.id))}
          >
            <img alt="" src={"/api/templates/" + item.id + "/thumbnail"} />
            {template.id === item.id && <Check />}
            {item.title}
          </button>
        ))}
      </section>
      <h3>Density</h3>
      <div className="modes">
        {Object.keys(template.density).map((key) => (
          <button
            key={key}
            aria-pressed={design.density === key}
            onClick={() => edit((d) => (d.presentation.density = key))}
          >
            {key}
          </button>
        ))}
      </div>
      <Setting
        label="Paper"
        reset={
          doc.pdf.pageSize !== "A4"
            ? () => edit((d) => (d.pdf.pageSize = "A4"))
            : undefined
        }
      >
        <Choice
          label="Paper"
          options={{ A4: "A4", Letter: "Letter" }}
          value={doc.pdf.pageSize}
          onChange={(value) => edit((d) => (d.pdf.pageSize = value))}
        />
      </Setting>
      <Setting
        label="Font family"
        reset={
          design.font !== "Liberation Sans"
            ? () => edit((d) => (d.presentation.font = "Liberation Sans"))
            : undefined
        }
      >
        <Choice
          label="Font family"
          options={fonts}
          value={design.font}
          onChange={(value) => edit((d) => (d.presentation.font = value))}
        />
      </Setting>
      {color("color", "Accent", template.defaults.color, true)}
      <details open>
        <summary>Typography</summary>
        <label>
          Apply to
          <Choice
            label="Apply to"
            value={scope}
            options={{
              "": "Entire resume",
              ...Object.fromEntries(
                doc.content.sections.map((s) => [
                  s.id,
                  s.title || "Custom section",
                ]),
              ),
            }}
            onChange={(v) => {
              setScope(v);
              setRole("heading");
            }}
          />
        </label>
        <label>
          Element
          <Choice
            label="Element"
            value={role}
            options={available}
            onChange={setRole}
          />
        </label>
        {choose("font", "Typeface", fonts)}
        {setting(
          "size",
          "Size · pt",
          <Numeric
            label="Size · pt"
            value={Number(values.size ?? defaultSize)}
            min={7}
            max={48}
            step={0.5}
            change={(n) => change("size", n)}
          />,
        )}
        {choose("weight", "Weight", { normal: "Regular", bold: "Bold" })}
        {choose("style", "Style", { normal: "Upright", italic: "Italic" })}
        {choose("textTransform", "Text case", {
          none: "As typed",
          uppercase: "Uppercase",
          lowercase: "Lowercase",
          capitalize: "Capitalize words",
        })}
        {setting(
          "letterSpacing",
          "Letter spacing · pt",
          <Numeric
            key={scope + ":" + role}
            label="Letter spacing · pt"
            value={
              typeof values.letterSpacing === "number"
                ? values.letterSpacing
                : undefined
            }
            min={0}
            max={3.9}
            step={0.1}
            placeholder={String(inherited.letterSpacing ?? "Inherited")}
            change={(n) => change("letterSpacing", n)}
          />,
        )}
        {role !== "grade" &&
          choose("align", "Alignment", {
            left: "Left",
            center: "Center",
            right: "Right",
            justify: "Justify",
          })}
        {color(
          "color",
          "Text color",
          String(
            inherited.color ??
              sidebarColor ??
              (["name", "heading", "title"].includes(role)
                ? accent
                : ["date", "contact", "location"].includes(role)
                  ? "#43515a"
                  : "#222c31"),
          ),
        )}
        {scope && (
          <button
            onClick={() =>
              edit((d) => {
                delete d.presentation.sections[scope];
              })
            }
          >
            Reset section
          </button>
        )}
      </details>
      <details>
        <summary>Spacing, dividers and bullets</summary>
        {ranges.map(([key, label, min, max, step, initial]) => {
          const value =
            layout[key] ??
            density[key] ??
            (key === "thickness" && template.id === "modern-minimal"
              ? 0
              : initial);
          return setting(
            key,
            label,
            <Numeric
              label={label}
              min={min}
              max={max}
              step={step}
              value={value == null ? undefined : Number(value)}
              placeholder={initial == null ? "Template default" : undefined}
              change={(n) => change(key, n, true)}
            />,
            true,
          );
        })}
        {color(
          "divider",
          "Divider color",
          ["technical", "technical-profile"].includes(template.id)
            ? accent
            : "#8fa3ab",
          true,
        )}
        <p>Set divider thickness to zero to hide it.</p>
        {setting(
          "bullet",
          "Bullet style",
          <Choice
            label="Bullet style"
            options={{
              "": "Inherited",
              disc: "Disc",
              circle: "Circle",
              square: "Square",
              none: "None",
            }}
            value={String(layout.bullet ?? "")}
            onChange={(v) => change("bullet", v || undefined, true)}
          />,
          true,
        )}
      </details>
      <details>
        <summary>Fonts</summary>
        <Setting
          label="Fallback"
          reset={
            design.fallback !== "Liberation Sans"
              ? () => edit((d) => (d.presentation.fallback = "Liberation Sans"))
              : undefined
          }
        >
          <Choice
            label="Fallback"
            value={design.fallback}
            options={fonts}
            onChange={(v) => edit((d) => (d.presentation.fallback = v))}
          />
        </Setting>
        <p>
          Upload a static Latin TTF or OTF face you have permission to embed.
          Each face is stored locally. Limit 5 MB.
        </p>
        <label className="upload">
          <Upload />
          Import font
          <input
            type="file"
            accept=".otf,.ttf"
            onChange={(e) => {
              const file = e.target.files?.[0];
              e.target.value = "";
              if (file)
                void run(async () => {
                  if (file.size > 5000000)
                    throw Error("Choose a font under 5 MB.");
                  const result = await (
                    await request("fonts", "POST", file)
                  ).json();
                  await load();
                  edit((d) => (d.presentation.font = result.id));
                  setMessage("Font added and applied.");
                });
            }}
          />
        </label>
        {catalog.fonts
          .filter((f) => f.weight)
          .map((f) => (
            <p key={f.id}>
              {f.label} · {f.weight} {f.italic ? "Italic" : "Regular"}
            </p>
          ))}
      </details>
      <details>
        <summary>Reusable presets</summary>
        <Choice
          label="Apply preset"
          value=""
          options={{
            "": "Choose a preset",
            ...Object.fromEntries(
              catalog.presets.map((item) => [item.name, item.name]),
            ),
          }}
          onChange={(name) => {
            const saved = catalog.presets.find((p) => p.name === name);
            if (saved) apply(remap(saved.presentation, false), saved.pdf);
          }}
        />
        <p>
          Section styles match by section type and position within that type.
        </p>
        <label>
          Preset name
          <input
            maxLength={80}
            value={preset}
            onChange={(e) => setPreset(e.target.value)}
          />
        </label>
        <button
          className="outline"
          disabled={!preset.trim()}
          onClick={() =>
            run(async () => {
              await request("presets", "POST", {
                name: preset.trim(),
                presentation: remap(design, true),
                pdf: doc.pdf,
              });
              await load();
              setPreset("");
              setMessage("Preset saved locally.");
            })
          }
        >
          Save current design
        </button>
      </details>
      <details>
        <summary>Advanced CSS</summary>
        <p>
          Use h1, h2, h3, p, li, .role, .contact or .date. Allowed properties
          are letter-spacing (0–3.9pt), text-transform (uppercase, capitalize,
          none) and text-decoration (underline, none). End declarations with a
          semicolon.
        </p>
        <textarea
          aria-label="CSS rules"
          placeholder="h2 { letter-spacing: 1pt; }"
          rows={4}
          maxLength={1200}
          value={css}
          onChange={(e) => setCss(e.target.value)}
        />
        <button
          className="outline"
          onClick={() =>
            run(async () => {
              await request("validate-design", "POST", { ...design, css });
              edit((d) => (d.presentation.css = css));
              setMessage("CSS applied.");
            })
          }
        >
          Apply CSS
        </button>
        <button
          onClick={() => {
            setCss("");
            edit((d) => (d.presentation.css = ""));
          }}
        >
          Clear CSS
        </button>
      </details>
    </div>
  );
}
