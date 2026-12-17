export type Entry = {
  id: string;
  title: string;
  dates: string;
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
export type Resume = {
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
      data instanceof File ? "application/pdf" : "application/json",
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
