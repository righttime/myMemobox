import { test, expect } from '@playwright/test';

test.describe('Web Obsidian Comprehensive Fix Check', () => {
  test('Should handle Folder creation and Note Linking correctly', async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForTimeout(2000);

    // 1. 폴더 생성 (ID 사용)
    await page.evaluate(() => { window.prompt = () => 'ManualFolder'; });
    await page.click('#btn-new-folder');
    await page.waitForTimeout(1000);
    
    // 사이드바에 폴더가 나타났는지 확인
    await expect(page.locator('nav')).toContainText('ManualFolder');
    console.log('Folder "ManualFolder" created successfully.');

    // 2. 해당 폴더 내 노트 생성
    await page.click('#btn-new-note');
    await page.fill('input[placeholder="Note Title"]', 'Alpha Note');
    // Folder 입력은 수동으로 (Test 필드 사용)
    const folderInput = page.locator('input[placeholder="e.g. Project/Work"]');
    await folderInput.fill('ManualFolder');
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(1000);

    // 3. 링크 노트 생성 및 엣지 확인
    await page.click('#btn-new-note');
    await page.fill('input[placeholder="Note Title"]', 'Beta Note');
    await page.locator('.tiptap').fill('Link to [[Alpha Note]]');
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(2000);

    // 백엔드 그래프 데이터 직접 검증
    const graphResponse = await page.request.get('http://localhost:8000/api/v1/graph');
    const graphData = await graphResponse.json();
    console.log(`Verified Graph Edges: ${graphData.links.length}`);
    expect(graphData.links.length).toBeGreaterThan(0);

    // 4. 백링크 확인
    await page.click('li:has-text("Alpha Note")');
    await page.waitForTimeout(1000);
    await expect(page.locator('section:has-text("Backlinks")')).toContainText('Beta Note');
    console.log('Comprehensive Check Completed: ALL PASS');
  });
});
