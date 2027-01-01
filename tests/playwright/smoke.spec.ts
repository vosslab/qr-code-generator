/// <reference types="node" />
import { readFile } from "node:fs/promises";
import { test, expect } from "@playwright/test";

test("download the displayed LEGO build and clear invalid results", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("radio", { name: "LEGO Bubbles" }).check();
  await expect(page.getByRole("status")).toContainText("29 \u00d7 29 grid on 32 \u00d7 32 studs");
  const status = page.getByRole("status");
  const original = Number((await status.innerText()).match(/(\d+) pieces/)![1]);
  await page.getByLabel("Use fewer pieces").check();
  await expect(status).toContainText("saved");
  await expect(page.getByText("ZXing read the flat and simulated angled previews.")).toBeVisible();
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
  expect(count).toBeLessThan(original);
  await expect(status).toContainText(`${count} pieces \u00b7 ${original - count} saved`);
  expect(placements).toHaveLength(count);
  await page.getByLabel("Image format").selectOption("WebP");
  const image = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download WebP" }).click();
  expect((await image).suggestedFilename()).toBe("qr.webp");
  const archive = page.waitForEvent("download");
  await page.getByRole("button", { name: /Build ZIP/ }).click();
  expect((await archive).suggestedFilename()).toBe("qr.zip");
  await page.getByLabel("Fill baseplate").uncheck();
  await expect(page.getByRole("status")).toContainText("21 \u00d7 21 grid on 32 \u00d7 32 studs");
  await page.getByLabel("Text or URL").fill("x".repeat(500));
  await expect(page.getByRole("status")).toContainText("does not fit");
  await expect(page.getByText("Parts list .csv")).toBeDisabled();
  await expect(page.getByRole("button", { name: /Build ZIP/ })).toBeDisabled();
});

test("check the current text locally and clear the result on edit", async ({ page }) => {
  await page.goto("./");
  const text = page.getByLabel("Text or URL");
  await text.fill("NILTC \u2022 caf\u00e9");
  await page.getByRole("button", { name: "Check preview with ZXing" }).click();
  const result = page.getByText("ZXing read the preview on white.");
  await expect(result).toBeVisible();
  await text.fill("New code");
  await expect(result).toBeHidden();
});
