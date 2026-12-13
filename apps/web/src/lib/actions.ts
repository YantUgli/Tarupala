/**
 * Words and helpers for recording actions (D04 L-A3 b, L-A4, W09). One map of Indonesian
 * button labels for every ActionType, shared by the close form and the "Catat hasil cek"
 * screen. The longer sentences of the detail and the report stay in ACTION_TYPE_WORD.
 */
import type { Schemas } from "./api/client";

export type ActionType = Schemas["ActionType"];

/** Short labels for the big buttons, in the order they are shown (the contract enum's order). */
export const ACTION_CHOICES: { value: ActionType; label: string }[] = [
  { value: "inspection", label: "Pemeriksaan" },
  { value: "larvae_collection", label: "Pengumpulan larva" },
  { value: "breeding_site_destroyed", label: "Sarang dimusnahkan" },
  { value: "insecticide_applied", label: "Insektisida" },
  { value: "pheromone_replaced", label: "Feromon diganti" },
  { value: "replanting", label: "Tanam ulang" },
  { value: "trap_maintenance", label: "Perawatan perangkap" },
  { value: "other", label: "Lainnya" },
];

export const ACTION_BUTTON_WORD: Record<ActionType, string> = Object.fromEntries(
  ACTION_CHOICES.map((c) => [c.value, c.label]),
) as Record<ActionType, string>;

/**
 * Quick notes for closing (they fill the note field, nothing more). They say what was done,
 * never what was found (docs/04 rule 2): the officer edits the text if the field says otherwise.
 */
export function quickNotes(type: Schemas["AlertType"], level: Schemas["AlertLevel"]): string[] {
  if (level === "info") return ["Sudah dibaca"];
  if (type === "peat_water_low") return ["Sudah dicek ke lokasi, sekat kanal diperiksa"];
  return ["Sudah dicek, tidak ada serangan baru", "Sudah dicek, larva dikumpulkan"];
}

/** Note field after a quick choice: replaces an empty note or another quick choice, else adds to it. */
export function applyQuickNote(current: string, choice: string, all: readonly string[]): string {
  const t = current.trim();
  if (!t || all.includes(t)) return choice;
  return t.includes(choice) ? current : `${t}. ${choice}`;
}
