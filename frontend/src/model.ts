export type Entry = {
  id: string;
  title: string;
  dates: string;
  grade?: string;
  company: string;
  location: string;
  description: string;
  highlights: string[];
};
export type Section = {
  id: string;
  kind: string;
  title: string;
  text: string;
  hidden: boolean;
  entries: Entry[];
};
export type Values = Record<string, string | number>;
export type Overrides = {
  roles: Record<string, Values>;
  color?: string;
  body?: number;
  educationLayout?: string;
  skillAlign?: string;
};
export type Design = {
  template: string;
  version: 1;
  density: string;
  font: string;
  fallback: string;
  overrides: Overrides & {
    margin?: number;
    leading?: number;
    gap?: number;
    entryGap?: number;
  };
  sections: Record<string, Overrides>;
  css: string;
};
export function defaults(): Design {
  return {
    template: "classic-professional",
    version: 1,
    density: "standard",
    font: "Liberation Sans",
    fallback: "Liberation Sans",
    overrides: { roles: {} },
    sections: {},
    css: "",
  };
}
export type Resume = {
  presentation: Design;
  pdf: { pageSize: string };
  schemaVersion: 1;
  name: string;
  content: {
    basics: { name: string; label: string; contact: string };
    sections: Section[];
  };
};
export type RecordData = { id: string; revision: number; document: Resume };
export const uid = () => crypto.randomUUID();
export const kinds: Record<string, string> = {
  summary: "Summary",
  work: "Experience",
  education: "Education",
  skills: "Skills",
  projects: "Projects",
  custom: "Custom section",
};
export const section = (kind: string): Section => ({
  id: uid(),
  kind,
  title: kinds[kind],
  hidden: false,
  text: "",
  entries: [],
});
export function blank(): Resume {
  return {
    schemaVersion: 1,
    presentation: defaults(),
    pdf: { pageSize: "A4" },
    name: "Untitled resume",
    content: {
      basics: { name: "", label: "", contact: "" },
      sections: ["summary", "work", "education", "skills"].map(section),
    },
  };
}
export async function request(
  path: string,
  method = "GET",
  data?: unknown,
  revision?: number,
  signal?: AbortSignal,
) {
  const headers: Record<string, string> = {
    "X-VitaCraft": "1",
    "Content-Type":
      data instanceof File ? "application/octet-stream" : "application/json",
  };
  if (revision !== undefined) headers["If-Match"] = String(revision);
  const response = await fetch("/api/" + path, {
    method,
    headers,
    body: data instanceof File ? data : JSON.stringify(data),
    signal,
  });
  if (!response.ok)
    throw Error(
      (await response.json().catch(() => null))?.detail ||
        "Request failed. Please retry.",
    );
  return response;
}
export async function put(id: string, doc: Resume, revision: number) {
  return (await (await request("resumes/" + id, "PUT", doc, revision)).json())
    .revision as number;
}
