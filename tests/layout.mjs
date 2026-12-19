import chromium from "@sparticuz/chromium";
import { chromium as pw } from "playwright";
const browser = await pw.launch({
  args: chromium.args,
  executablePath: await chromium.executablePath(),
  headless: true,
});
try {
  const page = await browser.newPage();
  page.on("pageerror", console.error);
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto(process.argv[2], { waitUntil: "networkidle" });
    for (const label of ["Pulse", "Prove", "Guard", "Canvas"]) {
      await page
        .getByRole("button", { name: label, exact: true })
        .first()
        .click();
      await page.waitForTimeout(300);
      const result = await page.evaluate(() => [
        document.documentElement.scrollWidth,
        document.querySelector("h1")?.innerText,
        document.querySelector(".mastRight span")?.textContent,
      ]);
      console.log(width, label, result);
      if (result[0] > width || !result[1]) process.exitCode = 1;
      await page.screenshot({ path: `/tmp/${label}${width}.png` });
    }
  }
} finally {
  await browser.close();
}
