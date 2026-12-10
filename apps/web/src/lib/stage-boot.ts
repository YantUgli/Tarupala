/**
 * Server-safe part of Mode panggung (no React hooks): the storage key and the inline script
 * app/layout.tsx runs before first paint, so the projector never flashes the normal layout.
 */
export const STAGE_KEY = "tarupala:stage";

export const STAGE_BOOT_SCRIPT = `try{if(localStorage.getItem(${JSON.stringify(STAGE_KEY)})==="1")document.documentElement.setAttribute("data-stage","")}catch(e){}`;
