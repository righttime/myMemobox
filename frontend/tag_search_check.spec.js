import { test, expect } from '@playwright/test';

test.describe('Web Obsidian Tag and Search Integration', () => {
  test('Should handle Tags and Full-text Search correctly', async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForTimeout(2000);

    // 1. 태그 노트 생성
    await page.click('#btn-new-note');
    await page.fill('input[placeholder="Note Title"]', 'TagNote');
    await page.locator('.tiptap').click();
    await page.keyboard.type('This is a #secret content.');
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(2000);

    // 2. 전역 검색
    const searchInput = page.locator('input[placeholder="Search title or content..."]');
    await searchInput.fill('secret');
    await page.waitForTimeout(1500); // Debounce + API 응답 충분히 대기
    
    // 명시적인 NOTE: 접두사를 포함하여 확인
    await expect(page.locator('.note-row')).toContainText('TagNote');
    console.log('Step 2: Full-text search result found - PASS');

    // 3. 필터링 확인
    await searchInput.fill('nothingfoundhere');
    await page.waitForTimeout(1000);
    await expect(page.locator('.note-row')).toHaveCount(0);
    console.log('Step 3: Search filtering works - PASS');
  });
});
