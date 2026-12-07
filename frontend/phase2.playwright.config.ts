import { defineConfig } from "@playwright/test";
import base from "./playwright.config";
import { fileURLToPath } from "node:url";
export default defineConfig({
  ...base,
  use: { ...base.use, trace: "off" },
  testMatch: /dynamic\.spec\.ts/,
  timeout: 90_000,
  reporter: [
    ["list"],
    [
      "json",
      {
        outputFile: fileURLToPath(
          new URL("../docs/phase2/browser-tests.json", import.meta.url),
        ),
      },
    ],
  ],
});
