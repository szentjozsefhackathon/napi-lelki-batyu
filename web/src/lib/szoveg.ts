/**
 * szoveg.ts - a forrásadat szövegmezőinek (text, verses, response, stb.)
 * normalizálása megjelenítéshez.
 *
 * A forrás vegyesen használ szó szerinti sortörést (\n) és <br>-t - a
 * kettő gyakran EGYÜTT fordul elő, ugyanazon sortörés jelölésére
 * (`...szöveg,<br>\nfolytatás...`, kb. a mezők 60%-ában). Ha ilyenkor a
 * \n-t IS <br>-re váltanánk, a már meglévő <br> MELLÉ kerülne egy
 * második - két egymás utáni <br> pedig üres sort (nagy, zavaró
 * térközt) ad, nem egyszerű sortörést. Ezért előbb leszedjük a <br>-t a
 * \n elől (visszaadva a sima \n-t), majd EGYSÉGESEN minden \n-hez
 * hozzáadjuk a saját <br>-jét - így minden sortörés pontosan egy
 * <br>-t kap, akár a forrásban eleve ott volt, akár nem.
 *
 * A mezők a saját, build-időben feldolgozott adatunkból jönnek (nem
 * felhasználói bevitel), ezért a html-ként való beillesztésük biztonságos.
 */
export function torzsHtml(szoveg: string | null | undefined): string {
  if (!szoveg) return "";
  const meglevoBrNelkul = szoveg.replace(/<br\s*\/?>\s*\n/gi, "\n");
  return meglevoBrNelkul.replace(/\r?\n/g, "<br>\n");
}

/**
 * A prefáció törzsének (párbeszéd + szöveg) megjelenítése a misekönyv
 * tipográfiájával (T-4):
 * - minden forrássor külön blokk-sor; az üres sor (vagy "<br>" egyedül)
 *   bekezdés-térköz;
 * - a gondolatjellel (– vagy —) induló sor: PIROS jel, lógó behúzással (a
 *   tördelt folytatás a jel után kezdődik);
 * - a szóközzel kezdődő sor (a forrásban "  mindenható, örök Isten:") behúzott;
 * - a zárójelek ( és ) PIROSAK, a bennük álló szöveg nem - a szóközöket
 *   nem érintjük (a zárójel utáni szóköz nem tűnhet el, ezért itt, nem
 *   Astro-sablonban, stringként épül az egész);
 * - a "H.:" (hívek válasza) piros.
 * A forrás saját adatunk, a beillesztés biztonságos.
 */
export function prefacioTorzsHtml(szoveg: string | null | undefined): string {
  if (!szoveg) return "";
  const piros = (s: string) =>
    s
      .replace(/[()]/g, (z) => `<span class="pref-piros">${z}</span>`)
      .replace(/\bH\.:/g, '<span class="pref-piros">H.:</span>');
  // FIGYELEM: a <br> és a sortörés közé csak vízszintes szóköz (nem \s) jöhet,
  // különben a mohó \s* a "<br>\n\n"-ben az ÜRES SORT is elnyeli, és
  // eltűnik a bekezdés-térköz (pl. a párbeszéd és a törzs között).
  const sorok = szoveg
    .replace(/\r/g, "")
    .replace(/<br\s*\/?>[ \t]*\n/gi, "\n")
    .replace(/<br\s*\/?>/gi, "\n")
    .split("\n");

  const blokkok: string[][] = [[]];
  for (const sor of sorok) {
    if (sor.trim() === "") {
      if (blokkok[blokkok.length - 1].length > 0) blokkok.push([]);
      continue;
    }
    const kotojeles = sor.match(/^\s*([–—])\s*(.*)$/);
    let html: string;
    if (kotojeles) {
      html = `<span class="pref-sor pref-kotojeles"><span class="pref-kotojel">${kotojeles[1]}</span>${piros(kotojeles[2])}</span>`;
    } else if (/^\s+\S/.test(sor)) {
      html = `<span class="pref-sor pref-behuzott">${piros(sor.trim())}</span>`;
    } else {
      html = `<span class="pref-sor">${piros(sor.trim())}</span>`;
    }
    blokkok[blokkok.length - 1].push(html);
  }
  return blokkok
    .filter((b) => b.length > 0)
    .map((b) => `<div class="pref-blokk">${b.join("")}</div>`)
    .join("");
}

/**
 * A szöveget bekezdésekre bontja (minden sortörés - akár \n, akár <br> -
 * egy új bekezdés kezdetét jelzi), a klasszikus olvasmányos könyv
 * tipográfiájához: nem térközzel, hanem az első sor behúzásával
 * elkülönített bekezdések (lásd a felhasználó visszajelzését). Ezt
 * CSAK az olvasmány/szentlecke/evangélium jellegű, hosszabb, valódi
 * bekezdésekből álló szövegeknél használjuk (Tetel.astro), nem a rövid
 * mise-könyörgéseknél, ahol az egyszerű <br>-es törzsHtml marad.
 */
export function szovegBekezdesei(szoveg: string | null | undefined): string[] {
  if (!szoveg) return [];
  const egysegesitett = szoveg
    .replace(/<br\s*\/?>\s*\n/gi, "\n")
    .replace(/<br\s*\/?>/gi, "\n");
  return egysegesitett
    .split(/\r?\n/)
    .map((bekezdes) => bekezdes.trim())
    .filter((bekezdes) => bekezdes.length > 0);
}
