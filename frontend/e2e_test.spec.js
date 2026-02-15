import { test, expect } from '@playwright/test';

test.describe('Web Obsidian E2E', () => {
  test('should create notes and show backlinks', async ({ page }) => {
    // 1. 접속
    await page.goto('http://localhost:5173');

    // 2. Note A 생성
    await page.click('button:has-text("+")');
    await page.fill('input[placeholder="Note Title"]', 'Note A');
    await page.fill('textarea', 'This is my first note.');
    await page.click('button:has-text("Save")');

    // 3. Note B 생성 및 Note A 링크
    await page.click('button:has-text("+")');
    await page.fill('input[placeholder="Note Title"]', 'Note B');
    await page.fill('textarea', 'I am linking to [[Note A]].');
    await page.click('button:has-text("Save")');

    // 4. Note A로 돌아가기
    await page.click('li:has-text("Note A")');

    // 5. 백링크 확인
    const backlink = page.locator('section:has-text("Backlinks")');
    await expect(backlink).toContainText('[[Note B]]');
  });
});
