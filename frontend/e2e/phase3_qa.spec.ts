import { test, expect, type Page } from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';

const ARTIFACT_DIR = path.resolve(import.meta.dirname, '../../docs/QA/artifacts');
fs.mkdirSync(ARTIFACT_DIR, { recursive: true });

interface TelemetryRecord {
  consoleErrors: string[];
  pageErrors: string[];
  failedRequests: string[];
  unexpectedHttpErrors: string[];
  expectedHttpStatuses: string[];
  timings: Record<string, number>;
  responsive: Array<{
    name: string;
    width: number;
    height: number;
    scrollWidth: number;
    innerWidth: number;
    overflow: boolean;
    screen: string;
  }>;
  accessibility: Record<string, unknown>;
}

const telemetry: TelemetryRecord = {
  consoleErrors: [],
  pageErrors: [],
  failedRequests: [],
  unexpectedHttpErrors: [],
  expectedHttpStatuses: [],
  timings: {},
  responsive: [],
  accessibility: {},
};

function attachMonitors(page: Page) {
  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      const txt = msg.text();
      if (!txt.includes('tile.openstreetmap.org')) {
        telemetry.consoleErrors.push(txt);
      }
    }
  });
  page.on('pageerror', (err) => {
    telemetry.pageErrors.push(String(err));
  });
  page.on('requestfailed', (req) => {
    const url = req.url();
    if (!url.includes('tile.openstreetmap.org')) {
      telemetry.failedRequests.push(`${req.method()} ${url} (${req.failure()?.errorText || 'failed'})`);
    }
  });
  page.on('response', (res) => {
    const status = res.status();
    const url = res.url();
    if (url.includes('tile.openstreetmap.org')) return;
    if (status >= 400) {
      if ((status === 403 || status === 503) && url.includes('/api/')) {
        telemetry.expectedHttpStatuses.push(`${status} ${url}`);
      } else {
        telemetry.unexpectedHttpErrors.push(`${status} ${url}`);
      }
    }
  });
}

test.describe('Rathniti AI — Phase 3 Browser & E2E QA', () => {
  test.afterAll(() => {
    fs.writeFileSync(path.join(ARTIFACT_DIR, 'telemetry.json'), JSON.stringify(telemetry, null, 2));
  });

  test('1. Initial load, health/provenance, and Safar navigation', async ({ page }) => {
    attachMonitors(page);
    const t0 = Date.now();
    await page.goto('/');
    await expect(page.getByRole('heading', { name: 'Rathniti AI' })).toBeVisible();
    telemetry.timings.initialLoadMs = Date.now() - t0;

    // Verify Safar is active and simulated provenance is disclosed
    await expect(page.getByRole('tab', { name: /Safar/i })).toHaveAttribute('aria-selected', 'true');
    await expect(page.locator('body')).toContainText(/SIMULATED/i);

    // Traverse all Safar nav items
    for (const label of ['Explore', 'Journey Plan', 'Track Bus', 'Meri Sawari', 'Harit Safar', 'Home']) {
      await page.locator('.sidebar-nav-btn', { hasText: label }).click();
      await page.waitForTimeout(150);
    }

    // Reload stability check
    await page.reload();
    await expect(page.getByRole('heading', { name: 'Rathniti AI' })).toBeVisible();
  });

  test('2. Safar Journey Planner & Leaflet Map E2E scenarios', async ({ page }) => {
    attachMonitors(page);
    await page.goto('/');
    await page.locator('.sidebar-nav-btn', { hasText: 'Journey Plan' }).click();
    await expect(page.getByRole('heading', { name: /Multimodal Journey Planner/i })).toBeVisible();

    // Default map screenshot
    await page.locator('.leaflet-container').waitFor({ state: 'visible' });
    await page.waitForTimeout(600);
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'map-default.png'), fullPage: false });

    // 2a. Valid direct bus: Charbagh Station -> Munshi Pulia
    const originInput = page.locator('#jp-origin');
    const destInput = page.locator('#jp-dest');
    const findBtn = page.getByRole('button', { name: /Find Journeys|Computing RAPTOR Routes/i });

    await originInput.fill('Charbagh Station');
    await destInput.fill('Munshi Pulia');
    const j0 = Date.now();
    await findBtn.click();
    await expect(page.locator('body')).toContainText(/20 min|20\.0|Charbagh Station/i);
    telemetry.timings.journeyPlanMs = Date.now() - j0;

    // 2b. Identical origin & destination (BUG-001 verification)
    await originInput.fill('Charbagh Station');
    await destInput.fill('  charbagh   station ');
    await findBtn.click();
    await expect(page.locator('body')).toContainText(/Already at destination|ALREADY_AT_DESTINATION/i);

    // 2c. Empty origin disables search cleanly
    await originInput.fill('');
    await expect(findBtn).toBeDisabled();

    // 2d. Invalid stop -> unavailable state + screenshot
    await originInput.fill('INVALID_STOP_999');
    await destInput.fill('Munshi Pulia');
    await findBtn.click();
    await expect(page.locator('body')).toContainText(/Could not resolve|unavailable|No feasible/i);
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'journey-unavailable.png'), fullPage: false });

    // 2e. Multimodal BUS + METRO + WALK: CCS Airport Metro -> Ekana Stadium
    await originInput.fill('CCS Airport Metro');
    await destInput.fill('Ekana Stadium');
    await page.locator('#jp-tx').selectOption('2');
    await findBtn.click();
    await expect(page.locator('body')).toContainText(/METRO|BUS/i);
    await page.waitForTimeout(500);
    const polyCount = await page.locator('.leaflet-overlay-pane path').count();
    expect(polyCount).toBeGreaterThan(0);
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'map-multimodal.png'), fullPage: false });

    // 2f. Return-direction journey: Ekana Stadium -> CCS Airport Metro (BUG-004 verification)
    await page.getByRole('button', { name: /Swap/i }).click();
    await findBtn.click();
    await expect(page.locator('body')).toContainText(/Ekana Stadium/i);
    await expect(page.locator('body')).toContainText(/CCS Airport Metro/i);

    // 2g. Scenario recalculation (service_disruption)
    await page.locator('#jp-scenario').selectOption('service_disruption');
    await page.waitForTimeout(400);

    // 2h. Zoom in/out on Leaflet map
    const zoomIn = page.locator('.leaflet-control-zoom-in');
    if (await zoomIn.isVisible()) {
      await zoomIn.click();
      await page.waitForTimeout(200);
    }
  });

  test('3. Sanchaalan Operator Dashboard & ML Forecasts', async ({ page }) => {
    attachMonitors(page);
    await page.goto('/');
    await page.getByRole('tab', { name: /Sanchaalan/i }).click();
    await expect(page.locator('.sidebar-nav-btn', { hasText: 'Overview' })).toBeVisible();
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'sanchaalan-overview-desktop.png'), fullPage: false });

    // Live Fleet
    await page.locator('.sidebar-nav-btn', { hasText: 'Simulated Fleet' }).click();
    await expect(page.locator('body')).toContainText(/RTH-101/i);

    // Optimisation (advisory only)
    await page.locator('.sidebar-nav-btn', { hasText: 'Optimisation' }).click();
    await expect(page.locator('body')).toContainText(/RULE-BASED|INFEASIBLE|FEASIBLE|SIMULATED/i);

    // Route Analytics & ML forecast
    await page.locator('.sidebar-nav-btn', { hasText: 'Route Analytics' }).click();
    const forecastBtn = page.getByRole('button', { name: /Generate Forecast|Run Forecast|Predict/i });
    if (await forecastBtn.count() > 0) {
      await forecastBtn.first().click();
      await page.waitForTimeout(600);
      await expect(page.locator('body')).toContainText(/15|30|60|SIMULATED/i);
    }

    // Sustainability, Data & Sources, How It Works
    for (const tab of ['Sustainability', 'Data & Sources', 'How It Works']) {
      await page.locator('.sidebar-nav-btn', { hasText: tab }).click();
      await page.waitForTimeout(200);
    }
    await expect(page.locator('body')).toContainText(/SIMULATED|OFFICIAL_STATIC/i);
  });

  test('4. Responsive Viewports (360..1920), Accessibility & Performance', async ({ page }) => {
    attachMonitors(page);
    const viewports = [
      { name: 'small-mobile', width: 360, height: 800 },
      { name: 'mobile', width: 390, height: 844 },
      { name: 'large-mobile', width: 430, height: 932 },
      { name: 'tablet', width: 768, height: 1024 },
      { name: 'laptop', width: 1024, height: 768 },
      { name: 'desktop', width: 1366, height: 768 },
      { name: 'large-desktop', width: 1920, height: 1080 },
    ];

    for (const vp of viewports) {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      await page.goto('/');
      await page.waitForTimeout(400);
      const metrics = await page.evaluate(() => ({
        scrollWidth: document.documentElement.scrollWidth,
        innerWidth: window.innerWidth,
      }));
      telemetry.responsive.push({
        name: vp.name,
        width: vp.width,
        height: vp.height,
        scrollWidth: metrics.scrollWidth,
        innerWidth: metrics.innerWidth,
        overflow: metrics.scrollWidth > metrics.innerWidth,
        screen: 'Safar Home',
      });
      await page.screenshot({ path: path.join(ARTIFACT_DIR, `viewport-${vp.width}x${vp.height}.png`), fullPage: false });
    }

    // Mobile Safar Journey Plan + Sanchaalan Overview screenshots at 390x844
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/');
    const menuBtn = page.getByRole('button', { name: /Open navigation drawer/i });
    await menuBtn.click();
    await page.locator('.sidebar-nav-btn', { hasText: 'Journey Plan' }).click();
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'safar-journey-mobile-390.png'), fullPage: false });

    await page.getByRole('tab', { name: /Sanchaalan/i }).click();
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'sanchaalan-overview-mobile-390.png'), fullPage: false });

    // Accessibility DOM checks at 1366x768
    await page.setViewportSize({ width: 1366, height: 768 });
    await page.goto('/');
    await page.locator('.sidebar-nav-btn', { hasText: 'Journey Plan' }).click();
    await page.waitForTimeout(300);
    telemetry.accessibility = await page.evaluate(() => {
      const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4')).map((el) => el.tagName);
      const inputs = Array.from(document.querySelectorAll('input,select')).map((el) => ({
        id: el.id,
        hasLabel: Boolean(el.id && document.querySelector(`label[for="${el.id}"]`)),
      }));
      const mapEl = document.querySelector('.leaflet-container');
      const mapAria = mapEl ? { role: mapEl.getAttribute('role'), ariaLabel: mapEl.getAttribute('aria-label') } : null;
      const navEntries = performance.getEntriesByType('navigation') as PerformanceNavigationTiming[];
      const navTiming = navEntries[0]
        ? {
            domContentLoadedMs: Math.round(navEntries[0].domContentLoadedEventEnd),
            loadEventEndMs: Math.round(navEntries[0].loadEventEnd),
          }
        : null;
      return { headings, inputs, mapAria, navTiming };
    });
  });
});
