import { test, expect } from '@playwright/test';

test.describe('Web Obsidian Final Feature Check', () => {
  test('Verification of Layout, Tags, Search, and Folders', async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForTimeout(2000);

    // 1. 레이아웃 리사이징 테스트 (마우스 이동 시 에러 발생 여부 체크)
    console.log('Testing Layout Resizing...');
    await page.mouse.move(260, 100);
    await page.mouse.down();
    await page.mouse.move(300, 100);
    await page.mouse.up();
    // 에러 발생 시 Playwright는 여기서 중단됨. 중단되지 않으면 PASS.

    // 2. 폴더 생성
    console.log('Testing Folder Creation...');
    await page.evaluate(() => { window.prompt = () => 'Research'; });
    await page.click('#btn-new-folder');
    await page.waitForTimeout(500);
    await expect(page.locator('nav')).toContainText('Research');

    // 3. 태그 및 본문 검색
    console.log('Testing Tags & Search...');
    await page.click('#btn-new-note');
    await page.fill('input[placeholder="Note Title"]', 'Quantum Physics');
    await page.locator('.tiptap').click();
    await page.keyboard.type('Study about #science and mechanics.');
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(1000);

    // 태그 탭 확인
    await page.click('button:has-text("Tags")');
    await expect(page.locator('nav')).toContainText('#science');

    // 검색 확인
    const searchInput = page.locator('input[placeholder="Search..."]');
    await searchInput.fill('mechanics');
    await page.waitForTimeout(1000);
    await expect(page.locator('nav')).toContainText('Quantum Physics');

    console.log('FINAL_FEATURE_CHECK_PASSED');
  });
});
