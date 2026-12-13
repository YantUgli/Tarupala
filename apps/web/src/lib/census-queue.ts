import type { CensusSurveyCreate } from "@/lib/api/client";

/**
 * Antrean sensus di HP (W08, K7): isian yang gagal terkirim karena jaringan, 5xx, atau sesi
 * habis disimpan di IndexedDB dan dikirim ulang dengan `id` yang sama. IndexedDB bekerja di
 * HTTP biasa (peragaan lewat http://<IP laptop>), jadi tidak butuh service worker atau
 * secure context. Memakai IndexedDB langsung (satu store, satu kunci): pembungkus seperti
 * `idb` tidak menghemat banyak untuk empat operasi.
 *
 * Antrean milik HP, bukan milik sesi: keluar akun tidak menghapusnya. Tiap isian membawa
 * `cooperative_id`, dan hanya pengguna dari koperasi yang sama yang mengirimnya.
 */
export type QueuedSurvey = {
  /** Sama dengan `payload.id`: kunci antrean sekaligus kunci idempotensi di server. */
  id: string;
  cooperative_id: string;
  payload: CensusSurveyCreate;
  /** Kode blok untuk daftar di Beranda ("B3"); payload hanya memuat block_id. */
  block_code: string;
  /** ISO UTC, waktu isian masuk antrean. */
  saved_at: string;
};

const DB_NAME = "tarupala-census";
const STORE = "queue";

let dbPromise: Promise<IDBDatabase> | null = null;
const listeners = new Set<() => void>();

function openDb(): Promise<IDBDatabase> {
  dbPromise ??= new Promise<IDBDatabase>((resolve, reject) => {
    if (typeof indexedDB === "undefined") {
      reject(new Error("indexeddb-unavailable"));
      return;
    }
    const req = indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = () => req.result.createObjectStore(STORE, { keyPath: "id" });
    req.onsuccess = () => {
      const db = req.result;
      // Another tab upgrading or the browser closing the connection: reopen on the next call.
      db.onclose = () => (dbPromise = null);
      db.onversionchange = () => {
        db.close();
        dbPromise = null;
      };
      resolve(db);
    };
    req.onerror = () => reject(req.error ?? new Error("indexeddb-open-failed"));
    req.onblocked = () => reject(new Error("indexeddb-blocked"));
  }).catch((e) => {
    dbPromise = null; // private mode or a failed open must not stick
    throw e;
  });
  return dbPromise;
}

async function run<T>(mode: IDBTransactionMode, fn: (store: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const db = await openDb();
  return new Promise<T>((resolve, reject) => {
    const tx = db.transaction(STORE, mode);
    const req = fn(tx.objectStore(STORE));
    // Resolve on `complete`, not on the request: a write is durable only after the transaction.
    tx.oncomplete = () => resolve(req.result);
    tx.onerror = () => reject(tx.error ?? req.error);
    tx.onabort = () => reject(tx.error ?? new Error("indexeddb-aborted"));
  });
}

function notify() {
  for (const fn of listeners) fn();
}

/** Called after any change to the queue (this tab). Returns the unsubscribe function. */
export function subscribeQueue(fn: () => void): () => void {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

/** True when this browser can keep an isian (false in some private modes, and on the server). */
export function queueAvailable(): boolean {
  return typeof indexedDB !== "undefined";
}

/**
 * Put an isian in the queue. Returns false when it could not be stored (no IndexedDB, quota),
 * so the caller can keep the old "isian masih ada di layar" behaviour instead of losing it.
 * The same id twice overwrites the first (a resend never makes two entries).
 */
export async function enqueueSurvey(item: QueuedSurvey): Promise<boolean> {
  try {
    await run("readwrite", (s) => s.put(item));
  } catch {
    return false;
  }
  notify();
  return true;
}

/** Every queued isian, oldest first (by saved_at, then id for a stable order). */
export async function listQueue(): Promise<QueuedSurvey[]> {
  try {
    const all = await run<QueuedSurvey[]>("readonly", (s) => s.getAll());
    return all.sort((a, b) => (a.saved_at === b.saved_at ? a.id.localeCompare(b.id) : a.saved_at < b.saved_at ? -1 : 1));
  } catch {
    return [];
  }
}

export async function removeSurvey(id: string): Promise<void> {
  try {
    await run("readwrite", (s) => s.delete(id));
  } catch {
    return; // stays queued; the next send answers 200 and removes it
  }
  notify();
}

/** Close the connection and forget listeners (tests start every case with a fresh database). */
export function resetQueueConnection() {
  void dbPromise?.then((db) => db.close()).catch(() => {});
  dbPromise = null;
  listeners.clear();
}
