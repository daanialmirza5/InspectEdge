import { chromium } from 'playwright';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const projectRoot = path.resolve(__dirname, '..');
const screenshotsDir = path.join(projectRoot, 'docs', 'screenshots');

async function main() {
  const browser = await chromium.launch({
    channel: 'msedge',
    headless: true,
  });

  const context = await browser.newContext({
    viewport: { width: 1366, height: 860 },
    deviceScaleFactor: 1.5,
  });

  const page = await context.newPage();

  console.log('1. Capturing Dashboard...');
  await page.goto('http://localhost:5173/', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: path.join(screenshotsDir, '01_dashboard.png'), fullPage: false });

  console.log('2. Capturing New Inspection...');
  await page.goto('http://localhost:5173/new', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(screenshotsDir, '02_new_inspection.png'), fullPage: false });

  console.log('3. Running Inspection & Capturing Result...');
  const sampleImagePath = path.join(projectRoot, 'frontend', 'src', 'assets', 'hero.png');
  const fileInput = await page.$('input[type="file"]');
  if (fileInput) {
    await fileInput.setInputFiles(sampleImagePath);
    await page.waitForTimeout(500);
    // Find Run Inspection button and click
    const runBtn = await page.$('button:has-text("Run Inspection")');
    if (runBtn) {
      await runBtn.click();
      await page.waitForURL(/\/inspections\/.+/, { timeout: 30000 });
      await page.waitForTimeout(2000);
      await page.screenshot({ path: path.join(screenshotsDir, '03_inspection_result.png'), fullPage: false });
    }
  }

  console.log('4. Capturing History...');
  await page.goto('http://localhost:5173/history', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: path.join(screenshotsDir, '04_history.png'), fullPage: false });

  console.log('5. Capturing Analytics...');
  await page.goto('http://localhost:5173/analytics', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: path.join(screenshotsDir, '05_analytics.png'), fullPage: false });

  console.log('6. Capturing Settings...');
  await page.goto('http://localhost:5173/settings', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: path.join(screenshotsDir, '06_settings.png'), fullPage: false });

  console.log('All screenshots captured successfully!');
  await browser.close();
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
