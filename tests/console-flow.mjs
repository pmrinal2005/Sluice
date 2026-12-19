import chromium from "@sparticuz/chromium";
import { chromium as pw } from "playwright";
const browser = await pw.launch({
  args: chromium.args,
  executablePath: await chromium.executablePath(),
  headless: true,
});
try {
  const page = await browser.newPage({ viewport: { width: 390, height: 850 } });
  page.setDefaultTimeout(10000);
  page.on("pageerror", (e) => console.error(e.message));
  await page.goto(process.argv[2], { waitUntil: "networkidle" });
  await page.locator(".packs button").first().click();
  await page.locator(".notice").waitFor();
  await page.locator(".packs button").first().click();
  await page.locator(".notice").filter({ hasText: "shadow" }).waitFor();
  console.log("Policy round trip OK");
  await page.getByText("Run chaos replay").click();
  await page.getByText("Complete · 125 / 125").waitFor();
  console.log("Chaos stream complete");
  await page.getByText("Export evidence bundle").click();
  await page.getByText("Evidence bundle created", { exact: false }).waitFor();
  await page.locator(".bundle button").first().click();
  await page.getByText("Verified · 6 files matched").waitFor();
  console.log("Evidence export + verification OK");
} finally {
  await browser.close();
}
