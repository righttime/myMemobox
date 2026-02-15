import { test, expect } from '@playwright/test';

test.describe('Web Obsidian Markdown Integrity', () => {
  test('Should preserve all markdown formats after save and reload', async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForTimeout(2000);

    // 1. 새 노트 생성
    await page.click('#btn-new-note');
    await page.fill('input[placeholder="Note Title"]', 'FormatCheck');
    
    // 2. 다양한 마크다운 입력
    const editor = page.locator('.tiptap');
    await editor.click();
    // TipTap의 마크다운 입력 규칙 활용
    await page.keyboard.type('# Heading 1');
    await page.keyboard.press('Enter');
    await page.keyboard.type('**Bold Text**');
    await page.keyboard.press('Enter');
    await page.keyboard.type('- List Item 1');
    await page.keyboard.press('Enter');
    await page.keyboard.type('[[WikiLink]]');
    
    // 저장
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(1000);

    // 3. 다른 노트 갔다가 돌아오기 (재로드 시뮬레이션)
    await page.click('button[title="New Note"]'); // 임시 새 노트
    await page.waitForTimeout(500);
    await page.click('li:has-text("FormatCheck")');
    await page.waitForTimeout(1000);

    // 4. 검증: 시각적 요소가 살아있는지 확인
    await expect(page.locator('.tiptap h1')).toContainText('Heading 1');
    await expect(page.locator('.tiptap strong')).toContainText('Bold Text');
    await expect(page.locator('.tiptap li')).toContainText('List Item 1');
    await expect(page.locator('.wiki-link-decoration')).toContainText('[[WikiLink]]');
    
    console.log('INTEGRITY_CHECK_PASSED: All formats preserved.');
  });
});
