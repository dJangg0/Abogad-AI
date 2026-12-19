import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  // Any uncaught error in the page fails the test.
  page.on("pageerror", (err) => {
    throw err;
  });
});

test("home page links to featured laws", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Understand Philippine law in plain English" })).toBeVisible();
  await page.getByRole("link", { name: "Data Privacy Act of 2012" }).click();
  await expect(page).toHaveURL(/\/laws\/ra-10173$/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Data Privacy");
});

test("laws list loads and filters", async ({ page }) => {
  await page.goto("/laws");
  await expect(page.getByRole("heading", { name: "Laws" })).toBeVisible();
  await page.getByLabel("Filter laws").fill("penal");
  await expect(page.getByText("Revised Penal Code").first()).toBeVisible();
  await expect(page.getByText("Data Privacy Act")).toHaveCount(0);
});

test("deep link scrolls to a section", async ({ page }) => {
  await page.goto("/laws/ra-10173#sec-11");
  const section = page.locator("section#sec-11");
  await expect(section).toBeVisible();
  await expect(section).toBeInViewport();
  await expect(page.getByRole("navigation", { name: "Table of contents" })).toBeVisible();
});

test("Cmd+K search finds a law", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await page.keyboard.press("ControlOrMeta+k");
  await page.getByPlaceholder(/Search laws and sections/).fill("data privacy");
  const option = page.getByRole("option").first();
  await expect(option).toBeVisible();
  await option.click();
  await expect(page).toHaveURL(/\/laws\//);
});

test("Search button opens search without a keyboard shortcut", async ({ page }) => {
  await page.goto("/laws");
  await page.getByRole("button", { name: /Search/ }).click();
  await expect(page.getByPlaceholder(/Search laws and sections/)).toBeVisible();
});

test("chat answers with cited sources", async ({ page }) => {
  await page.goto("/chat");
  await page.getByLabel("Your question").fill("Someone posted my photo online without my consent");
  await page.getByRole("button", { name: "Send" }).click();
  // Sources come from retrieval and do not need GEMINI_API_KEY.
  await expect(page.getByText("Sources:")).toBeVisible({ timeout: 60_000 });
  await expect(page.getByRole("button", { name: "Send" })).toBeDisabled(); // empty input after send
  // A second question still works (an empty failed reply must not break the request).
  await page.getByLabel("Your question").fill("What is the penalty?");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText("Sources:")).toHaveCount(2, { timeout: 60_000 });
});

test("quiz page shows setup", async ({ page }) => {
  await page.goto("/quiz");
  await expect(page.getByRole("heading", { name: "Practice" })).toBeVisible();
});

test("API errors are clear JSON", async ({ request }) => {
  const missing = await request.get("/api/laws/does-not-exist");
  expect(missing.status()).toBe(404);
  const bad = await request.post("/api/chat", { data: { messages: [] } });
  expect(bad.status()).toBe(422);
});
