import { test, expect } from '@playwright/test';

test.describe('Web Obsidian Final Check', () => {
  test('full user journey check', async ({ page }) => {
    // 1. 접속 및 초기 상태 확인
    await page.goto('http://localhost:5173');
    await expect(page.locator('h1')).toContainText('Web Obsidian');

    // 2. 노트 생성 (폴더 포함)
    await page.click('button[title="New Note"]');
    await page.fill('input[placeholder="e.g. Project/Work"]', 'Inbox');
    await page.fill('input[placeholder="Note Title"]', 'Test Note');
    // Tiptap 에디터 입력 (contenteditable 영역 찾기)
    await page.locator('.tiptap').fill('Hello #World [[GhostLink]]');
    await page.click('button:has-text("Save")');

    // 3. 사이드바 목록 갱신 확인
    await expect(page.locator('nav')).toContainText('Test Note');

    // 4. 삭제 기능 테스트
    await page.click('button:has-text("Delete")');
    // 브라우저 Confirm 창 수락
    page.on('dialog', dialog => dialog.accept());
    
    // 5. 삭제 후 목록에서 사라졌는지 확인
    await expect(page.locator('nav')).not.toContainText('Test Note');
  });
});
