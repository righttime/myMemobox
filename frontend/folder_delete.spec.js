import { test, expect } from '@playwright/test';

test.describe('Web Obsidian Folder Deletion Check', () => {
  test('Should delete folder and reflect in sidebar', async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForTimeout(2000);

    // 1. 폴더 생성
    await page.evaluate(() => { window.prompt = () => 'DeleteMe'; });
    await page.click('#btn-new-folder');
    await page.waitForTimeout(1000);
    await expect(page.locator('nav')).toContainText('DeleteMe');

    // 2. 폴더 내 노트 하나 생성 (삭제 전파 확인용)
    await page.click('#btn-new-note');
    await page.fill('input[placeholder="Note Title"]', 'TargetNote');
    await page.fill('input[placeholder="e.g. Project/Work"]', 'DeleteMe');
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(1000);
    await expect(page.locator('nav')).toContainText('TargetNote');

    // 3. 폴더 삭제 (쓰레기통 아이콘 클릭)
    // Confirm 대화상자 자동 수락 설정
    page.on('dialog', dialog => dialog.accept());
    
    // 폴더명 위에 마우스를 올려야 🗑️ 버튼이 보임
    await page.hover('text=📁 DeleteMe');
    await page.click('text=🗑️');
    
    await page.waitForTimeout(2000);

    // 4. 검증: 폴더와 노트가 목록에서 사라졌는지 확인
    await expect(page.locator('nav')).not.toContainText('DeleteMe');
    await expect(page.locator('nav')).not.toContainText('TargetNote');
    
    console.log('FOLDER_UI_DELETE_PASS');
  });
});
