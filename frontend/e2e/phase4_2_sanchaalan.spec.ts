import { test, expect } from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';

const ARTIFACT_DIR = path.resolve(import.meta.dirname, '../../docs/QA/artifacts');

test.describe('Rathniti AI — Phase 4.2 Sanchaalan Verification', () => {
  test('Sanchaalan Overview, Live Fleet, Optimisation, Data Sources & 28 Responsive Checks', async ({ page }) => {
    const consoleErrors: string[] = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error' && !msg.text().includes('tile.openstreetmap.org')) {
        consoleErrors.push(msg.text());
      }
    });

    await page.setViewportSize({ width: 1366, height: 768 });
    await page.goto('/');
    await page.getByRole('tab', { name: /Sanchaalan/i }).click();

    // 1. Overview: KPIs, Simulation Scope, Auto-Advance, Step, disabled Reset
    await expect(page.locator('body')).toContainText(/Total Fleet \(SIMULATED\)/i);
    await expect(page.locator('body')).toContainText(/Simulation Scope \(Not Live Citywide Operations\)/i);
    await expect(page.getByRole('button', { name: /Reset \(Demo Read-Only\)/i })).toBeDisabled();
    const autoBtn = page.getByRole('button', { name: /Auto-Advance/i });
    await autoBtn.click();
    await expect(page.getByRole('button', { name: /Pause Auto-Tick/i })).toBeVisible();
    await page.getByRole('button', { name: /Pause Auto-Tick/i }).click();
    await page.getByRole('button', { name: /^Step$/i }).click();
    await page.waitForTimeout(250);

    // 2. Simulated Fleet: all 5 vehicles, all 5 status chips, zero-match search, Read-Only disabled
    await page.locator('.sidebar-nav-btn', { hasText: 'Simulated Fleet' }).click();
    await expect(page.locator('body')).toContainText(/Live GPS Unavailable/i);
    for (const vid of ['RTH-101', 'RTH-102', 'RTH-103', 'RTH-104', 'RTH-105']) {
      await expect(page.locator('body')).toContainText(vid);
    }
    await expect(page.locator('body')).toContainText(/pax/i);
    for (const chip of ['IN_TRANSIT', 'STOPPED', 'IDLE', 'MAINTENANCE', 'ALL']) {
      await page.locator('button.chip', { hasText: new RegExp(`^${chip}$`) }).click();
    }
    const searchInput = page.getByLabel('Filter vehicles by ID or route');
    await searchInput.fill('RTH-101');
    await expect(page.locator('body')).toContainText(/1 of 5 simulated vehicles/i);
    await searchInput.fill('ZZZ_NO_MATCH_999');
    await expect(page.locator('body')).toContainText(/No Matching Vehicles/i);
    await searchInput.fill('');
    await expect(page.getByRole('button', { name: /Read-Only/i }).first()).toBeDisabled();

    // 3. Optimisation: real INFEASIBLE_CAPACITY, plotted bars, metric consistency & mocked NO_ELIGIBLE_VEHICLES
    await page.locator('.sidebar-nav-btn', { hasText: 'Optimisation' }).click();
    await expect(page.locator('body')).toContainText(/Greedy Rule/i);
    await expect(page.locator('body')).toContainText(/OR-Tools not integrated/i);
    await expect(page.locator('body')).toContainText(/Headway Wait Proxy \(incl\. 1\.5× Zero-Service Fallback\)/i);
    await expect(page.locator('body')).toContainText(/toward a 320 pax\/hr deficit/i);
    await expect(page.locator('body')).toContainText(/INFEASIBLE_CAPACITY/i);
    await expect(page.locator('body')).toContainText(/270 pax\/hr/i);
    await expect(page.locator('body')).toContainText(/Assumptions & Calculation Basis/i);
    const barPaths = page.locator('.recharts-bar-rectangle path');
    await expect(barPaths.first()).toBeVisible();
    const barCount = await barPaths.count();
    expect(barCount).toBeGreaterThanOrEqual(8);
    const firstBarBox = await barPaths.first().boundingBox();
    expect(firstBarBox?.height ?? 0).toBeGreaterThan(5);
    await expect(page.getByRole('button', { name: /Apply \(Demo Read-Only\)/i })).toBeDisabled();
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'phase4_2-optimisation.png'), fullPage: false });

    // Verify NO_ELIGIBLE_VEHICLES warning state via mocked /api/optimize response
    await page.route('**/api/optimize**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          before_avg_waiting_time_min: 30,
          after_avg_waiting_time_min: 30,
          improvement_pct: 0,
          total_emissions_saved_kg: 0,
          allocations: [
            {
              route_id: 'ROUTE-LKO-101',
              assigned_vehicle_ids: [],
              current_headway_min: 30,
              optimized_headway_min: 30,
              passenger_demand: 100,
              unallocated_demand: 100,
              expected_utilization_pct: 100,
              estimated_waiting_time_min: 30,
            },
          ],
          explanations: ['NO_ELIGIBLE_VEHICLES: All vehicles in maintenance.'],
          optimization_status: 'NO_ELIGIBLE_VEHICLES',
          data_source: 'SIMULATED',
          timestamp: new Date().toISOString(),
        }),
      });
    });
    await page.getByRole('button', { name: /Run Optimisation/i }).click();
    await expect(page.locator('body')).toContainText(/NO_ELIGIBLE_VEHICLES/i);
    await page.unroute('**/api/optimize**');

    // 4. Data & Sources: provenance badges, simulated gateway label, static LCTSL reference, demo governance
    await page.locator('.sidebar-nav-btn', { hasText: 'Data & Sources' }).click();
    for (const label of ['OFFICIAL_STATIC', 'AUTHORIZED_LIVE', 'MANUAL_VERIFIED', 'SIMULATED', 'UNVERIFIED', 'UNAVAILABLE']) {
      await expect(page.locator('body')).toContainText(label);
    }
    await expect(page.locator('body')).toContainText(/Simulated Telemetry Gateway \(Chalo \/ LCTSL — Not Connected\)/i);
    await expect(page.locator('body')).toContainText(/Official LCTSL Route & Timetable Reference/i);
    await expect(page.locator('body')).toContainText(/Missing freq: UNKNOWN/i);
    await expect(page.locator('body')).toContainText(/Demo Mode Governance/i);
    await expect(page.locator('body')).toContainText(/READ-ONLY DEMO/i);
    await expect(page.locator('body')).toContainText(/Adapter controls disabled in demo mode/i);
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'phase4_2-data-sources.png'), fullPage: true });

    // 5. Independent horizontal overflow verification across ALL 4 screens × 7 viewports (28 checks)
    const viewports = [
      { width: 360, height: 800 },
      { width: 390, height: 844 },
      { width: 768, height: 1024 },
      { width: 1024, height: 768 },
      { width: 1280, height: 720 },
      { width: 1366, height: 768 },
      { width: 1920, height: 1080 },
    ];
    const screens = ['Overview', 'Simulated Fleet', 'Optimisation', 'Data & Sources'];
    const responsiveMatrix: Array<{ screen: string; width: number; height: number; overflow: boolean }> = [];

    for (const vp of viewports) {
      await page.setViewportSize(vp);
      for (const screenName of screens) {
        const menuBtn = page.getByRole('button', { name: /Open navigation drawer/i });
        if (await menuBtn.isVisible()) {
          await menuBtn.click();
        }
        await page.locator('.sidebar-nav-btn', { hasText: screenName }).click();
        await page.waitForTimeout(100);
        const overflow = await page.evaluate(
          () => document.documentElement.scrollWidth > window.innerWidth
        );
        responsiveMatrix.push({ screen: screenName, width: vp.width, height: vp.height, overflow });
        expect(overflow, `${screenName} overflowed at ${vp.width}x${vp.height}`).toBe(false);
      }
    }

    fs.writeFileSync(
      path.join(ARTIFACT_DIR, 'phase4_2-responsive-matrix.json'),
      JSON.stringify(responsiveMatrix, null, 2)
    );
    expect(consoleErrors).toEqual([]);
  });
});
