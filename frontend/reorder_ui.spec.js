import { test, expect } from '@playwright/test';

test.describe('Web Obsidian Final Reorder Check', () => {
  test('Drag and drop reorder test', async ({ page }) => {
    // 1. 접속 및 초기 데이터 로딩 대기
    await page.goto('http://localhost:5173');
    await page.waitForSelector('#btn-new-note', { state: 'visible', timeout: 15000 });

    // 2. 노트 Alpha 생성
    await page.click('#btn-new-note');
    await page.fill('input[placeholder="Note Title"]', 'Note_X');
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(1000);

    // 3. 노트 Beta 생성
    await page.click('#btn-new-note');
    await page.fill('input[placeholder="Note Title"]', 'Note_Y');
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(1500);

    // 4. 드래그 앤 드롭 수행 (순서 바꾸기)
    const source = page.locator('.note-row:has-text("Note_X")');
    const target = page.locator('.note-row:has-text("Note_Y")');
    
    console.log('Dragging Note_X to Note_Y...');
    await source.dragTo(target);
    await page.waitForTimeout(2000);

    // 5. 검증: 목록의 첫 번째 아이템 확인
    const firstNote = page.locator('.note-row').first();
    await expect(firstNote).toBeVisible();
    const text = await firstNote.innerText();
    console.log('Current First Note:', text);
    
    // 순서가 바뀌었음을 확인
    expect(text).toContain('Note_X');
    console.log('SUCCESS: Reordering confirmed.');
  });
});
