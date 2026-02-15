import { test, expect } from '@playwright/test';
import { execSync } from 'child_process';
import path from 'path';
import fs from 'fs';

test.describe('Web Obsidian Final Diagnostic', () => {
  const dbPath = path.resolve('../backend/web_obsidian.db');

  test('E2E Full Flow Integrity Check', async ({ page }) => {
    // 1. Clean Start
    await page.goto('http://localhost:5173');
    await page.waitForTimeout(2000);

    // 2. Folder Creation Test
    console.log('STEP 1: Folder Creation');
    await page.evaluate(() => { window.prompt = () => 'MyProject'; });
    await page.click('#btn-new-folder');
    await page.waitForTimeout(1000);
    
    // Check Sidebar
    const sidebarText = await page.locator('nav').innerText();
    console.log('Sidebar Content:', sidebarText.replace(/\n/g, ' | '));
    
    // 3. Note Creation in Folder
    console.log('STEP 2: Note Creation');
    await page.click('#btn-new-note');
    await page.fill('input[placeholder="Note Title"]', 'Alpha');
    await page.fill('input[placeholder="e.g. Project/Work"]', 'MyProject');
    await page.locator('.tiptap').fill('I am Alpha');
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(1000);

    // 4. Link Creation and Graph Check
    console.log('STEP 3: Link and Graph Check');
    await page.click('#btn-new-note');
    await page.fill('input[placeholder="Note Title"]', 'Beta');
    await page.locator('.tiptap').fill('Linking to [[Alpha]]');
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(2000);

    // Check Graph API
    const graphResponse = await page.request.get('http://localhost:8000/api/v1/graph');
    const graphData = await graphResponse.json();
    console.log('Graph Links Data:', JSON.stringify(graphData.links));

    // 5. Final Assertions
    expect(sidebarText).toContain('MyProject');
    expect(graphData.links.length).toBeGreaterThan(0);
    
    console.log('SUCCESS: Diagnostic finished.');
  });
});
