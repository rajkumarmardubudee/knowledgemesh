import { expect, test } from "@playwright/test";

test("renders the login form", async ({ page }) => {
  await page.goto("/login");

  await expect(page.getByRole("heading", { name: "KnowledgeMesh" })).toBeVisible();
  await expect(page.getByLabel("Email")).toHaveValue("admin@knowledgemesh.local");
  await expect(page.getByLabel("Password")).toHaveValue("knowledge-mesh");
  await expect(page.getByRole("button", { name: "Sign in" })).toBeEnabled();
});

test("valid credentials navigate to the chat workspace", async ({ page }) => {
  await page.goto("/login");

  await page.getByLabel("Email").fill("admin@knowledgemesh.local");
  await page.getByLabel("Password").fill("knowledge-mesh");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL(/\/chat/);
});
