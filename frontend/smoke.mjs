import { readFile } from "node:fs/promises";
import { chromium } from "playwright-core";
import { strict as assert } from "node:assert";
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM });
try {
  const page = await browser.newPage({
    viewport: { width: 1366, height: 768 },
  });
  page.setDefaultTimeout(4500);
  const errors = [];
  page.on("pageerror", (e) => {
    errors.push(e.message);
    console.error(e.message);
  });
  const entry = {
    id: "basics",
    title: "Return values",
    language: "c",
    languages: ["c"],
    starter: { c: "int main(){}" },
    examples: [],
    prompt_md: "Return zero.",
    time_limit_minutes: 3,
  };
  const pageOf = (...items) => ({ items, next_cursor: null });
  const grade = {
    passed: true,
    passed_tests: 1,
    total_tests: 1,
    feedback: "Correct",
    diagnostics: [],
  };
  const fixtures = {
    health: { status: "ok" },
    languages: {
      languages: [
        {
          id: "c",
          name: "C",
          extensions: ["c"],
          mode: "compile",
          available: true,
          xray: true,
          debug: true,
          opt_levels: ["-O0", "-O2"],
          example:
            '#include <stdio.h>\n\nint main(void) {\n    printf("Hello");\n    return 0;\n}',
        },
      ],
    },
    files: pageOf({ path: "main.c", kind: "file" }),
    curriculum: pageOf({
      ...entry,
      starter: "int main(){}",
      body_md: "## Return zero",
    }),
    practice: pageOf(entry),
    "boss-exams": pageOf(entry),
    projects: pageOf({
      ...entry,
      milestones: [],
      description_md: "Build a program",
    }),
    progress: { reviews: [], completed: [], deadlines: [], projects: [] },
    run: {
      stdout: "Hello",
      diagnostics: [
        { line: 5, col: 5, severity: "warning", message: "Fixture warning" },
      ],
      stage: "execute",
      exit_code: 0,
      duration_ms: 12,
    },
    pipeline: {
      tokens: [],
      ast: null,
      bytecode: [],
      trace: [],
      stdout: "14\n",
      diagnostics: [],
    },
    xray: {
      assembly: [{ text: "mov eax, 0", source_line: 5 }],
      diagnostics: [],
    },
    "debug/step": {
      snapshots: [
        {
          step: 0,
          registers: { rax: "0xffffffffffffffff", eflags: "0x202" },
          stack: [],
        },
      ],
      stop: "limit",
      diagnostics: [],
    },
    "practice/grade": grade,
    "boss-exams/grade": grade,
    sensei: { provider: "fallback", answer: "Test zero" },
  };
  await page.route("**/*", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path !== "/" && !/^\/assets\/[a-zA-Z0-9._-]+$/.test(path))
      return route.abort();
    const file = path === "/" ? "/index.html" : path;
    const contentType = {
      html: "text/html",
      js: "application/javascript",
      css: "text/css",
      woff: "font/woff",
      woff2: "font/woff2",
    }[file.split(".").pop()];
    await route.fulfill({ body: await readFile("dist" + file), contentType });
  });
  let shells = 0,
    typed = "";
  await page.routeWebSocket("**/ws/pty", (ws) => {
    shells++;
    ws.onMessage((data) => {
      const frame = JSON.parse(data);
      if (frame.type === "input") typed += frame.data;
    });
    ws.send(JSON.stringify({ type: "ready" }));
  });
  const files = new Map();
  await page.route("**/api/**", (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const path = url.searchParams.get("path");
    const endpoint = url.pathname.slice(5);
    if (endpoint === "file") {
      if (req.method() === "DELETE") {
        files.delete(path);
        return route.fulfill({ status: 204 });
      }
      if (req.method() === "PUT") {
        const saved = req.postDataJSON();
        files.set(saved.path, saved);
        return route.fulfill({ json: saved });
      }
      return files.has(path)
        ? route.fulfill({ json: files.get(path) })
        : route.fulfill({ status: 404, json: { detail: "Missing" } });
    }
    if (endpoint === "files")
      return route.fulfill({
        json: pageOf(
          ...Array.from(files.keys(), (path) => ({ path, kind: "file" })),
        ),
      });
    if (endpoint === "projects/scaffold") {
      const instance = {
        instance_id: "instance",
        project_id: entry.id,
        path: entry.id,
        verified_milestones: [],
      };
      fixtures.progress.projects.push(instance);
      return route.fulfill({ json: instance });
    }
    if (endpoint === "projects/export-git")
      return route.fulfill({ json: { path: "exports/test", commit: "abcd" } });
    return route.fulfill({ json: fixtures[endpoint] ?? {} });
  });
  await page.goto("http://127.0.0.1:5173");
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  const see = (text) => page.getByText(text, { exact: true }).first().waitFor();
  await click("Compile & Run");
  await see("Hello");
  await page.locator(".cm-lintRange-warning").waitFor();
  await click("Terminal");
  assert.equal(shells, 0);
  await click("Connect shell");
  await page.locator(".xterm").waitFor();
  await page.keyboard.type("test", { delay: 80 });
  assert.equal(typed, "test");
  await click("Disconnect");
  await click("X-Ray");
  await page.locator(".asm").hover();
  await page.locator(".cm-line.linked").waitFor();
  await page.locator(".cm-line").nth(4).hover();
  await page.locator(".asm.linked").waitFor();
  await click("CPU Stepper");
  await see("RAX");
  await click("CPU Stepper");
  await click("X-Ray");
  await page.getByTitle("New file").click();
  await page.getByPlaceholder("Relative file path").fill("sample.c");
  await click("Create");
  await click("sample.c");
  await page.locator(".cm-content").click();
  await page.keyboard.type("int x;");
  await click("Save");
  await page.locator(".notice").filter({ hasText: "Saved sample.c" }).waitFor();
  assert.equal(files.get("sample.c").content, "int x;");
  await click("Delete sample.c");
  await click("Delete");
  await page
    .locator(".notice")
    .filter({ hasText: "Deleted sample.c" })
    .waitFor();
  assert.equal(files.size, 0);
  await page.getByLabel("Visual skin").selectOption("Obsidian Precision");
  await click("Learn");
  await click("Pipeline Lab");
  await click("Run pipeline");
  await see("14");
  await click("Practice");
  await click("Grade");
  await see("Correct");
  await click("Socratic hints");
  await click("Tier 1");
  await see("Offline Fallback");
  await click("Close");
  await click("Projects");
  await page.locator(".gallery button").click();
  await click("Scaffold");
  await click("Git Portfolio Export");
  await see("exports/test · abcd");
  await click("Boss Exams");
  await click("Start exam");
  await click("Submit exam");
  await see("Correct");
  assert.deepEqual(errors, []);
  console.log("Four modes passed");
} finally {
  await browser.close();
}
