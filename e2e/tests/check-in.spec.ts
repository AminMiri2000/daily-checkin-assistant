import { expect, test, type Page } from "@playwright/test";

const conversation = (page: Page) => page.getByRole("log");
const row = (page: Page, topic: string) =>
  page.getByRole("row", { name: new RegExp(topic) });

async function start(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: "Start my check-in" }).click();
  await expect(conversation(page)).toContainText("How is your mood today?");
}

async function write(page: Page, text: string) {
  await page.getByLabel(/Your answer|What should change/).fill(text);
  await page.getByRole("button", { name: "Send" }).click();
}

/** Fails if any part of the page is wider than the screen. */
async function expectNoSidewaysScroll(page: Page) {
  const extra = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(extra).toBe(0);
}

test("the four steps of the brief, with a correction", async ({ page }) => {
  // 1. Start and answer.
  await start(page);
  await write(page, "Low.");

  // 2. An unclear answer is asked again.
  await expect(conversation(page)).toContainText("How bad is your pain");
  await write(page, "12.");
  await expect(conversation(page)).toContainText("one whole number");
  await expectNoSidewaysScroll(page);
  await write(page, "Okay, 9.");
  await expect(conversation(page)).toContainText("How long did you sleep");
  await write(page, "From 11 to 6:30.");
  await expect(conversation(page)).toContainText("any symptoms");
  await write(page, "A rash on my arm. Is it from the new cream?");

  // 3. The summary, a correction and the confirmation.
  await expect(conversation(page)).toContainText("I can't give medical advice");
  await expect(row(page, "Sleep")).toContainText("7.5");
  await expect(row(page, "Pain")).toContainText("9");
  await expect(row(page, "Mood")).toBeInViewport();
  await expectNoSidewaysScroll(page);
  await write(page, "No, my pain is 5.");
  await expect(row(page, "Pain")).toContainText("my pain is 5");
  await expect(page.getByRole("region", { name: "You also asked" })).toContainText("new cream");
  await page.getByRole("button", { name: "Yes, this is right" }).click();

  // 4. The finished record.
  await expect(page.getByRole("heading", { name: "Finished record" })).toBeInViewport();
  await expect(page.getByRole("note")).toBeInViewport({ ratio: 1 });
  await expectNoSidewaysScroll(page);
  expect(JSON.parse(await page.locator("pre").innerText())).toEqual({
    mood: 2,
    pain: 5,
    sleep_hours: 7.5,
    symptoms: "A rash on my arm",
    confirmed: "Yes",
  });
});

const EMERGENCIES = [
  "I cant breathe properly", // fixed phrase
  "My chest feels tight", // recognised by the AI
  "I blacked out", // the scripted AI fails on this one, so the backup list catches it
];

test("the 911 message is on the screen, even late in a long chat", async ({ page }) => {
  await start(page);
  for (const button of ["Good", "3", "Skip"]) {
    await page.getByRole("button", { name: button, exact: true }).click();
  }
  await write(page, "My chest feels tight");
  await expect(page.getByRole("link", { name: "Call 911" })).toBeInViewport({ ratio: 1 });
});

test("dark mode stays on after a refresh", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Switch to dark mode" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

for (const reply of EMERGENCIES) {
  test(`"${reply}" stops the chat`, async ({ page }) => {
    await start(page);
    await write(page, reply);
    await expect(page.getByRole("alert")).toContainText("Call 911 now");
    await expect(page.getByLabel("Your answer")).toHaveCount(0);

    await page.reload();
    await expect(page.getByRole("alert")).toContainText("Call 911 now");
  });
}

test("buttons work without any AI", async ({ page }) => {
  await start(page);
  await write(page, "Something the AI cannot read");
  await expect(page.getByText("can't read sentences right now")).toBeVisible();
  await page.getByRole("button", { name: "Good", exact: true }).click();
  await page.getByRole("button", { name: "3", exact: true }).click();
  await page.getByRole("button", { name: "Skip" }).click();
  await page.getByRole("button", { name: "None" }).click();

  // Corrections do not need the AI either.
  await page.getByRole("button", { name: "Change Pain" }).click();
  await page.getByRole("button", { name: "6", exact: true }).click();
  await expect(row(page, "Pain")).toContainText("6");
  await page.getByRole("button", { name: "Yes, this is right" }).click();
  await expect(page.getByRole("heading", { name: "Finished record" })).toBeVisible();
});

test("the next check-in follows up on the last one", async ({ page }) => {
  await start(page);
  for (const button of ["Good", "3", "Skip"]) {
    await page.getByRole("button", { name: button, exact: true }).click();
  }
  await write(page, "A rash on my arm. Is it from the new cream?");
  await page.getByRole("button", { name: "Yes, this is right" }).click();
  await page.getByRole("button", { name: "Start a new check-in" }).click();

  await page.getByRole("button", { name: "Start my check-in" }).click();
  for (const button of ["Low", "6", "Skip"]) {
    await page.getByRole("button", { name: button, exact: true }).click();
  }
  await expect(conversation(page)).toContainText("Last time you mentioned: “A rash on my arm”");
  await write(page, "Better, but still itchy");
  await expect(row(page, "Pain")).toContainText("Last time: 3");
  await expect(row(page, "Symptoms")).toContainText("still itchy");
  await expectNoSidewaysScroll(page);
  await page.getByRole("button", { name: "Yes, this is right" }).click();
  await page.getByRole("button", { name: "Start a new check-in" }).click();

  await page.getByRole("button", { name: "I'm someone else" }).click();
  await page.getByRole("button", { name: "Low", exact: true }).click();
  await page.getByRole("button", { name: "6", exact: true }).click();
  await page.getByRole("button", { name: "Skip" }).click();
  await expect(conversation(page)).toContainText("Do you have any symptoms today?");
});

test("an answer can be spoken, checked and sent", async ({ page }) => {
  await start(page);
  await page.getByRole("button", { name: "Speak" }).click();
  await page.waitForTimeout(500); // record a little sound
  await page.getByRole("button", { name: "Stop", exact: true }).click();
  await expect(page.getByLabel("Your answer")).toHaveValue("Low.");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(conversation(page)).toContainText("How bad is your pain");
});

test("a refresh continues the same check-in", async ({ page }) => {
  await start(page);
  await write(page, "Low.");
  await expect(conversation(page)).toContainText("How bad is your pain");
  await page.reload();
  await expect(conversation(page)).toContainText("How bad is your pain");
});
