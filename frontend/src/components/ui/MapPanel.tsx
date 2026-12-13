import { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { Route, Vehicle, Stop, MultimodalJourneyLeg } from '../../types';
import { escapeMapText, mapVehicleDisplayState } from '../../mapVehicleEligibility.mjs';
import { buildJourneyLegDisplay } from '../../journeyMapGeometry.mjs';

export interface MapMarkerPin {
  id: string;
  latitude: number;
  longitude: number;
  label: string;
  tone?: 'green' | 'saffron' | 'teal';
}

interface MapPanelProps {
  routes?: Route[];
  vehicles?: Vehicle[];
  stops?: Stop[];
  customPins?: MapMarkerPin[];
  journeyLegs?: MultimodalJourneyLeg[];
  selectedVehicleId?: string | null;
  onSelectVehicle?: (vehicleId: string) => void;
  onSelectStop?: (stop: Stop) => void;
  allowSimulation?: boolean;
  height?: number | string;
  headerOverlay?: React.ReactNode;
  footerLeft?: React.ReactNode;
  footerRight?: React.ReactNode;
}

const LUCKNOW_CENTER: [number, number] = [26.8467, 80.9462];

export default function MapPanel({
  routes = [],
  vehicles = [],
  stops = [],
  customPins = [],
  journeyLegs = [],
  selectedVehicleId = null,
  onSelectVehicle,
  onSelectStop,
  allowSimulation = false,
  height = 460,
  headerOverlay,
  footerLeft,
  footerRight,
}: MapPanelProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const routeLayerRef = useRef<L.LayerGroup | null>(null);
  const journeyLayerRef = useRef<L.LayerGroup | null>(null);
  const vehicleLayerRef = useRef<L.LayerGroup | null>(null);
  const pinLayerRef = useRef<L.LayerGroup | null>(null);

  // Initialize Leaflet map once
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: LUCKNOW_CENTER,
      zoom: 12,
      zoomControl: true,
    });

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors | Rathniti AI',
      maxZoom: 18,
    }).addTo(map);

    routeLayerRef.current = L.layerGroup().addTo(map);
    journeyLayerRef.current = L.layerGroup().addTo(map);
    pinLayerRef.current = L.layerGroup().addTo(map);
    vehicleLayerRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    // Ensure Leaflet recalculates size when parent container resizes
    const observer = new ResizeObserver(() => {
      map.invalidateSize();
    });
    observer.observe(containerRef.current);

    return () => {
      observer.disconnect();
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // Render routes and stops
  useEffect(() => {
    const layer = routeLayerRef.current;
    if (!layer) return;
    layer.clearLayers();

    routes.forEach((route) => {
      if (!route.stops || route.stops.length === 0) return;
      const latlngs: [number, number][] = route.stops
        .filter((s) => Number.isFinite(s.latitude) && Number.isFinite(s.longitude))
        .map((s) => [s.latitude, s.longitude]);

      if (latlngs.length > 1) {
        const line = L.polyline(latlngs, {
          color: route.color || '#315B46',
          weight: 4,
          opacity: 0.82,
        });
        line.bindTooltip(`<b>${escapeMapText(route.name)}</b>`, { sticky: true });
        line.addTo(layer);
      }

      route.stops.forEach((stop) => {
        if (!Number.isFinite(stop.latitude) || !Number.isFinite(stop.longitude)) return;
        const isOfficial = stop.source_type === 'OFFICIAL_STATIC' || stop.is_simulated === false;
        const circle = L.circleMarker([stop.latitude, stop.longitude], {
          radius: 5,
          fillColor: isOfficial ? '#315B46' : '#FFFFFF',
          color: isOfficial ? '#315B46' : (route.color || '#527D8A'),
          weight: 2,
          fillOpacity: 1,
        });
        circle.bindTooltip(`<b>${escapeMapText(stop.name)}</b>`, { direction: 'top' });
        if (onSelectStop) {
          circle.on('click', () => onSelectStop(stop));
        }
        circle.addTo(layer);
      });
    });

    stops.forEach((stop) => {
      if (!Number.isFinite(stop.latitude) || !Number.isFinite(stop.longitude)) return;
      const circle = L.circleMarker([stop.latitude, stop.longitude], {
        radius: 6,
        fillColor: '#FFFFFF',
        color: '#527D8A',
        weight: 2.5,
        fillOpacity: 1,
      });
      circle.bindTooltip(`<b>${escapeMapText(stop.name)}</b>`, { direction: 'top' });
      if (onSelectStop) {
        circle.on('click', () => onSelectStop(stop));
      }
      circle.addTo(layer);
    });
  }, [routes, stops, onSelectStop]);

  // Render selected multimodal journey legs and fit map bounds
  useEffect(() => {
    const layer = journeyLayerRef.current;
    const map = mapRef.current;
    if (!layer || !map) return;
    layer.clearLayers();

    const allPoints: [number, number][] = [];
    journeyLegs.forEach((leg) => {
      const display = buildJourneyLegDisplay(leg);
      if (!display) return;
      display.coords.forEach((pt: [number, number]) => allPoints.push(pt));
      const poly = L.polyline(display.coords, {
        color: display.color,
        weight: display.weight,
        opacity: display.opacity,
        dashArray: display.dashArray || undefined,
      });
      poly.bindTooltip(escapeMapText(display.tooltip), { sticky: true });
      poly.addTo(layer);
    });

    if (allPoints.length >= 2) {
      map.fitBounds(L.latLngBounds(allPoints), { padding: [36, 36], maxZoom: 15 });
    }
  }, [journeyLegs]);

  // Render custom origin/destination pins
  useEffect(() => {
    const layer = pinLayerRef.current;
    if (!layer) return;
    layer.clearLayers();

    customPins.forEach((pin) => {
      if (!Number.isFinite(pin.latitude) || !Number.isFinite(pin.longitude)) return;
      const color =
        pin.tone === 'saffron' ? '#E58A27' : pin.tone === 'teal' ? '#527D8A' : '#315B46';
      const icon = L.divIcon({
        className: 'rathniti-custom-pin',
        html: `<div style="background:${color};color:#fff;padding:3px 8px;border-radius:999px;font-size:11px;font-weight:700;border:2px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,0.22);white-space:nowrap;transform:translate(-50%,-50%);">${escapeMapText(pin.label)}</div>`,
        iconSize: [24, 24],
        iconAnchor: [12, 12],
      });
      L.marker([pin.latitude, pin.longitude], { icon }).addTo(layer);
    });
  }, [customPins]);

  // Render vehicles ONLY when valid coordinates exist
  useEffect(() => {
    const layer = vehicleLayerRef.current;
    if (!layer) return;
    layer.clearLayers();

    vehicles.forEach((v) => {
      if (!Number.isFinite(v.latitude) || !Number.isFinite(v.longitude)) return;
      const displayState = mapVehicleDisplayState(v, allowSimulation);
      if (!displayState) return;

      const isSim = displayState === 'SIMULATED';
      const isStale = displayState === 'STALE';
      const isSelected = v.vehicle_id === selectedVehicleId;
      const borderColor = isSelected
        ? '#E58A27'
        : isStale
        ? '#A0392C'
        : v.status === 'IN_TRANSIT'
        ? '#315B46'
        : '#B69A6A';

      const icon = L.divIcon({
        className: 'rathniti-vehicle-pin',
        html: `
          <div style="
            background:${isSelected ? '#FFFCF5' : '#FFFFFF'};
            border:2px solid ${borderColor};
            box-shadow:${isSelected ? '0 0 0 3px rgba(229,138,39,0.28),0 4px 12px rgba(41,59,54,0.2)' : '0 2px 8px rgba(41,59,54,0.16)'};
            border-radius:8px;
            padding:2px 6px;
            color:#293B36;
            font-family:Inter,sans-serif;
            font-size:11px;
            font-weight:700;
            display:inline-flex;
            align-items:center;
            gap:4px;
            white-space:nowrap;
            transform:translate(-50%,-50%);
          ">
            <span>${escapeMapText(v.vehicle_id)}</span>
            <span style="background:${isSim ? '#F5ECD8' : '#E3EFE8'};color:${isSim ? '#7A6035' : '#315B46'};font-size:9px;padding:1px 4px;border-radius:4px;">${escapeMapText(isSim ? 'SIM' : displayState)}</span>
          </div>
        `,
        iconSize: [86, 26],
        iconAnchor: [43, 13],
      });

      const marker = L.marker([v.latitude, v.longitude], { icon });
      marker.bindPopup(
        `<div style="font-family:Inter,sans-serif;min-width:190px;font-size:12px;color:#293B36;">
          <div style="font-weight:700;margin-bottom:4px;">${escapeMapText(v.vehicle_id)} · ${escapeMapText(v.route_id)}</div>
          <div>Status: <b>${escapeMapText(v.status)}</b></div>
          <div>Speed: ${v.speed_kmph.toFixed(1)} km/h</div>
          <div>Source: <b>${escapeMapText(isSim ? 'SIMULATED' : displayState)}</b></div>
        </div>`
      );
      if (onSelectVehicle) {
        marker.on('click', () => onSelectVehicle(v.vehicle_id));
      }
      marker.addTo(layer);
    });
  }, [vehicles, selectedVehicleId, allowSimulation, onSelectVehicle]);

  // Pan to selected vehicle if it has coordinates
  useEffect(() => {
    if (!selectedVehicleId || !mapRef.current) return;
    const match = vehicles.find((v) => v.vehicle_id === selectedVehicleId);
    if (match && Number.isFinite(match.latitude) && Number.isFinite(match.longitude)) {
      mapRef.current.panTo([match.latitude, match.longitude], { animate: true });
    }
  }, [selectedVehicleId, vehicles]);

  return (
    <div className="map-panel" style={{ minHeight: typeof height === 'number' ? `${height}px` : height }}>
      {headerOverlay}
      <div
        ref={containerRef}
        className="map-panel__canvas"
        style={{ height: typeof height === 'number' ? `${height}px` : height }}
      />
      {(footerLeft || footerRight) && (
        <div className="map-panel__footer">
          <div>{footerLeft}</div>
          <div>{footerRight}</div>
        </div>
      )}
    </div>
  );
}

