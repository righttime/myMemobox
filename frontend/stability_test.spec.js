import { test, expect } from '@playwright/test';

test.describe('Web Obsidian Final Stability Check', () => {
  test('Full Workflow: Folder -> Note -> Link -> Delete', async ({ page }) => {
    // 1. 초기 로딩 대기
    await page.goto('http://localhost:5173');
    const title = page.locator('h1:has-text("Web Obsidian")');
    await expect(title).toBeVisible({ timeout: 10000 });

    // 2. 폴더 생성 (prompt 우회)
    console.log('Testing Folder Creation...');
    await page.evaluate(() => { window.prompt = () => 'AutoFolder'; });
    await page.click('#btn-new-folder');
    await page.waitForTimeout(1000);
    await expect(page.locator('nav')).toContainText('AutoFolder');

    // 3. 노트 생성 및 링크 입력
    console.log('Testing Note Creation & Linking...');
    await page.click('#btn-new-note');
    await page.fill('input[placeholder="Note Title"]', 'Alpha');
    await page.fill('input[placeholder="e.g. Project/Work"]', 'AutoFolder');
    
    // Tiptap 에디터에 마크다운 입력
    await page.locator('.tiptap').click();
    await page.keyboard.type('Link to [[Beta]]');
    await page.keyboard.press('Control+s');
    
    // 저장 후 목록 갱신 확인
    await page.waitForTimeout(2000);
    await expect(page.locator('nav')).toContainText('Alpha');
    await expect(page.locator('nav')).toContainText('Beta'); // Ghost Note 자동 생성 확인

    // 4. 삭제 기능 테스트
    console.log('Testing Deletion...');
    await page.click('li:has-text("Alpha")');
    page.on('dialog', dialog => dialog.accept());
    await page.click('button:has-text("Delete")');
    
    await page.waitForTimeout(1000);
    await expect(page.locator('nav')).not.toContainText('Alpha');
    
    console.log('STABILITY_CHECK_PASSED');
  });
});
