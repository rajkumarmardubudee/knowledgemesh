import { expect, test } from "@playwright/experimental-ct-react";

import { Button } from "@/components/ui/button";

test("renders button content", async ({ mount }) => {
  const component = await mount(<Button>Upload document</Button>);

  await expect(component).toContainText("Upload document");
});

test("supports disabled state", async ({ mount }) => {
  const component = await mount(<Button disabled>Upload document</Button>);

  await expect(component).toBeDisabled();
});
