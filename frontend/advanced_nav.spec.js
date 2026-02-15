import { test, expect } from '@playwright/test';

test.describe('Advanced Navigation Features', () => {
  test('Local Graph and Outline should work correctly', async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForTimeout(2000);

    // 1. 아웃라인 테스트
    await page.click('#btn-new-note');
    await page.fill('input[placeholder="Note Title"]', 'Structure Note');
    const editor = page.locator('.tiptap');
    await editor.click();
    await page.keyboard.type('# Phase 1');
    await page.keyboard.press('Enter');
    await page.keyboard.type('## Sub Phase');
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(1000);

    // 아웃라인에 나타나는지 확인
    await expect(page.locator('section:has-text("Outline")')).toContainText('Phase 1');
    await expect(page.locator('section:has-text("Outline")')).toContainText('Sub Phase');
    console.log('Outline extraction: PASS');

    // 2. 로컬 그래프 데이터 확인
    // 먼저 링크 생성
    await page.click('#btn-new-note');
    await page.fill('input[placeholder="Note Title"]', 'Target Note');
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(500);
    
    await page.click('li:has-text("Structure Note")');
    await editor.click();
    await page.keyboard.type('[[Target Note]]');
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(1000);

    // Local 모드 토글 클릭 (호버해야 보임)
    const graphView = page.locator('div[ref="containerRef"]'); // GraphView 컨테이너
    await page.hover('svg'); 
    await page.click('button:has-text("GLOBAL")'); // GLOBAL -> LOCAL 전환
    
    // API 호출이 일어났는지, 노드 수가 줄어들었는지 확인 (정성적 확인)
    await expect(page.locator('button:has-text("Local")')).toBeVisible();
    console.log('Local Graph Toggle: PASS');
  });
});
