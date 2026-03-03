#!/usr/bin/env node
/**
 * Playwright script to capture Claims page screenshots.
 * Run from frontend dir: node capture-claims-screenshots.mjs
 */
import { chromium } from 'playwright';
import { fileURLToPath } from 'url';
import path from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const SCREENSHOTS_DIR = path.join(__dirname, '..', 'docs', 'screenshots');
const BASE_URL = 'http://localhost:3000';

async function main() {
  let browser;
  try {
    browser = await chromium.launch({ headless: true, channel: 'chrome' });
  } catch {
    browser = await chromium.launch({ headless: true });
  }
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await context.newPage();

  try {
    console.log('Navigating to', BASE_URL + '/claims');
    await page.goto(BASE_URL + '/claims', { waitUntil: 'networkidle' });

    await page.waitForSelector('text=claims loaded', { timeout: 10000 });
    await page.waitForTimeout(500);

    const screenshot1 = path.join(SCREENSHOTS_DIR, '03_claims.png');
    await page.screenshot({ path: screenshot1 });
    console.log('Saved:', screenshot1);

    await page.click('button:has-text("Submit Claim")');
    await page.waitForSelector('text=Submit New Claim', { state: 'visible' });

    await page.getByPlaceholder('MEM-00000007').fill('MEM-00000007');
    await page.getByPlaceholder('3746317213').fill('3746317213');
    await page.locator('input[type="date"]').fill('2026-02-20');
    await page.getByPlaceholder('J06.9').fill('J06.9');
    await page.getByPlaceholder('99214').fill('99214');
    await page.getByPlaceholder('185.00').fill('185.00');
    await page.getByPlaceholder('1').first().fill('1');
    await page.getByPlaceholder('11').fill('11');

    await page.click('button:has-text("Submit & Adjudicate")');

    // Wait for adjudication to complete
    await page.waitForTimeout(6000);

    const screenshot2 = path.join(SCREENSHOTS_DIR, '04_claims_submit.png');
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
