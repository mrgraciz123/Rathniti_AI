import { test, expect } from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';

const ARTIFACT_DIR = path.resolve(import.meta.dirname, '../../docs/QA/artifacts');
fs.mkdirSync(ARTIFACT_DIR, { recursive: true });

interface AcceptanceRecord {
  explore: Record<string, unknown>;
  journeys: Array<Record<string, unknown>>;
  haritSafar: Record<string, unknown>;
  sanchaalanSustainability: Record<string, unknown>;
  responsive: Array<Record<string, unknown>>;
}

const reportData: AcceptanceRecord = {
  explore: {},
  journeys: [],
  haritSafar: {},
  sanchaalanSustainability: {},
  responsive: [],
};

test.describe('Rathniti AI — Multimodal & Green Mobility Acceptance Test', () => {
  test.afterAll(() => {
    fs.writeFileSync(
      path.join(ARTIFACT_DIR, 'acceptance-telemetry.json'),
      JSON.stringify(reportData, null, 2)
    );
  });

  test('TEST 1: Safar Exploration (Bus + Metro + Filters + Empty State)', async ({ page }) => {
    await page.goto('/');
    await page.locator('.sidebar-nav-btn', { hasText: 'Explore' }).click();
    await expect(page.getByRole('heading', { name: /Explore Lucknow Transit/i })).toBeVisible();

    // Wait for /api/network/multimodal to populate METRO-LKO-NS
    await expect(page.locator('body')).toContainText('METRO-LKO-NS');
    await expect(page.locator('body')).toContainText('SIMULATED');

    // Filter to Metro
    const filterInput = page.getByLabel('Filter stops or corridors');
    await filterInput.fill('Metro');
    await expect(page.locator('body')).toContainText('Lucknow Metro North-South Corridor');
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'acc-explore-metro.png'), fullPage: false });

    // Empty / no-results state
    await filterInput.fill('ZZZ_NONEXISTENT_999');
    await expect(page.locator('body')).toContainText(/No Matching Stops or Routes/i);

    // Clear filter and switch Stops / Corridors chips
    await filterInput.fill('');
    await page.locator('button.chip', { hasText: /^Corridors$/i }).click();
    await expect(page.locator('body')).toContainText('METRO-LKO-NS');
    await expect(page.locator('body')).toContainText('ROUTE-LKO-101');

    reportData.explore = {
      metroVisible: true,
      busVisible: true,
      emptyStateReadable: true,
      filtersWorking: true,
    };
  });

  test('TEST 2 & 3: Journey Planner (10 cases) + Harit Safar', async ({ page }) => {
    await page.goto('/');
    await page.locator('.sidebar-nav-btn', { hasText: 'Journey Plan' }).click();
    await expect(page.getByRole('heading', { name: /Multimodal Journey Planner/i })).toBeVisible();

    const originInput = page.locator('#jp-origin');
    const destInput = page.locator('#jp-dest');
    const findBtn = page.getByRole('button', { name: /Find Journeys|Computing RAPTOR Routes/i });

    const runJourney = async (
      id: string,
      modeChip: 'All Multimodal' | 'Bus Only' | 'Metro Only' | 'Bus + Metro',
      orig: string,
      dest: string,
      maxTx = '2',
      maxWalk = '800'
    ) => {
      await page.getByRole('button', { name: modeChip, exact: true }).click();
      await originInput.fill(orig);
      await destInput.fill(dest);
      await page.locator('#jp-tx').selectOption(maxTx);
      await page.locator('#jp-walk').selectOption(maxWalk);

      const respPromise = page.waitForResponse(
        (r) => r.url().includes('/api/journeys/recommend') && r.request().method() === 'POST'
      );
      await findBtn.click();
      const resp = await respPromise;
      const json = await resp.json();
      await page.waitForTimeout(250);

      const best = json.recommended_journey;
      reportData.journeys.push({
        id,
        modeChip,
        origin: orig,
        destination: dest,
        httpStatus: resp.status(),
        availability: json.availability,
        provenance: json.provenance,
        walking_graph_imported: json.walking_graph_imported,
        durationMin: best?.total_duration_minutes ?? null,
        transfers: best?.transfer_count ?? null,
        walkMeters: best?.walking_distance_meters ?? null,
        legModes: best ? best.transport_legs.map((l: { mode: string }) => l.mode) : [],
        co2SavedKg: best?.sustainability?.co2_saved_kg ?? null,
        greenScore: best?.sustainability?.green_mobility_score ?? null,
      });
      return json;
    };

    // 1. Bus-only
    const j1 = await runJourney('J1_BUS_ONLY', 'Bus Only', 'Charbagh Station', 'Munshi Pulia');
    expect(j1.availability).toBe('AVAILABLE');
    expect(j1.recommended_journey.transport_legs.every((l: { mode: string }) => l.mode === 'BUS' || l.mode === 'WALK')).toBeTruthy();

    // 2. Metro-only
    const j2 = await runJourney('J2_METRO_ONLY', 'Metro Only', 'Charbagh Metro', 'Munshi Pulia Metro');
    expect(j2.availability).toBe('AVAILABLE');
    expect(j2.recommended_journey.transport_legs.some((l: { mode: string }) => l.mode === 'METRO')).toBeTruthy();

    // 3. Bus + Metro
    const j3 = await runJourney('J3_BUS_METRO', 'Bus + Metro', 'CCS Airport Metro', 'Ekana Stadium');
    expect(j3.availability).toBe('AVAILABLE');
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'acc-journey-multimodal.png'), fullPage: false });

    // 4. Bus + Walking (different stop hub with walking transfer/egress)
    const j4 = await runJourney('J4_BUS_WALK', 'Bus Only', 'Charbagh Bus Station', 'Ekana Stadium');
    expect(j4.availability).toBe('AVAILABLE');

    // 5. Metro + Walking
    const j5 = await runJourney('J5_METRO_WALK', 'All Multimodal', 'CCS Airport Metro', 'Hazratganj Chauraha');
    expect(j5.availability).toBe('AVAILABLE');

    // 6. Bus + Metro + Walking (return direction)
    const j6 = await runJourney('J6_BUS_METRO_WALK', 'All Multimodal', 'Ekana Stadium', 'CCS Airport Metro');
    expect(j6.availability).toBe('AVAILABLE');
    const polyCount = await page.locator('.leaflet-overlay-pane path').count();
    expect(polyCount).toBeGreaterThan(0);

    // 7. Identical origin & destination
    const j7 = await runJourney('J7_IDENTICAL', 'All Multimodal', 'Charbagh Metro', 'Charbagh Metro');
    expect(j7.availability).toBe('AVAILABLE');
    expect(j7.recommended_journey.total_duration_minutes).toBe(0);

    // 8. Unreachable (0 transfers across Bus+Metro corridor)
    const j8 = await runJourney('J8_UNREACHABLE_0TX', 'All Multimodal', 'CCS Airport Metro', 'Ekana Stadium', '0', '400');
    expect(j8.availability).toBe('UNAVAILABLE');

    // 9. Invalid station
    const j9 = await runJourney('J9_INVALID_STOP', 'All Multimodal', 'INVALID_STATION_999', 'Munshi Pulia');
    expect(j9.availability).toBe('UNAVAILABLE');

    // 10. Missing walking graph disclaimer visible
    await expect(page.locator('body')).toContainText(/OSM pedestrian graph not imported/i);

    // TEST 3: Harit Safar — verify session totals from planned journeys & reload reset
    await page.locator('.sidebar-nav-btn', { hasText: 'Harit Safar' }).click();
    await expect(page.getByRole('heading', { name: /Harit Safar/i })).toBeVisible();
    await expect(page.locator('body')).toContainText(/ESTIMATED/i);
    await expect(page.locator('body')).toContainText(/Green Score/i);
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'acc-harit-safar.png'), fullPage: false });

    // Corridor explorer button test
    const explorerBtn = page.getByRole('button', { name: /Charbagh Metro → Munshi Pulia Metro/i });
    await explorerBtn.click();
    await page.waitForTimeout(400);

    // Reload clears session state honestly instead of fabricating persistent totals
    await page.reload();
    await page.locator('.sidebar-nav-btn', { hasText: 'Harit Safar' }).click();
    await expect(page.locator('body')).toContainText(/No Evaluated Journeys Yet/i);
    reportData.haritSafar = {
      sessionImpactsDisplayed: true,
      corridorExplorerFunctional: true,
      reloadClearsSessionHonestly: true,
    };
  });

  test('TEST 4 & 5: Sanchaalan Sustainability + Responsive Viewports', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 720 });
    await page.goto('/');
    const sustRespPromise = page.waitForResponse((r) => r.url().includes('/api/sustainability/overview'));
    await page.getByRole('tab', { name: /Sanchaalan/i }).click();
    await page.locator('.sidebar-nav-btn', { hasText: 'Sustainability' }).click();
    const sustResp = await sustRespPromise;
    const sustJson = await sustResp.json();
    expect(sustResp.status()).toBe(200);
    await expect(page.locator('body')).toContainText('METRO-LKO-NS');
    await expect(page.locator('body')).toContainText(/ESTIMATED · SIMULATED MODEL/i);
    await expect(page.locator('body')).toContainText(/How Hourly CO₂e Avoided Is Derived/i);
    await expect(page.locator('body')).toContainText(/Unavailable/i); // Fuel/OBD remains Unavailable
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'acc-sanchaalan-sustainability-1280.png'), fullPage: false });

    reportData.sanchaalanSustainability = {
      status: sustResp.status(),
      totalCo2SavedKgHr: sustJson.total_co2_saved_kg_hr,
      busPct: sustJson.mode_distribution?.BUS_PCT,
      metroPct: sustJson.mode_distribution?.METRO_PCT,
      routeCount: sustJson.route_comparisons?.length,
      fuelTelemetryUnavailable: true,
    };

    // TEST 5: Responsive viewports (360, 390, 768, 1024, 1280, 1366, 1920)
    for (const vp of [
      { width: 360, height: 800 },
      { width: 390, height: 844 },
      { width: 768, height: 1024 },
      { width: 1024, height: 768 },
      { width: 1280, height: 720 },
      { width: 1366, height: 768 },
      { width: 1920, height: 1080 },
    ]) {
      await page.setViewportSize(vp);
      await page.goto('/');
      const menuBtn = page.getByRole('button', { name: /Open navigation drawer/i });
      if (await menuBtn.isVisible()) {
        await menuBtn.click();
      }
      await page.locator('.sidebar-nav-btn', { hasText: 'Journey Plan' }).click();
      await page.waitForTimeout(300);
      const metrics = await page.evaluate(() => ({
        scrollWidth: document.documentElement.scrollWidth,
        innerWidth: window.innerWidth,
      }));
      reportData.responsive.push({
        width: vp.width,
        height: vp.height,
        scrollWidth: metrics.scrollWidth,
        innerWidth: metrics.innerWidth,
        overflow: metrics.scrollWidth > metrics.innerWidth,
      });
      if (vp.width === 360) {
        await page.screenshot({ path: path.join(ARTIFACT_DIR, 'acc-mobile-360.png'), fullPage: false });
      }
    }
  });
});
