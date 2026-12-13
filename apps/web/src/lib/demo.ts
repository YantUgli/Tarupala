/**
 * Panel peragaan (D04 L-D1, W06): which device and sensor a point moves to, what its source
 * is called on screen, and the plain sentence for each API refusal. Pure functions; the
 * device and sensor always come from listDevices / listMonitoringPoints, never a hard-coded id.
 */
import type { Schemas } from "./api/client";
import { ApiError, isOffline } from "./api/client";
import { fmtNum } from "./format";

export type Device = Schemas["Device"];
export type MonitoringPoint = Schemas["MonitoringPoint"];
export type PointKind = Schemas["PointKind"];
export type InjectKind = Schemas["DemoInjectRequest"]["kind"];
export type InjectResult = Schemas["DemoInjectResult"];

/** The three points of the one board (Skema Satu Papan): S1 sentinel, H1 rain, G1 peat. */
export const DEMO_POINT_CODES = ["S1", "H1", "G1"] as const;

/** The board and the backup simulator of docs/01 §3f, by their device code (not by UUID). */
export const BOARD_UID = "TRP-D01";
export const BACKUP_SIM_UID = "TRP-SIM-01";

/**
 * Sensor keys of the board per point kind (DeviceD01: ir1 → S1, btn1 → H1, us1 → G1). Only
 * used when a point has no source at all; otherwise the point keeps its current sensor key,
 * which is the same on the board and on TRP-SIM-01 (fixtures device_sensors).
 */
const FALLBACK_SENSOR_KEY: Record<PointKind, string> = { sentinel: "ir1", rain_gauge: "btn1", peat_well: "us1" };

export function sensorKeyOf(point: MonitoringPoint): string {
  return point.source?.sensor_key ?? FALLBACK_SENSOR_KEY[point.kind];
}

/** The physical board: TRP-D01 when listed, otherwise the one non-simulated device. */
export function boardDevice(devices: readonly Device[]): Device | null {
  return devices.find((d) => d.device_uid === BOARD_UID) ?? devices.find((d) => !d.is_simulated) ?? null;
}

/**
 * The backup simulator: TRP-SIM-01 when listed, otherwise a simulated device whose sensor
 * `sensorKey` is free (S2–S4 keep their own simulators).
 */
export function backupSimulator(devices: readonly Device[], sensorKey: string): Device | null {
  return (
    devices.find((d) => d.device_uid === BACKUP_SIM_UID && d.is_simulated) ??
    devices.find((d) => d.is_simulated && !d.sensors.some((s) => s.sensor_key === sensorKey)) ??
    null
  );
}

export type SourceTarget = { device: Device; sensorKey: string; toSimulation: boolean };

/** Where "Pindah ke simulasi" / "Kembali ke papan" sends this point; null when the device is missing. */
export function switchTarget(point: MonitoringPoint, devices: readonly Device[]): SourceTarget | null {
  const sensorKey = sensorKeyOf(point);
  const toSimulation = !point.source?.is_simulated;
  const device = toSimulation ? backupSimulator(devices, sensorKey) : boardDevice(devices);
  return device ? { device, sensorKey, toSimulation } : null;
}

/** "Papan TRP-D01" / "Simulasi TRP-SIM-01" / "Belum ada sumber". */
export function sourceLabel(point: MonitoringPoint): string {
  const s = point.source;
  if (!s) return "Belum ada sumber";
  return `${s.is_simulated ? "Simulasi" : "Papan"} ${s.device_uid}`;
}

export const POINT_NOT_SIMULATED = "Titik ini sedang memakai papan. Pindahkan ke simulasi dulu.";

/** A refused panel action as one plain sentence (W06: 409/422 never as raw codes). */
export function demoErrorText(error: unknown): string {
  if (isOffline(error)) return "Tidak tersambung ke server. Coba lagi sebentar.";
  if (!(error instanceof ApiError)) return "Belum berhasil. Coba lagi.";
  switch (error.code) {
    case "point_not_simulated":
      return POINT_NOT_SIMULATED;
    case "sensor_in_use":
      return `${error.detail ?? "Sensor itu sedang dipakai titik lain."} Kembalikan titik itu dulu, lalu coba lagi.`;
    case "demo_mode_off":
      return "Mode peragaan sedang mati, jadi panel ini tidak bisa dipakai.";
  }
  if (error.status === 422) return error.detail ?? "Ada isian yang tidak sah.";
  if (error.status === 403) return error.detail ?? "Tindakan ini tidak diizinkan di sini.";
  if (error.status === 404) return "Titik atau perangkat tidak ditemukan. Muat ulang halaman.";
  return "Belum berhasil. Coba lagi.";
}

/** One line of the inject log: the reading as the server stored it. */
export function readingText(r: InjectResult["readings"][number]): string {
  switch (r.kind) {
    case "catch":
      return `${fmtNum(r.value)} tangkapan`;
    case "rain_mm":
      return `${fmtNum(r.value)} mm hujan`;
    case "water_depth_cm":
      return `air ${fmtNum(r.value)} cm di bawah permukaan`;
  }
}

// ---------------------------------------------------------------------------------------
// Perangkat (D04 L-D2, W06): read-only words for one device.
// ---------------------------------------------------------------------------------------

export const HARDWARE_WORD: Record<Device["hardware"], string> = {
  esp32_devkit: "ESP32 DevKit",
  heltec_v3: "Heltec V3",
  simulator: "Simulator",
};

/** 5 → "5 detik", 300 → "5 menit", 86400 → "1 hari"; uneven values stay in the smaller unit. */
export function fmtInterval(seconds: number): string {
  const units: [number, string][] = [
    [86_400, "hari"],
    [3_600, "jam"],
    [60, "menit"],
  ];
  for (const [size, word] of units) if (seconds >= size && seconds % size === 0) return `${seconds / size} ${word}`;
  return `${seconds} detik`;
}

/** Server-owned virtual device (TRP-SIM-01) does not report on an interval (W06 curation note). */
export function isServerVirtualDevice(d: Device): boolean {
  return d.is_simulated && d.device_uid === "TRP-SIM-01";
}

/** Online/offline in words, neutral (never yellow/red; 04 Bagian 3b). */
export function onlineWord(d: Device): string {
  if (!d.last_seen_at) return "Belum pernah mengirim";
  return d.is_offline ? "Offline" : "Online";
}
