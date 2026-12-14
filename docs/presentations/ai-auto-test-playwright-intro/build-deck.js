const pptxgen = require("pptxgenjs");

const theme = {
  primary: "1A2B4A",
  secondary: "2D6A9F",
  accent: "E07A2F",
  light: "E8EEF4",
  bg: "FFFFFF",
  text: "1F2937",
  muted: "6B7280",
};

function addFooter(slide, text) {
  slide.addText(text, {
    x: 0.4,
    y: 5.15,
    w: 9.2,
    h: 0.35,
    fontSize: 9,
    color: theme.muted,
    fontFace: "Arial",
  });
}

function titleSlide(pres) {
  const slide = pres.addSlide();
  slide.background = { color: theme.primary };
  slide.addText("ai-auto-test-playwright", {
    x: 0.6,
    y: 1.2,
    w: 8.8,
    h: 1.1,
    fontSize: 36,
    bold: true,
    color: "FFFFFF",
    fontFace: "Arial",
  });
  slide.addText("Web-Based Playwright pytest E2E Automation Platform", {
    x: 0.6,
    y: 2.35,
    w: 8.8,
    h: 0.8,
    fontSize: 20,
    color: theme.light,
    fontFace: "Arial",
  });
  slide.addShape(pres.shapes.RECTANGLE, {
    x: 0.6,
    y: 3.35,
    w: 2.2,
    h: 0.08,
    fill: { color: theme.accent },
    line: { color: theme.accent },
  });
  slide.addText("Introduction Deck  •  2026", {
    x: 0.6,
    y: 4.2,
    w: 8,
    h: 0.4,
    fontSize: 14,
    color: "C9D4E0",
    fontFace: "Arial",
  });
}

function tocSlide(pres) {
  const slide = pres.addSlide();
  slide.addText("Agenda", {
    x: 0.6,
    y: 0.45,
    w: 9,
    h: 0.6,
    fontSize: 28,
    bold: true,
    color: theme.primary,
    fontFace: "Arial",
  });
  const items = [
    "Problem & product vision",
    "Architecture & services",
    "End-to-end workflow",
    "Test execution path (Run)",
    "AI skills, artifacts & CI",
    "Summary",
  ];
  items.forEach((item, i) => {
    slide.addText(`${i + 1}.  ${item}`, {
      x: 0.9,
      y: 1.35 + i * 0.58,
      w: 8.5,
      h: 0.5,
      fontSize: 16,
      color: theme.text,
      fontFace: "Arial",
    });
  });
  addFooter(slide, "ai-auto-test-playwright");
}

function bulletSlide(pres, title, bullets, note) {
  const slide = pres.addSlide();
  slide.addText(title, {
    x: 0.6,
    y: 0.45,
    w: 9,
    h: 0.65,
    fontSize: 26,
    bold: true,
    color: theme.primary,
    fontFace: "Arial",
  });
  slide.addText(bullets.map((b) => ({ text: b, options: { bullet: true, breakLine: true } })), {
    x: 0.75,
    y: 1.25,
    w: 8.9,
    h: 3.6,
    fontSize: 15,
    color: theme.text,
    fontFace: "Arial",
    paraSpaceAfter: 8,
  });
  if (note) {
    slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: 0.6,
      y: 4.55,
      w: 8.8,
      h: 0.75,
      fill: { color: theme.light },
      line: { color: theme.light },
      rectRadius: 0.08,
    });
    slide.addText(note, {
      x: 0.75,
      y: 4.65,
      w: 8.5,
      h: 0.55,
      fontSize: 12,
      color: theme.secondary,
      fontFace: "Arial",
    });
  }
  addFooter(slide, "ai-auto-test-playwright");
}

function twoColSlide(pres, title, leftTitle, left, rightTitle, right) {
  const slide = pres.addSlide();
  slide.addText(title, {
    x: 0.6,
    y: 0.45,
    w: 9,
    h: 0.65,
    fontSize: 26,
    bold: true,
    color: theme.primary,
    fontFace: "Arial",
  });
  slide.addText(leftTitle, {
    x: 0.6,
    y: 1.2,
    w: 4.3,
    h: 0.4,
    fontSize: 14,
    bold: true,
    color: theme.secondary,
    fontFace: "Arial",
  });
  slide.addText(left.map((b) => ({ text: b, options: { bullet: true, breakLine: true } })), {
    x: 0.65,
    y: 1.65,
    w: 4.25,
    h: 3.5,
    fontSize: 13,
    color: theme.text,
    fontFace: "Arial",
  });
  slide.addText(rightTitle, {
    x: 5.1,
    y: 1.2,
    w: 4.3,
    h: 0.4,
    fontSize: 14,
    bold: true,
    color: theme.secondary,
    fontFace: "Arial",
  });
  slide.addText(right.map((b) => ({ text: b, options: { bullet: true, breakLine: true } })), {
    x: 5.15,
    y: 1.65,
    w: 4.25,
    h: 3.5,
    fontSize: 13,
    color: theme.text,
    fontFace: "Arial",
  });
  addFooter(slide, "ai-auto-test-playwright");
}

function flowSlide(pres) {
  const slide = pres.addSlide();
  slide.addText("End-to-End Workflow", {
    x: 0.6,
    y: 0.45,
    w: 9,
    h: 0.65,
    fontSize: 26,
    bold: true,
    color: theme.primary,
    fontFace: "Arial",
  });
  const steps = [
    "Create project",
    "Init scaffold",
    "Upload recorded.py",
    "AI plan (Pi)",
    "Confirm & codegen",
    "Run pytest",
    "Report / fix",
  ];
  steps.forEach((label, i) => {
    const x = 0.55 + i * 1.28;
    slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x,
      y: 1.85,
      w: 1.15,
      h: 1.05,
      fill: { color: i % 2 === 0 ? theme.secondary : theme.accent },
      line: { color: theme.primary, width: 0.5 },
      rectRadius: 0.06,
    });
    slide.addText(label, {
      x,
      y: 2.05,
      w: 1.15,
      h: 0.85,
      fontSize: 10,
      bold: true,
      color: "FFFFFF",
      align: "center",
      valign: "mid",
      fontFace: "Arial",
    });
    if (i < steps.length - 1) {
      slide.addText("→", {
        x: x + 1.12,
        y: 2.2,
        w: 0.2,
        h: 0.4,
        fontSize: 14,
        color: theme.muted,
      });
    }
  });
  slide.addText(
    "Pi skills: playwright-codegen  •  playwright-run-report  •  playwright-fix",
    {
      x: 0.6,
      y: 3.35,
      w: 8.8,
      h: 0.45,
      fontSize: 13,
      color: theme.secondary,
      fontFace: "Arial",
    },
  );
  slide.addText(
    "Workspace layout: tests/recorded/  →  tests/plans/  →  tests/specs/  →  tests/.runs/{runId}/",
    {
      x: 0.6,
      y: 3.95,
      w: 8.8,
      h: 0.9,
      fontSize: 12,
      color: theme.text,
      fontFace: "Arial",
    },
  );
  addFooter(slide, "ai-auto-test-playwright");
}

function runSlide(pres) {
  const slide = pres.addSlide();
  slide.addText("Test Execution (Run Path)", {
    x: 0.6,
    y: 0.45,
    w: 9,
    h: 0.65,
    fontSize: 26,
    bold: true,
    color: theme.primary,
    fontFace: "Arial",
  });
  const rows = [
    ["Step", "Component", "What happens"],
    ["1", "Dashboard :8040", "POST /api/projects/:id/run (preset: debug | ci)"],
    ["2", "Express API :3001", "Create run + job in Postgres; one run per project"],
    ["3", "RunService", "Build pytest command; stream NDJSON from Worker"],
    ["4", "Python Worker", "POST /internal/run → /opt/venv/bin/pytest"],
    ["5", "WebSocket", "run_started • run_log • run_finished"],
    ["6", "Artifacts", "report.html, traces, optional video + noVNC preview"],
  ];
  slide.addTable(rows, {
    x: 0.55,
    y: 1.25,
    w: 8.9,
    h: 3.6,
    fontSize: 11,
    fontFace: "Arial",
    color: theme.text,
    border: { type: "solid", color: theme.light, pt: 1 },
    fill: { color: "FFFFFF" },
    colW: [0.6, 1.65, 6.65],
    rowH: [0.38, 0.52, 0.52, 0.52, 0.52, 0.52, 0.52],
    autoPage: false,
    valign: "mid",
  });
  addFooter(slide, "ai-auto-test-playwright");
}

function summarySlide(pres) {
  const slide = pres.addSlide();
  slide.background = { color: theme.primary };
  slide.addText("Key Takeaways", {
    x: 0.6,
    y: 0.55,
    w: 9,
    h: 0.7,
    fontSize: 30,
    bold: true,
    color: "FFFFFF",
    fontFace: "Arial",
  });
  const points = [
    "Platformizes local Playwright + Pi skills for teams",
    "Python pytest stack with POM generation from recordings",
    "Real-time runs via Worker NDJSON + WebSocket",
    "CI webhook & fix loop for maintainable suites",
  ];
  points.forEach((p, i) => {
    slide.addText(`•  ${p}`, {
      x: 0.75,
      y: 1.55 + i * 0.75,
      w: 8.5,
      h: 0.65,
      fontSize: 17,
      color: theme.light,
      fontFace: "Arial",
    });
  });
  slide.addText("http://localhost:8040  •  Docker: server + worker + postgres + dashboard", {
    x: 0.6,
    y: 4.55,
    w: 8.8,
    h: 0.45,
    fontSize: 12,
    color: "B8C5D6",
    fontFace: "Arial",
  });
}

function main() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9";
  pres.author = "ai-auto-test-playwright";
  pres.title = "ai-auto-test-playwright Introduction";
  pres.subject = "Web E2E Automation Platform";

  titleSlide(pres);
  tocSlide(pres);

  bulletSlide(
    pres,
    "Why This Platform?",
    [
      "Cursor-local Playwright workflows do not scale for teams, audit, or CI.",
      "Recordings, plans, generated code, and reports need a single system of record.",
      "Product goal: upload codegen → AI plan → human confirm → POM → pytest → HTML report.",
      "Stack: Python pytest-playwright + Pi Agent RPC + Express API + React Dashboard.",
    ],
    "Compared to ai-auto-test-platform: TypeScript/Gherkin vs Python/pytest + codegen upload.",
  );

  twoColSlide(
    pres,
    "Architecture (Docker)",
    "Services",
    [
      "Dashboard — Vite + React (:8040)",
      "API Server — Express + Postgres (:3001)",
      "Python Worker — HTTP /internal/run",
      "Postgres — projects, runs, jobs",
      "Redis (optional) — BullMQ for Pi jobs",
    ],
    "Responsibilities",
    [
      "UI: projects, plans, runs, reports, fix review",
      "API: auth, file sandbox, workflow state",
      "Worker: isolated pytest + headed/noVNC",
      "Pi: plan/code/fix skills in container",
      "Webhook: POST /api/webhooks/ci/run",
    ],
  );

  flowSlide(pres);
  runSlide(pres);

  bulletSlide(
    pres,
    "Presets, Safety & Operations",
    [
      "debug preset: headed, slowmo, optional noVNC live preview on Run page.",
      "ci preset: headless regression; same API via CI token.",
      "workspacePath allow-list; tests only under project workspace.",
      "Cancel: /internal/cancel + SIGTERM; rerun failed node ids supported.",
      "Deploy: cd docker && ./rebuild.sh — see README.md & AGENT.md.",
    ],
  );

  summarySlide(pres);

  const out = `${__dirname}/ai-auto-test-playwright-intro.pptx`;
  pres.writeFile({ fileName: out }).then(() => {
    console.log(`Written: ${out}`);
  });
}

main();
