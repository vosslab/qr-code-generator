/// <reference types="node" />
import { readFile } from "node:fs/promises";
import { test, expect } from "@playwright/test";

test("download the displayed LEGO build and clear invalid results", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("radio", { name: "LEGO Bubbles" }).check();
  await expect(page.getByRole("status")).toContainText("29 × 29 grid on 32 × 32 studs");
  const files: string[] = [];
  for (const name of ["LDraw .ldr", "Parts list .csv"]) {
    const pending = page.waitForEvent("download");
    await page.getByRole("button", { name }).click();
    files.push(await readFile(await (await pending).path(), "utf8"));
  }
  const placements = files[0]!.split("\r\n").filter((line) => line.startsWith("1 "));
  const rows = files[1]!.trim().split("\r\n").slice(1);
  const count = rows.reduce((total, row) => total + Number(row.split(",").slice(-2)[0]), 0);
  expect(count).toBeGreaterThan(1);
  expect(placements).toHaveLength(count);
  await page.getByLabel("Fill baseplate").uncheck();
  await expect(page.getByRole("status")).toContainText("21 × 21 grid on 32 × 32 studs");
  await page.getByLabel("Text or URL").fill("x".repeat(500));
  await expect(page.getByRole("status")).toContainText("does not fit");
  await expect(page.getByText("Parts list .csv")).toBeDisabled();
});
