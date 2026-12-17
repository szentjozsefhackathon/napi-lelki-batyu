/**
 * valtozasok.ts - az előeste (`date.anticipatedMass`) és az elmaradó /
 * áthelyezett ünneplések (`date.celebrationShifts`) kiírt szövege.
 *
 * Az adat strukturált, a szöveget itt rakjuk össze belőle, hogy a kártya és
 * a naptár-nézet ugyanazt mondja (lásd API.md).
 */

import type { EloesteBejegyzes, EltolodasBejegyzes } from "../data/tipusok";
import { magyarDatumEvNelkul } from "./format";

/** A rang rövid jelölése: FÜ (főünnep), Ü (ünnep), E (kötelező emléknap), e (egyéb). */
export function rangBetu(level: number): string {
  if (level <= 4) return "FÜ";
  if (level === 7 || level === 8) return "Ü";
  if (level === 10 || level === 11) return "E";
  return "e";
}

const kozosseg = (local: { who: string[] } | null): string => local?.who.join(", ") ?? "";

/** Az előeste-sor eleje, a hely nevével, ha helyi: „Ferencesek: este már a másnapról". */
export function eloesteRovid(bejegyzes: EloesteBejegyzes): string {
  const szoveg = bejegyzes.type === "vigília" ? "este már vigília" : "este már a másnapról";
  const ki = kozosseg(bejegyzes.local);
  return ki ? `${ki}: ${szoveg}` : `${szoveg[0].toUpperCase()}${szoveg.slice(1)}`;
}

/** A holnapi ünneplés neve; a közösség nevét nem ismételjük („Szombathely: A székesegyház…"). */
export function eloesteNev(bejegyzes: EloesteBejegyzes): string {
  const ki = kozosseg(bejegyzes.local);
  return ki && bejegyzes.name.startsWith(`${ki}:`)
    ? bejegyzes.name.slice(ki.length + 1).trimStart()
    : bejegyzes.name;
}

/** Az elmaradó / áthelyezett ünneplés egy sora. */
export function eltolodasSzoveg(bejegyzes: EltolodasBejegyzes): string {
  const ki = kozosseg(bejegyzes.local);
  if (bejegyzes.type === "áthelyezve") {
    const cel = bejegyzes.movedTo ? magyarDatumEvNelkul(bejegyzes.movedTo) : "";
    return `${ki ? `${ki}: ` : ""}${bejegyzes.name} áthelyezve: ${cel}`;
  }
  const szoveg = `${bejegyzes.name} – ${rangBetu(bejegyzes.level)}`;
  if (ki) return `${ki}, elmarad: ${szoveg}`;
  const kivetel = bejegyzes.except.map(kozosseg).join(", ");
  return `Elmarad: ${szoveg}${kivetel ? ` (kivéve: ${kivetel})` : ""}`;
}
