#!/usr/bin/env node
/**
 * Playwright script to capture Executive Dashboard screenshots.
 * Run from frontend: node capture-dashboard.mjs
 */
import { chromium } from 'playwright';
import { fileURLToPath } from 'url';
import path from 'path';
import fs from 'fs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const SCREENSHOTS_DIR = path.join(__dirname, '..', 'docs', 'screenshots');
const BASE_URL = 'http://localhost:3000';

async function main() {
  fs.mkdirSync(SCREENSHOTS_DIR, { recursive: true });

  const browser = await chromium.launch({
    headless: true,
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  try {
    console.log('Navigating to', BASE_URL);
    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForSelector('text=Loading dashboard', { state: 'hidden', timeout: 15000 }).catch(() => {});
    await page.waitForSelector('text=Total Claims', { timeout: 10000 });
    await page.waitForTimeout(2000);

    const screenshot1 = path.join(SCREENSHOTS_DIR, '01_dashboard.png');
    await page.screenshot({ path: screenshot1 });
    console.log('Saved:', screenshot1);

    const scrollHeight = await page.evaluate(() => document.documentElement.scrollHeight);
    if (scrollHeight > 900) {
      await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
      await page.waitForTimeout(1000);
    }
    const screenshot2 = path.join(SCREENSHOTS_DIR, '02_dashboard_bottom.png');
    await page.screenshot({ path: screenshot2 });
    console.log('Saved:', screenshot2);

    console.log('Done.');
  } catch (err) {
    console.error('Error:', err.message);
    throw err;
  } finally {
    await browser.close();
  }
}

main();
