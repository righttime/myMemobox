import { test, expect } from '@playwright/test';
import { execSync } from 'child_process';
import path from 'path';

test.describe('Web Obsidian Ultimate Diagnostic', () => {
  const dbPath = path.resolve('../backend/web_obsidian.db');

  test('UI-to-DB Integrity Check', async ({ page }) => {
    // 1. 초기화: DB 파일을 직접 지우고 시작 (Clean Start)
    try {
      execSync(`del ${dbPath}`); 
      console.log('Cleaned DB for testing.');
    } catch (e) {
      console.log('DB already clean or in use.');
    }

    await page.goto('http://localhost:5173');
    await page.waitForTimeout(1000);

    // 2. 노트 A 생성
    await page.click('button[title="New Note"]');
    await page.fill('input[placeholder="Note Title"]', 'Note Alpha');
    await page.locator('.tiptap').fill('Content of Alpha');
    await page.keyboard.press('Control+s');
    await page.waitForTimeout(1000);

    // 3. 노트 B 생성 및 링크 (중요 구간)
    await page.click('button[title="New Note"]');
    await page.fill('input[placeholder="Note Title"]', 'Note Beta');
    // [[Note Alpha]] 입력
    await page.locator('.tiptap').click();
    await page.keyboard.type('Linking to [[Note Alpha]]');
    
    // UI에서 보라색 하이라이트(Decoration)가 적용되었는지 확인
    const decoration = page.locator('.wiki-link-decoration');
    await expect(decoration).toBeVisible();
    await expect(decoration).toContainText('[[Note Alpha]]');
    console.log('UI Verification: Link is highlighted in editor.');

    await page.keyboard.press('Control+s');
    await page.waitForTimeout(1500);

    // 4. DB 검증: 저장된 데이터가 순수 마크다운인지 확인
    // sqlite3 명령어로 직접 쿼리
    const dbContent = execSync(`sqlite3 ${dbPath} "SELECT content FROM notes WHERE title='Note Beta'"`).toString().trim();
    console.log(`DB Verification: Content stored in DB is -> "${dbContent}"`);
    
    if (dbContent.includes('<span')) {
      throw new Error('CRITICAL FAIL: DB is polluted with HTML tags!');
    }
    expect(dbContent).toBe('Linking to [[Note Alpha]]');

    // 5. 파싱 및 그래프 검증
    const graphResponse = await page.request.get('http://localhost:8000/api/v1/graph');
    const graphData = await graphResponse.json();
    console.log(`API Verification: Graph edges count -> ${graphData.links.length}`);
    expect(graphData.links.length).toBeGreaterThan(0);

    // 6. 새로고침 후 복구 검증
    await page.reload();
    await page.waitForTimeout(1000);
    await expect(page.locator('nav')).toContainText('Note Alpha');
    await page.click('li:has-text("Note Alpha")');
    await expect(page.locator('section:has-text("Backlinks")')).toContainText('Note Beta');
    console.log('Final Verification: System is stable after reload.');
  });
});
